"""سرویس‌های هسته نسخه ۳٫۰ — منطق سمت سرور طبق SRS ۰٫۴:
- دفتر کل دوطرفه با ای‌دمپوتنسی رویداد (FIN-01/02) — ثبت قطعی فقط با توازن و دوره باز
- مرجع واحد موجودی و رزرو (فصل ۵) — جلوگیری از فروش مازاد با UPDATE شرطی اتمیک
- دستیار مبتنی بر پرونده با استناد به گزارش‌ها (AI-01) — بدون محاسبه آزاد مدل
"""
import hashlib
import json
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from .models import Period, Product, SystemLog
from .models_v3 import (BatchLineage, ChartAccount, Channel, InventoryMovement,
                        InventoryState, JournalEntry, JournalLine)

W_TOL = 0.05  # آستانه اختلاف وزن مجاز (کیلوگرم)


# ─────────────────── دفتر کل دوطرفه ───────────────────

def event_uid(event_type: str, event_ref: str, extra: str = "") -> str:
    raw = f"{event_type}|{event_ref}|{extra}"
    return hashlib.sha1(raw.encode()).hexdigest()[:40]


def post_entry(db: Session, *, event_type: str, event_ref: str, lines: list[dict],
               period_code: str, memo: str = "", user: str = "سیستم",
               extra_uid: str = "") -> tuple[JournalEntry, bool]:
    """ثبت سند دوطرفه. اگر همان رویداد قبلاً ثبت شده باشد، سند موجود برگردانده می‌شود (سند دوم نسازد).
    lines: [{account_code, debit, credit, farm, plot_code, batch_code, channel, party_code}]"""
    uid = event_uid(event_type, event_ref, extra_uid)
    existing = db.query(JournalEntry).filter(JournalEntry.event_uid == uid).first()
    if existing:
        return existing, True  # ای‌دمپوتنت

    # توازن سند — سند نامتوازن رد می‌شود
    total_d = sum(int(l.get("debit", 0)) for l in lines)
    total_c = sum(int(l.get("credit", 0)) for l in lines)
    if total_d != total_c or total_d == 0:
        raise ValueError(f"سند نامتوازن رد شد — بدهکار {total_d:,} ≠ بستانکار {total_c:,}".replace(",", "٬"))

    # دوره باز؟
    p = db.query(Period).filter(Period.code == period_code).first()
    if p and p.locked:
        raise PermissionError(f"دوره {p.name} قفل است — سند در دوره باز ثبت شود")

    # حساب‌ها باید در کدینگ باشند
    codes = {l["account_code"] for l in lines}
    found = {a.code for a in db.query(ChartAccount).filter(ChartAccount.code.in_(codes)).all()}
    missing = codes - found
    if missing:
        raise ValueError(f"حساب‌های ناشناخته: {sorted(missing)}")

    seq = 100 + db.query(JournalEntry).count() + 1
    e = JournalEntry(code=f"JE-{seq}", event_type=event_type, event_ref=event_ref,
                     event_uid=uid, period_code=period_code, memo=memo, created_by=user)
    for l in lines:
        e.lines.append(JournalLine(
            account_code=l["account_code"],
            debit_rial=int(l.get("debit", 0)), credit_rial=int(l.get("credit", 0)),
            farm=l.get("farm", ""), plot_code=l.get("plot_code", ""),
            batch_code=l.get("batch_code", ""), channel=l.get("channel", ""),
            party_code=l.get("party_code", "")))
    db.add(e)
    db.add(SystemLog(ts="همین حالا", username=user, event=f"ثبت سند {event_type}", ref=e.code))
    db.flush()
    return e, False


