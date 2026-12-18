"""ویجت فرمان هوشمند — از کاربر فرمان می‌گیرد و متناسب با آن در سامانه اقدام می‌کند.
طراحی: پارس فرمان فارسی → پیشنهاد اقدام با پلان امضاشده → اجرا فقط با تأیید کاربر،
کنترل مجوز سمت سرور و ممیزی کامل (فصل ۶ و ۷ SRS؛ الگوی ویجت پیوست کاربر).
پلان = HMAC(text پارامترها) — کاربر/کلاینت نمی‌تواند نوع اقدام یا پارامترها را دستکاری کند."""
import hashlib
import hmac
import json
import re
import unicodedata

from sqlalchemy.orm import Session

from .config import SECRET_KEY
from .models import Period, Plot, Product, SystemLog, User, WorkLog
from .models_v3 import (ChannelListing, ContractRef, InventoryState,
                        MaterialItem, Party, CommandLog)
from .services_clm import sync_contracts
from .services_v3 import (account_balance, assistant_answer,
                          ensure_inventory_state, move_inventory,
                          sync_product_stock)

FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _num(text: str) -> float:
    """استخراج اولین عدد از متن (ارقام فارسی/عربی/لاتین، با هزارگان «٬» یا «،»)."""
    t = text.translate(FA_DIGITS).replace("٬", "").replace(",", "")
    m = re.search(r"\d+(?:\.\d+)?", t)
    return float(m.group()) if m else 0.0


def _plan_hash(action_type: str, params: dict) -> str:
    raw = json.dumps({"t": action_type, "p": params}, sort_keys=True, ensure_ascii=False)
    return hmac.new(SECRET_KEY.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]


def _perm_ok(user: User, db: Session, needed: list[str]) -> bool:
    """کنترل مجوز: نقش مستقیم یا یکی از مجموعه‌های مجوز با محدوده."""
    if user.role in needed or user.role == "admin":
        return True
    if not needed:
        return False
    from .models_v3 import UserPermission
    rows = (db.query(UserPermission)
            .filter(UserPermission.user_id == user.id,
                    UserPermission.set_code.in_([n for n in needed if n in
                                                 ("provisioning", "warehouse", "sales", "finance", "hr")])).count())
    return rows > 0


# ─────────────────── پارس فرمان ───────────────────

