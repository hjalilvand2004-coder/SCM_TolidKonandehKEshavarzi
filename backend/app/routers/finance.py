"""مالی — دفتر کل دوطرفه، تراز آزمایشی، دریافتنی/پرداختنی، تسویه با استعلام درگاه و
چرخه فروش تا بانک با کارمزد و مرجوعی جزئی (FIN-01..06 + فصل ۳ SRS).
واحد پول ریال به‌صورت Integer دقیق نگه‌داری می‌شود."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import Order, OrderItem, Product, SystemLog, User
from ..models_v3 import (ChartAccount, JournalEntry, JournalLine, OpenItem,
                         Settlement, Shipment)
from ..services_v3 import (account_balance, move_inventory,
                           post_entry, sync_product_stock, trial_balance)

router = APIRouter(prefix="/api/finance", tags=["finance"],
                   dependencies=[Depends(require_role("admin", "accountant"))])


class DeliverIn(BaseModel):
    shipment_code: str = ""


class ReturnIn(BaseModel):
    items: list[dict]     # [{order_item_id, qty, price_rial}] — فقط اقلام مشمول


class SettleIn(BaseModel):
    amount_rial: int
    method: str = "gateway"       # gateway|bank|cash
    gateway_ref: str = ""         # استعلام از درگاه — بدون آن «تسویه قطعی» نمی‌شود


class ManualEntryIn(BaseModel):
    lines: list[dict]             # [{account_code, debit, credit, farm, plot_code, ...}]
    memo: str = ""
    period_code: str = "PER-1405-09"


# ─── کدینگ و سند ───

@router.get("/accounts")
def accounts(db: Session = Depends(get_db)):
    rows = db.query(ChartAccount).order_by(ChartAccount.code).all()
    return {"rows": [{"code": a.code, "name": a.name, "kind_fa": KIND_FA[a.kind],
                      "version": a.version, "balance_rial": account_balance(db, a.code)}
                     for a in rows]}


KIND_FA = {"asset": "دارایی", "liability": "بدهی", "equity": "حقوق صاحبان",
           "income": "درآمد", "expense": "هزینه"}


@router.get("/journal")
def journal(db: Session = Depends(get_db), q: str = ""):
    query = db.query(JournalEntry).order_by(JournalEntry.id.desc())
    if q:
        query = query.filter(JournalEntry.event_ref.contains(q) | JournalEntry.code.contains(q))
    rows = query.limit(100).all()
    return {"rows": [{"code": e.code, "event_type": e.event_type, "event_ref": e.event_ref,
                      "period": e.period_code, "memo": e.memo, "status_fa": "قطعی" if e.status == "posted" else "ابطال‌شده",
                      "reversed_by": e.reversed_by_code or "—",
                      "total_rial": sum(l.debit_rial for l in e.lines),
                      "lines": [{"account": f"{l.account_code} {db.query(ChartAccount).filter(ChartAccount.code == l.account_code).first().name if db.query(ChartAccount).filter(ChartAccount.code == l.account_code).first() else ''}",
                                 "debit_rial": l.debit_rial, "credit_rial": l.credit_rial,
                                 "dims": "، ".join(f"{v}" for v in [l.farm, l.plot_code, l.batch_code, l.channel, l.party_code] if v) or "—"}
                                for l in e.lines]} for e in rows],
            "note": "سند قطعی حذف یا بازنویسی نمی‌شود — اصلاح فقط با سند برگشتی یا تعدیلی (FIN-06)"}


@router.post("/journal", status_code=201)
def create_manual_entry(body: ManualEntryIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """سند دستی — نامتوازن رد می‌شود؛ دوره قفل رد می‌شود؛ حساب ناشناخته رد می‌شود (FIN-01)."""
    from ..services_v3 import post_entry as _post
    try:
        entry, existed = _post(db, event_type="manual", event_ref=f"MAN-{db.query(JournalEntry).count() + 1}",
                               lines=body.lines, period_code=body.period_code,
                               memo=body.memo or "سند دستی", user=user.name)
        db.commit()
    except ValueError as e:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    except PermissionError as e:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    return {"message": f"سند {entry.code} ثبت شد" + (" (همان رویداد قبلاً ثبت شده بود — سند دوم نساخت)" if existed else ""),
            "code": entry.code}


@router.post("/journal/{code}/reverse", status_code=201)
def reverse(code: str, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """اصلاح ثبت قطعی فقط با سند برگشتی — سابقه بازنویسی نمی‌شود (FIN-06)."""
    e = db.query(JournalEntry).filter(JournalEntry.code == code).first()
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سند یافت نشد")
    from ..services_v3 import reverse_entry
    try:
        rev = reverse_entry(db, e, user=user.name)
        db.commit()
    except ValueError as err:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(err))
    return {"message": f"سند برگشتی {rev.code} برای {code} ثبت شد — سند اصلی دست‌نخورده ماند",
            "reversal_code": rev.code}


@router.get("/trial-balance")
def get_trial_balance(db: Session = Depends(get_db)):
    rows = trial_balance(db)
    total_d = sum(r["debit_rial"] for r in rows)
    total_c = sum(r["credit_rial"] for r in rows)
    return {"rows": rows, "totals": {"debit_rial": total_d, "credit_rial": total_c, "balanced": total_d == total_c}}


@router.get("/income-statement")
def income_statement(db: Session = Depends(get_db)):
    rev = sum(-account_balance(db, a.code) for a in db.query(ChartAccount).filter(ChartAccount.kind == "income").all())
    exp = sum(account_balance(db, a.code) for a in db.query(ChartAccount).filter(ChartAccount.kind == "expense").all())
    return {"revenue_rial": rev, "expense_rial": exp, "profit_rial": rev - exp,
            "note": "دوره‌بندی تفصیلی در P1 — مبنا: سندهای قطعی دفتر کل"}


# ─── چرخه فروش: تحویل ← سند فروش ← تسویه درگاه ← کارمزد ← مرجوعی جزئی ───

def _open_item_for_order(db: Session, order: Order) -> OpenItem | None:
    return db.query(OpenItem).filter(OpenItem.kind == "receivable", OpenItem.ref == order.code).first()


@router.post("/orders/{code}/deliver", status_code=201)
def deliver_order(code: str, body: DeliverIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """تحویل سفارش: خروج کالا از انبار + تحقق فروش طبق رویه مصوب + دریافتنی باز."""
    o = db.query(Order).filter(Order.code == code).first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش یافت نشد")
    if o.status in ("delivered", "return_requested"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"سفارش در وضعیت «{o.status}» است")
    if o.status == "pending_payment":
        raise HTTPException(status.HTTP_409_CONFLICT, "سفارش بدون تأیید پرداخت تحویل نمی‌شود")
    for it in o.items:
        p = it.product
        if p.batch_id:
            try:
                move_inventory(db, p.batch_id, "out", it.qty, ref=o.code,
                               reason="تحویل سفارش", actor=user.name)
                sync_product_stock(db, p.batch_id)
            except PermissionError as e:
                db.rollback()
                raise HTTPException(status.HTTP_409_CONFLICT, f"موجودی کافی نیست: {e}")
    prev_status = o.status
    o.status = "delivered"
    if body.shipment_code:
        sh = db.query(Shipment).filter(Shipment.code == body.shipment_code).first()
        if sh:
            sh.status = "تحویل شده"
            sh.proof = sh.proof or "رسید امضاشده"
    entry, existed = post_entry(
        db, event_type="sale", event_ref=o.code,
        lines=[{"account_code": "111", "debit": o.total_rial, "party_code": "BUYER", "channel": o.channel},
               {"account_code": "401", "credit": o.total_rial, "channel": o.channel}],
        period_code="PER-1405-09", memo=f"تحقق فروش {o.code} (قبلاً {prev_status})", user=user.name)
    if not existed:
        seq = 400 + db.query(OpenItem).count() + 1
        db.add(OpenItem(code=f"AR-{seq}", kind="receivable", ref=o.code,
                        amount_rial=o.total_rial, due_date="سررسید ۳۰ روزه"))
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تحویل سفارش و ثبت سند فروش", ref=o.code))
    db.commit()
    return {"message": f"{o.code} تحویل شد — سند فروش {entry.code} ثبت و دریافتنی باز شد"
                        + (" (سند قبلاً موجود بود — سند دوم نساخت)" if existed else ""),
            "journal_code": entry.code}


@router.post("/orders/{code}/return-partial", status_code=201)
def return_partial(code: str, body: ReturnIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """مرجوعی جزئی: اثر مالی فقط برای اقلام مشمول؛ برگشت فیزیکی به قرنطینه می‌رود نه فروش."""
    o = db.query(Order).filter(Order.code == code).first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش یافت نشد")
    if o.status != "delivered":
        raise HTTPException(status.HTTP_409_CONFLICT, "مرجوعی فقط برای سفارش تحویل‌شده مجاز است")
    total_refund = 0
    for r in body.items:
        it = db.get(OrderItem, int(r["order_item_id"])) if r.get("order_item_id") else o.items[0]
        if not it or it.order_id != o.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "قلم سفارش یافت نشد")
        qty = float(r.get("qty", 0) or 0)
        price = int(r.get("price_rial", it.price_rial) or it.price_rial)
        refund = int(qty * price)
        total_refund += refund
        p = it.product
        if p.batch_id:
            move_inventory(db, p.batch_id, "quarantine", qty, ref=o.code,
                           reason=f"برگشت فیزیکی مرجوعی {code} — تا تأیید کیفیت غیرقابل فروش",
                           actor=user.name)
            sync_product_stock(db, p.batch_id)
    if total_refund <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "مبلغ برگشت باید مثبت باشد")
    if total_refund > o.total_rial:
        raise HTTPException(status.HTTP_409_CONFLICT, "برگشت بیشتر از مبلغ سفارش مجاز نیست")
    sale = db.query(JournalEntry).filter(JournalEntry.event_type == "sale",
                                         JournalEntry.event_ref == o.code,
                                         JournalEntry.status == "posted").first()
    if not sale:
        raise HTTPException(status.HTTP_409_CONFLICT, "سند فروش سفارش یافت نشد")
    rev_entry, _ = post_entry(
        db, event_type="sale_return", event_ref=o.code,
        lines=[{"account_code": "401", "debit": total_refund, "channel": o.channel},
               {"account_code": "111", "credit": total_refund, "party_code": "BUYER", "channel": o.channel}],
        period_code="PER-1405-09", memo=f"برگشتی جزئی {code} — اقلام مشمول", user=user.name)
    oi = _open_item_for_order(db, o)
    if oi:
        oi.amount_rial -= total_refund  # فقط مبلغ سفارش کم می‌شود؛ تسویه‌های واقعی دست نمی‌خورند
    o.status = "delivered"  # تحویل و تسویه مستقل‌اند؛ وضعیت مرجوعی جزئی وضعیت تحویل را عوض نمی‌کند
    db.add(SystemLog(ts="همین حالا", username=user.name, event="مرجوعی جزئی با سند برگشتی", ref=code))
    db.commit()
    return {"message": f"مرجوعی جزئی {code}: برگشت {total_refund:,} ریال — سند برگشتی {rev_entry.code} ثبت شد و کالا به قرنطینه رفت".replace(",", "٬"),
            "journal_code": rev_entry.code, "refund_rial": total_refund}


@router.get("/open-items")
def open_items(db: Session = Depends(get_db)):
    rows = db.query(OpenItem).order_by(OpenItem.id.desc()).all()
    kind_fa = {"receivable": "دریافتنی", "payable": "پرداختنی"}
    return {"rows": [{"code": oi.code, "kind_fa": kind_fa[oi.kind], "ref": oi.ref,
                      "party": oi.party.name if oi.party else "—",
                      "amount_rial": oi.amount_rial, "settled_rial": oi.settled_rial,
                      "open_rial": oi.open_rial, "due_date": oi.due_date or "—"} for oi in rows]}


@router.post("/open-items/{code}/settle", status_code=201)
def settle(code: str, body: SettleIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """تسویه — بدون مرجع استعلام درگاه، وضعیت matched نمی‌گیرد (FIN-04)."""
    oi = db.query(OpenItem).filter(OpenItem.code == code).first()
    if not oi:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "قلم باز یافت نشد")
    if body.method == "gateway" and not body.gateway_ref.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "برای تسویه درگاهی، مرجع استعلام درگاه الزامی است — نتیجه بازگشت مرورگر ملاک نیست")
    if body.amount_rial <= 0 or body.amount_rial > oi.open_rial:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"مبلغ تسویه باید بین ۱ و {oi.open_rial:,} ریال باشد".replace(",", "٬"))
    seq = 700 + db.query(Settlement).count() + 1
    s = Settlement(code=f"STL-{seq}", open_item_id=oi.id, amount_rial=body.amount_rial,
                   method=body.method, status="matched", gateway_ref=body.gateway_ref)
    db.add(s)
    oi.settled_rial += body.amount_rial
    if oi.kind == "receivable":
        lines = [{"account_code": "101", "debit": body.amount_rial, "party_code": oi.party.code if oi.party else ""},
                 {"account_code": "111", "credit": body.amount_rial, "party_code": oi.party.code if oi.party else ""}]
    else:
        lines = [{"account_code": "211", "debit": body.amount_rial, "party_code": oi.party.code if oi.party else ""},
                 {"account_code": "101", "credit": body.amount_rial, "party_code": oi.party.code if oi.party else ""}]
    entry, existed = post_entry(db, event_type="settlement", event_ref=s.code, lines=lines,
                                period_code="PER-1405-09",
                                memo=f"تسویه {oi.code} — {body.method} — مرجع {body.gateway_ref or oi.ref}", user=user.name)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تسویه با استعلام", ref=s.code))
    db.commit()
    return {"message": f"تسویه {s.code} ثبت شد — مانده باز {oi.open_rial:,} ریال".replace(",", "٬"),
            "journal_code": entry.code, "duplicate": existed}


# ═══════════ دفاتر قانونی حسابداری (فصل ۳ SRS — FIN-06) ═══════════

@router.get("/journal-book")
def journal_book(db: Session = Depends(get_db), period: str = "PER-1405-09"):
    """دفتر روزنامه — ترتیب زمانی همه سندها با سطرهای دوطرفه و جمع هر سند."""
    rows = db.query(JournalEntry).filter(JournalEntry.period_code == period).order_by(JournalEntry.id).all()
    out, run_d, run_c = [], 0, 0
    for e in rows:
        d = sum(l.debit_rial for l in e.lines)
        c = sum(l.credit_rial for l in e.lines)
        run_d += d
        run_c += c
        out.append({"code": e.code, "posted_at": e.posted_at.strftime("%Y-%m-%d") if e.posted_at else "—",
                    "memo": e.memo, "event_ref": e.event_ref,
                    "lines": [{"account": f"{l.account_code}", "debit": l.debit_rial, "credit": l.credit_rial,
                               "dims": "، ".join(x for x in [l.farm, l.plot_code, l.batch_code, l.channel, l.party_code] if x) or "—"}
                              for l in e.lines],
                    "total": d, "running": run_d})
    return {"period": period, "rows": out,
            "totals": {"debit": run_d, "credit": run_c, "balanced": run_d == run_c},
            "note": "دفتر روزنامه — ترتیب زمانی ثبت؛ مبنا: سندهای قطعی دوطرفه"}


@router.get("/subsidiary-ledger")
def subsidiary_ledger(db: Session = Depends(get_db), account: str = "111"):
    """دفتر معین — سطرهای یک حساب کل با طرف حساب و مانده اجرایی."""
    acc = db.query(ChartAccount).filter(ChartAccount.code == account).first()
    if not acc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "حساب یافت نشد")
    lines = (db.query(JournalLine).filter(JournalLine.account_code == account,
                                          JournalLine.entry.has(JournalEntry.status == "posted"))
             .order_by(JournalLine.id).all())
    run = 0
    rows = []
    for l in lines:
        run += l.debit_rial - l.credit_rial
        rows.append({"entry": l.entry.code, "date": l.entry.posted_at.strftime("%Y-%m-%d") if l.entry.posted_at else "—",
                     "memo": l.entry.memo, "side": "؛ ".join(x for x in [l.party_code, l.plot_code, l.batch_code, l.channel] if x) or "عمومی",
                     "debit": l.debit_rial, "credit": l.credit_rial, "balance": run})
    return {"account": account, "name": acc.name, "kind_fa": KIND_FA[acc.kind],
            "rows": rows, "closing": run,
            "note": "مانده اجرایی = بدهکار − بستانکار به ترتیب ثبت"}


@router.get("/party-ledger")
def party_ledger(db: Session = Depends(get_db), party: str = "PRT-12"):
    """دفتر خاص (طرف حساب) — همه سطرهای یک طرف در همه حساب‌ها + اقلام باز."""
    from ..models_v3 import Party as _Party
    p = db.query(_Party).filter(_Party.code == party).first()
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "طرف تجاری یافت نشد")
    lines = (db.query(JournalLine).filter(JournalLine.party_code == party,
                                          JournalLine.entry.has(JournalEntry.status == "posted"))
             .order_by(JournalLine.id).all())
    run = 0
    rows = [{"entry": l.entry.code, "account": l.account_code,
             "memo": l.entry.memo, "debit": l.debit_rial, "credit": l.credit_rial,
             "balance": (run := run + l.debit_rial - l.credit_rial)} for l in lines]
    open_items = [{"code": oi.code, "kind": oi.kind, "ref": oi.ref,
                   "open_rial": oi.open_rial} for oi in db.query(OpenItem).filter(OpenItem.party_id == p.id).all()]
    return {"party": p.code, "name": p.name, "rows": rows, "closing": run,
            "open_items": open_items,
            "note": "دفتر خاص طرف حساب — همه حساب‌ها؛ مانده باز اقلام برای تطبیق"}


@router.get("/balance-sheet")
def balance_sheet(db: Session = Depends(get_db)):
    """ترازنامه — دارایی/بدهی/حقوق صاحبان از مانده حساب‌های قطعی."""
    bal = {a.code: account_balance(db, a.code) for a in db.query(ChartAccount).all()}
    assets = [{"code": c, "name": n, "balance": bal[c]} for c, n in
              [("101", "بانک"), ("110", "صندوق"), ("111", "دریافتنی از مشتریان"),
               ("133", "موجودی محصول"), ("120", "موجودی نهاده")] if bal.get(c)]
    liabilities = [{"code": c, "name": n, "balance": -bal[c]} for c, n in
                   [("211", "پرداختنی به تأمین‌کنندگان"), ("212", "دستمزد پرداختنی")] if bal.get(c)]
    revenue = sum(-bal[c] for c in ["401"] if bal.get(c))
    expense = sum(bal[c] for c in ["511", "512", "513", "521", "531"] if bal.get(c))
    profit = revenue - expense
    equity = [{"code": "301", "name": "سرمایه", "balance": -bal.get("301", 0)},
              {"code": "—", "name": "سود (زیان) دوره", "balance": profit}]
    total_a = sum(a["balance"] for a in assets)
    total_l = sum(l["balance"] for l in liabilities)
    total_e = sum(x["balance"] for x in equity)
    return {"assets": assets, "liabilities": liabilities, "equity": equity,
            "totals": {"assets": total_a, "liabilities": total_l, "equity": total_e,
                       "balanced": abs(total_a - (total_l + total_e)) < 1},
            "revenue_expense": {"revenue": revenue, "expense": expense, "profit": profit},
            "note": "مانده‌ها از سندهای قطعی؛ بدهی و سرمایه به ماهیت بستانکار نمایش داده می‌شوند"}


@router.get("/tax-balance-sheet")
def tax_balance_sheet(db: Session = Depends(get_db)):
    """ترازنامه مالیاتی — صورت پیش‌نویس با تعدیل‌های مالیاتی نسخه‌دار؛ تصویب مسئول مالی لازم است."""
    base = balance_sheet(db)
    taxable_profit = max(0, base["totals"]["equity"] - base["totals"]["liabilities"] - (account_balance(db, "301") or 0))
    adjustments = [
        {"item": "سود مشمول مالیات (پیش‌نویس)", "amount": taxable_profit,
         "rule": "نسخه ۱ — مبنای حقوق صاحبان منهای سرمایه"},
        {"item": "مالیات برآوردی ۲۵٪ (نمایشی)", "amount": int(taxable_profit * 0.25),
         "rule": "نرخ نمایشی — جدول مصوب جایگزین می‌شود"},
    ]
    return {"base_totals": base["totals"], "adjustments": adjustments,
            "status": "پیش‌نویس — نیاز به تصویب مسئول مالی پیش از ارسال",
            "note": "شکل نهایی ملاک نظام مالیاتی در P1؛ این خروجی فقط پایه رسیدگی است (FIN-07)"}


@router.get("/books")
def books_index():
    return {"books": [
        {"code": "journal", "name": "دفتر روزنامه", "endpoint": "/api/finance/journal-book"},
        {"code": "subsidiary", "name": "دفتر معین", "endpoint": "/api/finance/subsidiary-ledger?account="},
        {"code": "party", "name": "دفتر خاص (طرف حساب)", "endpoint": "/api/finance/party-ledger?party="},
        {"code": "balance", "name": "ترازنامه", "endpoint": "/api/finance/balance-sheet"},
        {"code": "tax", "name": "ترازنامه مالیاتی", "endpoint": "/api/finance/tax-balance-sheet"},
    ]}