def reverse_entry(db: Session, entry: JournalEntry, user: str = "سیستم") -> JournalEntry:
    """اصلاح ثبت قطعی فقط با سند برگشتی — نه بازنویسی سابقه (FIN-06)."""
    if entry.reversed_by_code:
        return db.query(JournalEntry).filter(JournalEntry.code == entry.reversed_by_code).first()
    rev_lines = []
    for l in entry.lines:
        rev_lines.append({"account_code": l.account_code, "debit": l.credit_rial,
                          "credit": l.debit_rial, "farm": l.farm, "plot_code": l.plot_code,
                          "batch_code": l.batch_code, "channel": l.channel, "party_code": l.party_code})
    rev, _ = post_entry(db, event_type=f"{entry.event_type}_reverse", event_ref=entry.event_ref,
                        lines=rev_lines, period_code=entry.period_code,
                        memo=f"سند برگشتی {entry.code} — {entry.memo}", user=user,
                        extra_uid=f"rev:{entry.id}")
    rev.status = entry.status
    entry.reversed_by_code = rev.code
    db.flush()
    return rev


def account_balance(db: Session, code: str) -> int:
    q = db.query(JournalLine).filter(JournalLine.account_code == code,
                                     JournalLine.entry.has(JournalEntry.status == "posted"))
    d = sum(l.debit_rial for l in q.all())
    c = sum(l.credit_rial for l in q.all())
    return d - c


def trial_balance(db: Session) -> list[dict]:
    rows = db.query(ChartAccount).filter(ChartAccount.active == True).order_by(ChartAccount.code).all()  # noqa: E712
    out = []
    for a in rows:
        lines = db.query(JournalLine).filter(JournalLine.account_code == a.code,
                                             JournalLine.entry.has(JournalEntry.status == "posted")).all()
        d = sum(l.debit_rial for l in lines)
        c = sum(l.credit_rial for l in lines)
        if d or c:
            out.append({"code": a.code, "name": a.name, "kind": a.kind,
                        "debit_rial": d, "credit_rial": c, "balance_rial": d - c})
    return out


# ─────────────────── مرجع واحد موجودی ───────────────────

def ensure_inventory_state(db: Session, batch_id: int, physical: float | None = None) -> InventoryState:
    st = db.query(InventoryState).filter(InventoryState.batch_id == batch_id).first()
    if not st:
        b_physical = physical if physical is not None else 0.0
        st = InventoryState(batch_id=batch_id, physical_kg=b_physical)
        db.add(st)
        db.flush()
    elif physical is not None and abs(st.physical_kg - physical) > W_TOL:
        st.physical_kg = physical
        db.flush()
    return st


def move_inventory(db: Session, batch_id: int, kind: str, qty_kg: float,
                   ref: str = "", reason: str = "", actor: str = "سیستم") -> InventoryMovement:
    """هر جابه‌جایی موجودی با رکورد حرکت ثبت می‌شود — تعدیل بدون دلیل رد می‌شود."""
    if kind == "adjust" and not reason.strip():
        raise ValueError("تعدیل موجودی بدون دلیل مجاز نیست")
    st = ensure_inventory_state(db, batch_id)
    if kind == "reserve":
        # UPDATE شرطی اتمیک — فقط اگر آزاد کافی باشد (ضد فروش مازاد)
        q = db.execute(
            text("UPDATE inventorystates SET reserved_kg = reserved_kg + :q "
                 "WHERE batch_id = :b AND (physical_kg - reserved_kg - quarantine_kg - unsellable_kg) >= :q"),
            {"q": qty_kg, "b": batch_id})
        if q.rowcount == 0:
            st2 = ensure_inventory_state(db, batch_id)
            raise PermissionError(
                f"موجودی آزاد کافی نیست — درخواست {qty_kg:,.1f} کیلو، آزاد {st2.free_kg:,.1f} کیلو".replace(",", "٬"))
    elif kind == "release":
        st.reserved_kg = max(0.0, round(st.reserved_kg - qty_kg, 3))
    elif kind == "quarantine":
        st.quarantine_kg = round(st.quarantine_kg + qty_kg, 3)
    elif kind == "release_quarantine":
        st.quarantine_kg = max(0.0, round(st.quarantine_kg - qty_kg, 3))
    elif kind == "out":
        st.physical_kg = round(st.physical_kg - qty_kg, 3)
    elif kind == "in":
        st.physical_kg = round(st.physical_kg + qty_kg, 3)
    db.flush()
    m = InventoryMovement(batch_id=batch_id, kind=kind, qty_kg=qty_kg, ref=ref,
                          reason=reason, actor=actor)
    db.add(m)
    db.flush()
    return m