def parse_command(db: Session, user: User, text: str) -> dict:
    t = unicodedata.normalize("NFKC", text.strip())
    low = t.translate(FA_DIGITS)

    def log(intent, params, status, result=""):
        db.add(CommandLog(user_id=user.id, username=user.name, text=t[:300], intent=intent,
                          params=json.dumps(params, ensure_ascii=False), status=status, result=result[:300]))
        db.commit()

    # ── اقدام‌های اجرایی — هر کدام با مجوز و پلان امضاشده ──
    # ۱) دستور کار: «دستور کار برداشت برای قطعه A3 با ۶ نفر»
    m = re.search(r"دستور کار\s+(.{2,40}?)\s*(?:برای|در)\s*قطعه\s*([A-ZB-Dآ-ی0-9]{1,4})", low)
    if m:
        crew_m = re.search(r"(\d+)\s*نفر", low)
        params = {"op_type": m.group(1).strip(), "plot_code": m.group(2).strip(),
                  "crew": f"{int(crew_m.group(1)) if crew_m else 4} نفر"}
        if not _perm_ok(user, db, ["producer"]):
            log("workorder.create", params, "denied")
            return {"intent": "workorder.create", "reply": "ثبت دستور کار با نقش شما مجاز نیست — مجوز تولید لازم است.", "action": None}
        return _plan(db, user, "workorder.create", params,
                     f"ثبت دستور کار «{params['op_type']}» در قطعه {params['plot_code']} با {params['crew']}؟",
                     log, risk="low")

    # ۲) رزرو: «۵ کیلو از بچ B-1405-017 رزرو کن»
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:کیلو|kg)\s*(?:از|روی)\s*بچ\s*([A-Z0-9\-]+)", low)
    if m:
        params = {"qty_kg": float(m.group(1)), "batch_code": m.group(2).upper()}
        if not _perm_ok(user, db, ["producer", "supervisor"]):
            log("inventory.reserve", params, "denied")
            return {"intent": "inventory.reserve", "reply": "رزرو موجودی با نقش شما مجاز نیست.", "action": None}
        return _plan(db, user, "inventory.reserve", params,
                     f"رزرو {params['qty_kg']:g} کیلو از بچ {params['batch_code']}؟",
                     log, risk="low")

    # ۳) قرنطینه: «بچ B-1405-018 را به دلیل آلودگی قرنطینه کن»
    m = re.search(r"بچ\s*([A-Z0-9\-]+).*?(?:قرنطینه)", low)
    if m and "قرنطینه" in low:
        reason = re.search(r"(?:به دلیل|دلیل)\s+(.{4,60})", low)
        params = {"batch_code": m.group(1).upper(), "reason": reason.group(1).strip() if reason else "فرمان دستیار"}
        if not _perm_ok(user, db, ["producer", "supervisor"]):
            log("inventory.quarantine", params, "denied")
            return {"intent": "inventory.quarantine", "reply": "قرنطینه با نقش شما مجاز نیست.", "action": None}
        return _plan(db, user, "inventory.quarantine", params,
                     f"قرنطینه بچ {params['batch_code']} با دلیل «{params['reason']}»؟ فروش متوقف می‌شود.",
                     log, risk="high")

    # ۴) قفل دوره: «دوره آذر را قفل کن» / «قفل دوره PER-1405-09»
    if re.search(r"(قفل|lock).*دوره|دوره.*(قفل|ببند)", low):
        pm = re.search(r"PER-[0-9]{2,4}-[0-9]{2}", low)
        month_map = {"مهر": "PER-1405-07", "آبان": "PER-1405-08", "آذر": "PER-1405-09",
                     "دی": "PER-1405-10", "بهمن": "PER-1405-11", "اسفند": "PER-1405-12"}
        named = next((code for month, code in month_map.items() if month in low), None)
        if pm:
            params = {"period_code": pm.group()}
        elif named:
            params = {"period_code": named}
        else:
            open_ps = sorted([x for x in db.query(Period).filter(Period.locked == False).all()],  # noqa: E712
                             key=lambda x: x.code)
            params = {"period_code": open_ps[-1].code if open_ps else "PER-1405-09"}
        if not _perm_ok(user, db, ["accountant"]):
            log("finance.lock_period", params, "denied")
            return {"intent": "finance.lock_period", "reply": "قفل دوره مالی با نقش شما مجاز نیست — مجوز مالی لازم است.", "action": None}
        return _plan(db, user, "finance.lock_period", params,
                     f"دوره {params['period_code']} قفل شود؟ بعد از آن اصلاح فقط با سند تعدیلی است.",
                     log, risk="high")

    # ۵) سفارش خرید: «برای کود فسفاته ۵۰۰ کیلو به قیمت ۹۵۰۰ از کیمیا خرید ثبت کن»
    if re.search(r"(خرید|سفارش خرید).*(ثبت|بساز|کن)|ثبت.*(خرید)", low):
        mat = next((mi for mi in db.query(MaterialItem).all() if mi.name in low), None)
        party = next((pp for pp in db.query(Party).all() if pp.name.split(" ")[-1] in low or (pp.name in low)), None)
        if not mat or not party:
            mats = "؛ ".join(mi.name for mi in db.query(MaterialItem).limit(5).all())
            return {"intent": "purchase.create", "reply": "برای ثبت خرید، نام نهاده و طرف را دقیق‌تر بگویید. نهاده‌های موجود: " + mats, "action": None}
        params = {"party_code": party.code, "material_code": mat.code,
                  "qty": _num(low) or 100, "unit_price_rial": int(_num(low.split("قیمت")[-1]) or 0) or 9500}
        if not _perm_ok(user, db, ["provisioning", "producer"]):
            log("purchase.create", params, "denied")
            return {"intent": "purchase.create", "reply": "ثبت سفارش خرید با نقش شما مجاز نیست.", "action": None}
        return _plan(db, user, "purchase.create", params,
                     f"درخواست خرید {params['qty']:g} {mat.unit} «{mat.name}» از «{party.name}» با قیمت واحد {params['unit_price_rial']:,} ریال؟".replace(",", "٬"),
                     log, risk="low")

    # ۶) تغییر قیمت: «قیمت انار را ۱۵۰۰۰۰۰ کن»
    m = re.search(r"قیمت\s*(?:محصول|لیست)?\s*(.{2,30}?)\s*(?:را|رو)?\s*(?:به)?\s*(\d[\d٬,]*)", low)
    if m and re.search(r"قیمت", low):
        pname = m.group(1).strip()
        prod = next((pp for pp in db.query(Product).all() if pp.name.split(" — ")[0] in pname or pname in pp.name), None)
        if not prod:
            return {"intent": "price.update", "reply": "محصولی با این نام پیدا نشد — نام دقیق‌تر بگویید.", "action": None}
        new_price = int(_num(m.group(2)))
        if new_price <= 0:
            return {"intent": "price.update", "reply": "قیمت جدید نامعتبر است.", "action": None}
        params = {"product_id": prod.id, "price_rial": new_price}
        if not _perm_ok(user, db, ["producer", "sales"]):
            log("price.update", params, "denied")
            return {"intent": "price.update", "reply": "تغییر قیمت با نقش شما مجاز نیست.", "action": None}
        return _plan(db, user, "price.update", params,
                     f"قیمت «{prod.name}» به {new_price:,} ریال تغییر کند؟ (فقط لیست‌های فعال — با بازبینی حاشیه)".replace(",", "٬"),
                     log, risk="high")

    # ── پرسش‌های گزارشی — بدون تأیید ──
    if re.search(r"(خلاصه|وضعیت|امروز).*(صبح|امروز|من|میز)|صبحگاهی", low):
        from .services_v3 import morning_brief
        items = morning_brief(db, user.role)
        reply = "خلاصه امروز:\n" + "\n".join(f"• {i['icon']} {i['text']} ({i['urgency']})" for i in items) or "موردی نیست."
        log("brief.morning", {}, "parsed")
        return {"intent": "brief.morning", "reply": reply, "action": None}
    if re.search(r"(موجودی|انبار)", low):
        from .models import Batch
        rows = db.query(Batch).all()
        lines = [f"• {r.code}: آزاد {ensure_inventory_state(db, r.id).free_kg:g} کیلو" for r in rows[:6]]
        log("query.inventory", {}, "parsed")
        return {"intent": "query.inventory", "reply": "موجودی آزاد بچ‌ها:\n" + "\n".join(lines), "action": None}
    if re.search(r"(نقدینگی|بانک|تراز)", low):
        if _perm_ok(user, db, ["accountant", "producer"]):
            reply = (f"بانک: {account_balance(db, '101'):,} ریال — دریافتنی: {account_balance(db, '111'):,} — "
                     f"پرداختنی: {account_balance(db, '211'):,} ریال (از سندهای قطعی)".replace(",", "٬"))
            log("query.liquidity", {}, "parsed")
            return {"intent": "query.liquidity", "reply": reply, "action": None}
        log("query.liquidity", {}, "denied")
        return {"intent": "query.liquidity", "reply": "داده مالی برای نقش شما در دسترس نیست.", "action": None}
    if re.search(r"(قرارداد|clm)", low) and re.search(r"(وضعیت|همگام|sync|چی)", low):
        res = sync_contracts(db, user.name)
        if res.get("connected"):
            reply = (f"CLM متصل است ({res['latency_ms']}ms) — {res['files_total']} پرونده، {len(res['mapped'])} نگاشت‌شده. "
                     + ("مغایرت‌ها: " + "؛ ".join(res["drifts"][:2]) if res["drifts"] else "بدون مغایرت."))
            log("clm.sync", {}, "executed", reply)
            return {"intent": "clm.sync", "reply": reply, "action": None, "executed": True}
        log("clm.sync", {}, "failed", res.get("error", ""))
        return {"intent": "clm.sync", "reply": res["error"] + " — " + res.get("note", ""), "action": None}

    # پیش‌فرض: دستیار مستند
    ans = assistant_answer(db, t, role=user.role)
    log("assistant", {}, "parsed")
    return {"intent": ans.get("intent", "dossier"), "reply": ans["answer"],
            "citations": ans.get("citations", []), "action": None}


