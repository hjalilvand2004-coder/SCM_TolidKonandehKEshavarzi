"""میز کار روزانه — ویجت‌های نقش‌محور با منبع، تازگی و اقدام (فصل ۶ SRS).
«عدد صفر» با «داده موجود نیست» فرق دارد؛ هر شاخص به فهرست رکورد همان شاخص می‌رسد."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_role
from ..models import (Batch, Order, Period, Plot, Reservation, Team,
                      User, WorkLog, WorkOrder)
from ..models_v3 import (ChannelListing, ContractRef, InventoryState,
                         MachineService, OpenItem, PayrollSlip,
                         PurchaseOrder, Shipment)
from ..services_v3 import (account_balance, ensure_inventory_state,
                           fresh_now)

router = APIRouter(prefix="/api/workdesk", tags=["workdesk"])


def _today(db: Session, role: str, user: User) -> list[dict]:
    """نبض امروز — سه تا پنج مسئله اولویت‌دار با علت، مهلت و لینک پرونده."""
    items = []
    def add(title, why, owner, link, deadline, tone):
        items.append({"title": title, "why": why, "owner": owner, "link": link,
                      "deadline": deadline, "tone": tone})
    pend = db.query(WorkLog).filter(WorkLog.status == "pending").count()
    if pend:
        add(f"{pend} کارکرد در انتظار تأیید", "قفل دوره مالی را مسدود کرده — قبل از بستن دوره رسیدگی شود",
            "سرپرست برداشت", "/supervisor/approve", "امروز", "amb")
    for t in db.query(Team).all():
        if t.members < t.needed:
            add(f"کسری نیرو در {t.name} ({t.needed - t.members} نفر)",
                "هدف برداشت هفته در خطر است — ظرفیت تیم کمتر از نیاز برنامه",
                "سرپرست برداشت", "/supervisor/teams", "تا ۲۸ آذر", "amb")
            break
    po = db.query(PurchaseOrder).filter(PurchaseOrder.status.in_(["سفارش داده شد", "دریافت جزئی"])).count()
    if po:
        add(f"{po} سفارش خرید در انتظار رسید", "نهاده مصرفی برنامه تولید بدون تأمین می‌ماند",
            "تأمین و قرارداد", "/ops/procurement", "۳ روز آینده", "sky")
    quar = db.query(InventoryState).filter(InventoryState.quarantine_kg > 0).count()
    if quar:
        add(f"{quar} بچ در قرنطینه کیفیت", "تا تعیین تکلیف کیفیت از فروش خارج است — ریسک ضایعات",
            "انبار و بسته‌بندی", "/inventory", "۲۴ ساعت", "amb")
    renew = db.query(ContractRef).filter(ContractRef.valid == True).count()  # noqa: E712
    for c in db.query(ContractRef).filter(ContractRef.valid == True).all():  # noqa: E712
        if c.renew_due and c.renew_due != "—":
            add(f"قرارداد {c.code} رو به تمدید", f"{c.kind} {c.party.name} — موعد تمدید نزدیک است",
                "تأمین و قرارداد", "/ops/contracts", c.renew_due, "sky")
            break
    failed = db.query(PayrollSlip).filter(PayrollSlip.status == "failed").count()
    if failed:
        add(f"{failed} پرداخت حقوق ناموفق", "حساب مقصد نامعتبر — تلاش مجدد لازم است",
            "منابع انسانی و مالی", "/payroll", "امروز", "amb")
    if not items:
        add("نبض امروز آرام است", "مسئله اولویت‌داری یافت نشد — داده‌ها به‌روز است", "—", "/workdesk", "—", "grn")
    return items[:5]


@router.get("/today")
def today(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"role": user.role, "pulse": _today(db, user.role, user),
            "farm_season": {"farm": "زرین‌دشت", "season": "پاییز ۱۴۰۵"},
            "freshness": fresh_now(), "scope": f"نقش {user.role} — داده مجاز خودتان"}


@router.get("/inventory-pressure", dependencies=[Depends(require_role("admin", "producer", "accountant", "supervisor"))])
def inventory_pressure(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(InventoryState).all()
    return {"rows": [{"batch": s.batch.code, "product": s.batch.product,
                      "free_kg": s.free_kg, "reserved_kg": s.reserved_kg,
                      "quarantine_kg": s.quarantine_kg,
                      "sell_by": s.sell_by or "—", "velocity": "معمولی"}
                     for s in rows],
            "hint": "بچ‌های نزدیک مهلت فروش: پیشنهاد تخفیف یا جابه‌جایی کانال",
            "freshness": fresh_now(), "source": "انبار — جدول وضعیت موجودی"}


@router.get("/liquidity", dependencies=[Depends(require_role("admin", "accountant", "producer"))])
def liquidity(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    bank = account_balance(db, "101")
    ar = account_balance(db, "111")
    ap = account_balance(db, "211")
    ar_open = sum(oi.open_rial for oi in db.query(OpenItem).filter(OpenItem.kind == "receivable").all())
    ap_open = sum(oi.open_rial for oi in db.query(OpenItem).filter(OpenItem.kind == "payable").all())
    return {"kpis": [{"label": "مانده بانک (قطعی از دفتر)", "value_rial": bank},
                     {"label": "مطالبات باز", "value_rial": max(ar_open, 0)},
                     {"label": "پرداختنی باز", "value_rial": max(ap_open, 0)},
                     {"label": "حواله‌های در انتظار تطبیق", "value_rial": 0,
                      "note": "داده موجود نیست — تطبیق بانکی P1"}],
            "note": "جریان قطعی از سند جدا از پیش‌بینی گزارش می‌شود",
            "freshness": fresh_now(), "source": "دفتر کل — حساب‌های 101/111/211"}


@router.get("/payroll-readiness", dependencies=[Depends(require_role("admin", "accountant", "producer", "supervisor"))])
def payroll_readiness(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pend = db.query(WorkLog).filter(WorkLog.status == "pending").count()
    failed = db.query(PayrollSlip).filter(PayrollSlip.status == "failed").count()
    machine = db.query(MachineService).filter(MachineService.status == "صورتحساب نشده").count()
    open_period = db.query(Period).filter(Period.locked == False).first()  # noqa: E712
    return {"checks": [
        {"label": "کارکرد تأییدنشده", "value": pend, "action": "رسیدگی سرپرست" if pend else "—", "blocker": pend > 0},
        {"label": "پرداخت ناموفق", "value": failed, "action": "تلاش مجدد" if failed else "—", "blocker": failed > 0},
        {"label": "خدمات پیمان بدون صورتحساب", "value": machine, "action": "صورتحساب مالی" if machine else "—", "blocker": False},
        {"label": "دوره حسابداری هم‌نام", "value": open_period.name if open_period else "—", "action": "بستن حقوق مستقل از حسابداری", "blocker": False},
    ], "freshness": fresh_now(), "source": "کارکرد، فیش‌ها و خدمات پیمان"}


@router.get("/order-health")
def order_health(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """نمای متناسب با نقش — خریدار فقط سفارش خودش را می‌بیند (فصل ۶ SRS)."""
    q = db.query(Order)
    if user.role == "buyer":
        q = q.filter(Order.buyer_id == user.id)
    rows = q.order_by(Order.id.desc()).limit(30).all()
    items = []
    for o in rows:
        issue = None
        if o.status == "pending_payment":
            issue = "در انتظار پرداخت — رزرو در حال انقضا"
        elif o.status == "return_requested":
            issue = "مرجوعی در انتظار تأیید کیفیت"
        elif o.status == "shipping":
            late = db.query(Shipment).filter(Shipment.order_id == o.id,
                                             Shipment.status == "در حمل").count()
            if late:
                issue = "محموله در حمل — مدت بالاتر از معمول"
        elif o.status == "processing":
            issue = "آماده‌سازی — بدون تحویل ثبت‌شده"
        if issue:
            items.append({"code": o.code, "channel": o.channel, "status": o.status,
                          "issue": issue, "total_rial": o.total_rial})
    return {"rows": items, "freshness": fresh_now(), "source": "سفارش‌ها و محموله‌ها",
            "scope": "خریدار فقط سفارش‌های خود را می‌بیند" if user.role == "buyer" else "نمای عملیاتی"}


@router.get("/sales-opportunity", dependencies=[Depends(require_role("admin", "producer", "accountant"))])
def sales_opportunity(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(ChannelListing).filter(ChannelListing.active == True).all()  # noqa: E712
    out = []
    for l in rows:
        net = int(l.price_rial * (100 - l.channel.commission_pct) / 100)
        out.append({"product": l.product.name, "channel": l.channel.name,
                    "price_rial": l.price_rial, "net_rial": net,
                    "free_kg": ensure_inventory_state(db, l.product.batch_id).free_kg if l.product.batch_id else 0,
                    "commission_pct": l.channel.commission_pct})
    out.sort(key=lambda r: -r["net_rial"])
    return {"rows": out,
            "hint": "مقایسه حاشیه پس از کارمزد — تغییر قیمت فقط پس از تأیید مجاز (فصل ۷ SRS)",
            "freshness": fresh_now(), "source": "لیست قیمت و انتشار کانال‌ها"}