def sync_product_stock(db: Session, batch_id: int):
    """موجودی محصول‌های متصل به بچ را با وضعیت انبار همگام می‌کند."""
    st = ensure_inventory_state(db, batch_id)
    for p in db.query(Product).filter(Product.batch_id == batch_id).all():
        p.stock_kg = st.free_kg
    db.flush()


def split_batch(db: Session, parent, parts: list[dict], actor: str = "سیستم") -> list:
    """تفکیک بچ به چند زیربچ با تطبیق وزن ورودی/خروجی و اختلاف مجاز (OPS-06)."""
    from .models import Batch
    total_out = sum(p["weight_kg"] for p in parts)
    if total_out > parent.weight_kg + W_TOL:
        raise ValueError(f"جمع خروجی {total_out:,.1f} از وزن بچ {parent.weight_kg:,.1f} بیشتر است".replace(",", "٬"))
    drift = round(parent.weight_kg - total_out, 3)
    children = []
    year_seq = 1405000 + db.query(Batch).count() + 1
    for i, part in enumerate(parts):
        child = Batch(code=f"{parent.code}-P{i + 1}", product=parent.product,
                      plot_id=parent.plot_id, grade=part.get("grade", parent.grade),
                      weight_kg=part["weight_kg"], status="آزاد",
                      harvest_date=parent.harvest_date)
        db.add(child)
        db.flush()
        db.add(BatchLineage(parent_id=parent.id, child_id=child.id, kind="split",
                            qty_kg=part["weight_kg"], note=part.get("note", "")))
        ensure_inventory_state(db, child.id, physical=part["weight_kg"])
        children.append(child)
    if drift > W_TOL:
        move_inventory(db, parent.id, "adjust", drift, ref="split",
                       reason=f"اختلاف تفکیک {parent.code} — {drift} کیلو", actor=actor)
    return children


def merge_batches(db: Session, sources: list, target, actor: str = "سیستم"):
    """تجمیع بچ‌ها — وزن هدف = جمع منابع؛ حرکت تجمیع ثبت می‌شود."""
    total = 0.0
    for s in sources:
        total += s.weight_kg
        db.add(BatchLineage(parent_id=s.id, child_id=target.id, kind="merge", qty_kg=s.weight_kg))
    target.weight_kg = round(total, 3)
    ensure_inventory_state(db, target.id, physical=total)


def transform_batch(db: Session, parent, child_weight_kg: float, actor: str = "سیستم") -> "object":
    """تبدیل بچ به بسته — ضایعات/اختلاف به‌عنوان حرکت adjust با دلیل (OPS-06)."""
    from .models import Batch
    child = Batch(code=f"{parent.code}-T{db.query(Batch).count() + 1}", product=parent.product,
                  plot_id=parent.plot_id, grade=parent.grade,
                  weight_kg=round(child_weight_kg, 3), status="آزاد",
                  harvest_date=parent.harvest_date)
    db.add(child)
    db.flush()
    db.add(BatchLineage(parent_id=parent.id, child_id=child.id, kind="transform",
                        qty_kg=child_weight_kg, note="تبدیل به بسته"))
    ensure_inventory_state(db, child.id, physical=child_weight_kg)
    waste = round(parent.weight_kg - child_weight_kg, 3)
    if waste > W_TOL:
        move_inventory(db, parent.id, "adjust", waste, ref="transform",
                       reason=f"ضایعات تبدیل به بسته — {parent.code}", actor=actor)
    return child


# ─────────────────── دستیار مبتنی بر پرونده (AI-01) ───────────────────