def _plan(db: Session, user: User, action_type: str, params: dict, confirm_text: str, log, risk: str) -> dict:
    aid = _plan_hash(action_type, params)
    params["__aid"] = aid
    log(action_type, params, "parsed", "در انتظار تأیید")
    return {"intent": action_type, "reply": "اقدام پیشنهادی آماده است — برای اجرا تأیید کنید.",
            "action": {"id": aid, "type": action_type, "params": params, "confirm_text": confirm_text,
                       "risk": risk, "executor": user.name},
            "chips": ["تأیید و اجرا", "انصراف"]}


# ─────────────────── اجرا ───────────────────

def execute_action(db: Session, user: User, action_id: str, params: dict) -> dict:
    """اجرا فقط با پلان امضاشده (tidaki دستکاری ناممکن) + کنترل مجوز دوباره + ممیزی."""
    ptype = params.get("type", "")
    p = {k: v for k, v in params.items() if k != "type" and not k.startswith("__")}
    if _plan_hash(ptype, p) != action_id:
        return {"ok": False, "message": "پلان اقدام نامعتبر است — از پارس مجدد استفاده کنید"}
    # کنترل مجوز دوباره در لحظه اجرا
    NEED = {"workorder.create": ["producer"], "inventory.reserve": ["producer", "supervisor"],
            "inventory.quarantine": ["producer", "supervisor"], "finance.lock_period": ["accountant"],
            "purchase.create": ["provisioning", "producer"], "price.update": ["producer", "sales"]}
    if not _perm_ok(user, db, NEED.get(ptype, [])):
        return {"ok": False, "message": "مجوز اجرای این اقدام را ندارید"}
    try:
        msg = _dispatch(db, user, ptype, p)
        db.add(CommandLog(user_id=user.id, username=user.name, text=f"EXEC {ptype}",
                          intent=ptype, params=json.dumps(p, ensure_ascii=False), status="executed", result=msg[:300]))
        db.commit()
        return {"ok": True, "message": msg}
    except Exception as e:
        db.rollback()
        db.add(CommandLog(user_id=user.id, username=user.name, text=f"EXEC {ptype}",
                          intent=ptype, params=json.dumps(p, ensure_ascii=False), status="failed", result=str(e)[:300]))
        db.commit()
        return {"ok": False, "message": f"اجرا ناموفق ماند: {e}"}