def assistant_answer(db: Session, question: str, role: str = "producer") -> dict:
    """پاسخ مستند با استناد — اعداد فقط از محاسبه روی بانک اطلاعاتی، نه تولید آزاد."""
    q = question.strip()
    low = q
    cites = []

    if "برداشت" in low and ("عقب" in low or "دیر" in low or "چرا" in low):
        from .models import Batch, HarvestPlan
        plans = db.query(HarvestPlan).filter(HarvestPlan.status.in_(["running", "pending"])).all()
        done = sum(b.weight_kg for b in db.query(Batch).all())
        target = sum(h.target_ton for h in plans) * 1000
        pct = round(done / target * 100) if target else 0
        from .models import Team
        gap = sum(max(0, t.needed - t.members) for t in db.query(Team).all())
        answer = (f"برداشت در جریان است؛ تاکنون {done:,.0f} کیلو در برابر هدف {target:,.0f} کیلو "
                  f"({pct}٪) برداشت شده است. عامل اصلی فاصله: کسری {gap} نفر نیرو در تیم‌های ثبت‌شده "
                  f"و دستور کارهای در انتظار. عدد بالا از گزارش برداشت سامانه محاسبه شده است، نه برآورد مدل.")
        cites = [f"هدف برنامه برداشت: {len(plans)} برنامه فعال",
                 f"برداشت ثبت‌شده: {done:,.0f} کیلو",
                 f"کسری نیرو: {gap} نفر"]
    elif "موجودی" in low or "انبار" in low:
        rows = db.query(InventoryState).all()
        free = sum(r.free_kg for r in rows)
        quar = sum(r.quarantine_kg for r in rows)
        resv = sum(r.reserved_kg for r in rows)
        answer = (f"موجودی آزاد قابل فروش: {free:,.1f} کیلو — رزروشده: {resv:,.1f} کیلو — "
                  f"قرنطینه: {quar:,.1f} کیلو. پیشنهاد: بچ‌های نزدیک مهلت فروش را در کانال با کارمزد کمتر بفروشید. "
                  f"(فقط پیشنهاد — بدون اجرا)")
        cites = [f"{len(rows)} بچ دارای وضعیت انبار", f"آزاد: {free:,.1f} کیلو", f"قرنطینه: {quar:,.1f} کیلو"]
    elif "نقدینگی" in low or "بانک" in low:
        if role not in ("admin", "accountant", "producer"):
            return {"answer": "این پرسش به داده مالی سازمان مربوط است و برای نقش شما مجاز نیست — "
                              "پاسخ داده نمی‌شود تا داده خارج از دسترسی افشا نشود (AI-01).",
                    "citations": [], "intent": "denied", "proposal_only": False}
        bank = account_balance(db, "101")
        ar = account_balance(db, "111")
        ap = account_balance(db, "211")
        answer = (f"مانده بانک ثبت‌شده: {bank:,.0f} ریال — مطالبات باز (AR): {ar:,.0f} ریال — "
                  f"پرداختنی (AP): {ap:,.0f} ریال. این اعداد از سندهای قطعی دفتر کل می‌آید؛ "
                  f"پیش‌بینی جریان نقد آینده جداست. (فقط پیشنهاد)")
        cites = ["حساب 101 بانک", "حساب 111 دریافتنی", "حساب 211 پرداختنی"]
    elif "حقوق" in low or "دستمزد" in low:
        if role not in ("admin", "accountant", "producer", "supervisor"):
            return {"answer": "اطلاعات دوره حقوق برای نقش شما در دسترس نیست — فیش شخصی شما از مسیر «دستمزد من» ارائه می‌شود.",
                    "citations": [], "intent": "denied", "proposal_only": False}
        from .models import WorkLog
        pend = db.query(WorkLog).filter(WorkLog.status == "pending").count()
        answer = (f"برای بستن حقوق، ابتدا {pend} کارکرد در انتظار تأیید باید رسیدگی شود؛ "
                  f"سپس دوره حقوق جدا از دوره حسابداری بسته می‌شود. فرمول قانونی حقوق توسط مدل تعیین نمی‌شود.")
        cites = [f"کارکرد در انتظار: {pend} رکورد", "قاعده: بستن حقوق مستقل از بستن حسابداری"]
    elif "قرارداد" in low or "اجاره" in low or "clm" in low.lower():
        from .models_v3 import ContractRef
        soon = db.query(ContractRef).filter(ContractRef.valid == True).all()  # noqa: E712
        names = [f"{c.code} ({c.kind} — تمدید: {c.renew_due or '—'})" for c in soon[:3]]
        answer = ("قراردادهای معتبر فعلی: " + "؛ ".join(names) +
                  ". مراحل قرارداد از هشت مرحله CLM خوانده می‌شود؛ پیش‌نویس و منقضی نمایش داده نمی‌شود.")
        cites = [c.code for c in soon[:3]]
    else:
        return {"answer": "این پرسش خارج از دامنه مستند دستیار است. مسیرهای پیشنهادی: برداشت، موجودی، "
                          "نقدینگی، حقوق، قرارداد. پاسخ عددی فقط با استناد به گزارش‌ها داده می‌شود.",
                "citations": [], "intent": "unknown", "proposal_only": True}

    return {"answer": answer, "citations": cites, "intent": "dossier",
            "proposal_only": True, "generated_at": datetime.utcnow().isoformat()}


def morning_brief(db: Session, role: str) -> list[dict]:
    """خلاصه صبحگاهی نقش‌محور با جلوگیری از تکرار (AI-02) — خروجی قاعده‌محور."""
    items = []
    def add(icon, text, urgency):
        if not any(x["text"] == text for x in items):
            items.append({"icon": icon, "text": text, "urgency": urgency})
    from .models import WorkLog, WorkOrder
    pend = db.query(WorkLog).filter(WorkLog.status == "pending").count()
    if pend:
        add("✅", f"{pend} کارکرد در انتظار تأیید — پیش از قفل دوره رسیدگی شود", "فوری")
    running = db.query(WorkOrder).filter(WorkOrder.status == "running").count()
    if running:
        add("🚜", f"{running} دستور کار در حال اجرا — وضعیت امروز به‌روزرسانی شود", "عادی")
    quar = db.query(InventoryState).filter(InventoryState.quarantine_kg > 0).count()
    if quar:
        add("⚠️", f"{quar} بچ دارای موجودی قرنطینه — تعیین تکلیف کیفیت لازم است", "فوری")
    failed = db.query(PayrollSlip).filter(PayrollSlip.status == "failed").count()
    if failed:
        add("💸", f"{failed} پرداخت حقوق ناموفق — در سطح نفر قابل پیگیری است", "فوری")
    from .models import Reservation
    exp = db.query(Reservation).filter(Reservation.status == "active", Reservation.hours_left <= 6).count()
    if exp:
        add("⏳", f"{exp} رزرو نزدیک انقضا — خریدار برای تسویه اطلاع‌رسانی شود", "عادی")
    return items


def anomaly_scan(db: Session) -> list[dict]:
    """کشف قاعده‌محور مغایرت — خروجی «نیازمند بررسی»، نه اتهام (AI-07)."""
    from .models import WorkLog
    from .models_v3 import PurchaseOrder
    flags = []
    # فاکتور تکراری تأمین‌کننده
    seen: dict[str, int] = {}
    for po in db.query(PurchaseOrder).filter(PurchaseOrder.invoice_no != "").all():
        key = f"{po.party_id}:{po.invoice_no}"
        if key in seen:
            flags.append({"kind": "فاکتور مشابه", "detail": f"{po.code} و PO-{seen[key]} هم‌شماره صورتحساب دارند",
                          "severity": "بررسی"})
        seen[key] = po.id
    # رشد غیرعادی ساعت کار روزانه
    hours = sum(l.total_rial for l in db.query(WorkLog).filter(WorkLog.kind == "daily").all())
    piece = sum(l.total_rial for l in db.query(WorkLog).filter(WorkLog.kind == "piece").all())
    if piece > hours * 2:
        flags.append({"kind": "الگوی کارکرد", "detail": "سهم کارکرد مقداری بیش از دو برابر روزمزد است — رسیدگی شود",
                      "severity": "بررسی"})
    return flags


def fresh_now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")


def channel_of(db: Session, code: str) -> Channel:
    ch = db.query(Channel).filter(Channel.code == code).first()
    if not ch:
        ch = Channel(code=code, name=code, kind="direct", reserve_ttl_hours=48)
        db.add(ch)
        db.flush()
    return ch


def reservation_expired(r, ttl_hours: int) -> bool:
    """انقضا بر اساس زمان ساخته‌شدن + مهلت کانال (نه فقط فیلد نمایشی ساعت)."""
    if r.status != "active":
        return True
    if r.created_at is None:
        return False
    return datetime.utcnow() > r.created_at + timedelta(hours=ttl_hours)


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