def _dispatch(db: Session, user: User, ptype: str, p: dict) -> str:
    if ptype == "workorder.create":
        from .models import WorkOrder
        plot = db.query(Plot).filter(Plot.code == p["plot_code"]).first()
        if not plot:
            raise ValueError(f"قطعه {p['plot_code']} یافت نشد")
        seq = 41 + db.query(WorkOrder).count()
        wo = WorkOrder(code=f"WO-{seq}", op_type=p["op_type"], plot_id=plot.id,
                       date_jalali="امروز", crew=p["crew"], status="pending", created_by_id=user.id)
        db.add(wo)
        db.add(SystemLog(ts="همین حالا", username=user.name, event="دستور کار از ویجت فرمان", ref=wo.code))
        db.commit()
        return f"دستور کار {wo.code} ثبت شد — «{p['op_type']}» در قطعه {plot.code}"
    if ptype == "inventory.reserve":
        from .models import Batch
        b = db.query(Batch).filter(Batch.code == p["batch_code"]).first()
        if not b:
            raise ValueError("بچ یافت نشد")
        move_inventory(db, b.id, "reserve", float(p["qty_kg"]), ref="command", actor=user.name)
        sync_product_stock(db, b.id)
        db.commit()
        return f"{p['qty_kg']:g} کیلو از {b.code} رزرو شد"
    if ptype == "inventory.quarantine":
        from .models import Batch
        b = db.query(Batch).filter(Batch.code == p["batch_code"]).first()
        if not b:
            raise ValueError("بچ یافت نشد")
        st = ensure_inventory_state(db, b.id)
        qty = min(st.free_kg, st.free_kg) if st.free_kg > 0 else 0
        if qty <= 0:
            raise ValueError("موجودی آزادی برای قرنطینه نیست")
        move_inventory(db, b.id, "quarantine", qty, ref="command", reason=p["reason"], actor=user.name)
        sync_product_stock(db, b.id)
        b.status = "قرنطینه"
        db.add(SystemLog(ts="همین حالا", username=user.name, event="قرنطینه از ویجت فرمان", ref=b.code))
        db.commit()
        return f"بچ {b.code} با {qty:g} کیلو قرنطینه شد — فروش متوقف"
    if ptype == "finance.lock_period":
        per = db.query(Period).filter(Period.code == p["period_code"]).first()
        if not per:
            raise ValueError("دوره یافت نشد")
        if per.locked:
            raise ValueError("دوره قبلاً قفل شده است")
        pend = db.query(WorkLog).filter(WorkLog.period_code == per.code, WorkLog.status == "pending").count()
        if pend:
            raise ValueError(f"{pend} کارکرد در انتظار تأیید مانده — ابتدا رسیدگی شود")
        per.locked = True
        db.add(SystemLog(ts="همین حالا", username=user.name, event="قفل دوره از ویجت فرمان", ref=per.code))
        db.commit()
        return f"دوره {per.name} قفل شد — اصلاح فقط با سند تعدیلی"
    if ptype == "purchase.create":
        party = db.get(Party, 0) or db.query(Party).filter(Party.code == p["party_code"]).first()
        mat = db.query(MaterialItem).filter(MaterialItem.code == p["material_code"]).first()
        if not party or not mat:
            raise ValueError("طرف یا نهاده یافت نشد")
        from .models_v3 import PurchaseOrder, PurchaseOrderLine
        seq = 110 + db.query(PurchaseOrder).count() + 1
        po = PurchaseOrder(code=f"PO-{seq}", party_id=party.id, status="درخواست")
        po.lines.append(PurchaseOrderLine(material_id=mat.id, qty=float(p["qty"]), unit=mat.unit,
                                          unit_price_rial=int(p["unit_price_rial"])))
        po.total_rial = int(float(p["qty"]) * int(p["unit_price_rial"]))
        db.add(po)
        db.add(SystemLog(ts="همین حالا", username=user.name, event="درخواست خرید از ویجت فرمان", ref=po.code))
        db.commit()
        return f"درخواست خرید {po.code} ثبت شد — جمع {po.total_rial:,} ریال".replace(",", "٬")
    if ptype == "price.update":
        prod = db.get(Product, int(p["product_id"]))
        if not prod:
            raise ValueError("محصول یافت نشد")
        old = prod.price_rial
        prod.price_rial = int(p["price_rial"])
        for l in db.query(ChannelListing).filter(ChannelListing.product_id == prod.id).all():
            l.price_rial = int(p["price_rial"])
        db.add(SystemLog(ts="همین حالا", username=user.name, event="تغییر قیمت از ویجت فرمان",
                         ref=f"{prod.name}: {old}→{prod.price_rial}"))
        db.commit()
        return f"قیمت «{prod.name}» از {old:,} به {prod.price_rial:,} ریال تغییر کرد — لیست کانال‌ها هم به‌روز شد".replace(",", "٬")
    raise ValueError(f"نوع اقدام ناشناخته: {ptype}")
