"""گزارش‌های تحلیلی و هوشمند برای مدیر سامانه و تولیدکننده (فصل ۶ و ۱۰ SRS ۰٫۴).
همه اعداد از محاسبه روی بانک اطلاعاتی؛ خروجی آماده نمودار با منبع و تازگی."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import (Batch, Order, OrderItem, Product, Team, User,
                      WorkLog, WorkOrder)
from ..models_v3 import (ChannelListing, InventoryState, JournalEntry,
                         JournalLine, OpenItem, PurchaseOrder, Shipment)
from ..services_v3 import account_balance, anomaly_scan, fresh_now

router = APIRouter(prefix="/api/analytics", tags=["analytics"],
                   dependencies=[Depends(require_role("admin", "producer", "accountant"))])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    """نمای کلان درآمد/حاشیه/بهره‌وری — به تفکیک کانال و محصول."""
    # درآمد هفتگی از سندهای فروش قطعی
    sales = db.query(JournalEntry).filter(JournalEntry.event_type == "sale").all()
    weekly: dict[str, int] = {}
    for e in sales:
        wk = e.posted_at.strftime("هفته %V") if e.posted_at else "دوره جاری"
        weekly[wk] = weekly.get(wk, 0) + sum(l.credit_rial for l in e.lines if l.account_code == "401")
    weekly_data = [{"label": k, "value": v // 1_000_000} for k, v in sorted(weekly.items())][-8:] or \
        [{"label": "دوره جاری", "value": sum(a.credit_rial for e in sales for a in e.lines if a.account_code == "401") // 1_000_000}]
    # سودآوری کانال: ناخالص، کارمزد، خالص
    ch_rows = []
    for code, name, pct in [("shop", "فروشگاه اختصاصی", 0), ("market", "بازار خرد", 8)]:
        gross = sum(sum(l.debit_rial for l in e.lines if l.account_code == "111" and l.channel == code)
                    for e in db.query(JournalEntry).filter(JournalEntry.event_type == "sale").all())
        comm = sum(sum(l.debit_rial for l in e.lines if l.account_code == "513" and l.channel == code)
                   for e in db.query(JournalEntry).filter(JournalEntry.event_type == "payout").all())
        ch_rows.append({"channel": name, "gross": gross, "commission": comm, "net": gross - comm,
                        "margin_pct": round((gross - comm) / gross * 100) if gross else 0})
    # محصولات برتر بر اساس اقلام سفارش
    top = {}
    for it in db.query(OrderItem).all():
        p = it.product
        top[p.name] = top.get(p.name, 0) + it.price_rial * it.qty
    top_products = [{"label": k.split(" — ")[0], "value": v // 1000} for k, v in sorted(top.items(), key=lambda x: -x[1])][:5]
    # هزینه نیرو به تفکیک قطعه
    labor = {}
    for l in db.query(WorkLog).filter(WorkLog.status == "approved").all():
        plot = next((pc for pc in ["A3", "B1", "C2", "D1"] if pc in l.activity), "سایر")
        labor[plot] = labor.get(plot, 0) + l.total_rial
    inv = db.query(InventoryState).all()
    orders = db.query(Order).all()
    delivered = sum(1 for o in orders if o.status == "delivered")
    return {
        "weekly_revenue": weekly_data,
        "channels": ch_rows,
        "top_products": top_products,
        "labor_by_plot": [{"label": k, "value": v // 1_000_000} for k, v in sorted(labor.items())],
        "inventory_split": [{"label": "آزاد", "value": round(sum(s.free_kg for s in inv))},
                            {"label": "رزرو", "value": round(sum(s.reserved_kg for s in inv))},
                            {"label": "قرنطینه", "value": round(sum(s.quarantine_kg for s in inv))}],
        "kpis": [
            {"label": "درآمد فروش قطعی", "value": f"{sum(sum(a.credit_rial for a in e.lines if a.account_code == '401') for e in sales):,} ریال".replace(",", "٬"), "tone": "grn"},
            {"label": "نرخ تحویل سفارش‌ها", "value": f"{delivered} از {len(orders)} ({(delivered * 100 // len(orders)) if orders else 0}٪)", "tone": "sky"},
            {"label": "مطالبات باز", "value": f"{sum(oi.open_rial for oi in db.query(OpenItem).filter(OpenItem.kind == 'receivable').all()):,} ریال".replace(",", "٬"), "tone": "amb"},
            {"label": "مانده بانک (قطعی)", "value": f"{account_balance(db, '101'):,} ریال".replace(",", "٬"), "tone": "grad"},
        ],
        "freshness": fresh_now(), "source": "دفتر کل، سفارش‌ها، کارکرد و انبار",
    }


@router.get("/cost-structure")
def cost_structure(db: Session = Depends(get_db)):
    """ساختار هزینه به تفکیک قطعه — نهاده، نیرو، ماشین، اجاره (FIN-05)."""
    plots = ["A3", "B1", "C2", "D1"]
    rows = []
    for pc in plots:
        inputs = sum(l.debit_rial for l in db.query(JournalLine).filter(
            JournalLine.plot_code == pc, JournalLine.account_code == "531").all())
        rent = sum(l.debit_rial for l in db.query(JournalLine).filter(
            JournalLine.plot_code == pc, JournalLine.account_code == "521").all())
        labor = sum(l.total_rial for l in db.query(WorkLog).filter(
            WorkLog.status == "approved", WorkLog.activity.contains(pc)).all())
        from ..models_v3 import MachineService
        machine = sum(m.total_rial for m in db.query(MachineService).all())
        rows.append({"plot": pc, "نهاده": inputs // 1_000_000, "نیرو": labor // 1_000_000,
                     "ماشین": machine // 1_000_000, "اجاره": rent // 1_000_000,
                     "total": (inputs + labor + machine + rent) // 1_000_000})
    total_all = sum(r["total"] for r in rows)
    return {"rows": rows, "total_million": total_all,
            "note": "مبنای تخصیص: ابعاد تحلیلی سند + کارکرد ثبت‌شده — نسخه قاعده ۱",
            "freshness": fresh_now(), "source": "دفتر کل + کارکرد + پیمان"}


@router.get("/smart-brief")
def smart_brief(db: Session = Depends(get_db)):
    """بصیرت‌های قاعده‌محور — از وضعیت واقعی سامانه، با اقدام پیشنهادی (AI-02/07 + فصل ۶)."""
    insights = []
    def add(icon, title, detail, action, tone="vio"):
        insights.append({"icon": icon, "title": title, "detail": detail, "action": action, "tone": tone})
    # کانال بهینه
    listings = db.query(ChannelListing).all()
    if listings:
        best = max(listings, key=lambda l: l.price_rial * (100 - l.channel.commission_pct))
        add("💡", f"کانال «{best.channel.name}» بالاترین خالص را دارد",
            f"«{best.product.name}» با قیمت {best.price_rial:,} ریال پس از کارمزد {best.channel.commission_pct:g}٪".replace(",", "٬"),
            "بازبینی سهمیه کانال و انتشار سایر درجات در همان کانال", "vio")
    # بچ قرنطینه/پایان مهلت
    quar = db.query(InventoryState).filter(InventoryState.quarantine_kg > 0).all()
    if quar:
        add("⚠️", f"{len(quar)} بچ قرنطینه — ریسک ضایعات",
            "؛ ".join(f"{s.batch.code} ({s.quarantine_kg:g} کیلو)" for s in quar),
            "تعیین تکلیف کیفیت یا انتقال به درجه صناعتی", "amb")
    # نقدینگی و مطالبات
    bank = account_balance(db, "101")
    ar = sum(oi.open_rial for oi in db.query(OpenItem).filter(OpenItem.kind == "receivable").all())
    if ar > bank:
        add("💧", "مطالبات باز از مانده بانک بیشتر است",
            f"بانک {bank:,} ↔ مطالبات {ar:,} ریال".replace(",", "٬"),
            "پیگیری تسویه سفارش‌های تحویل‌شده با مرجع استعلام", "amb")
    # سفارش‌های متوقف
    stuck = db.query(Order).filter(Order.status.in_(["processing", "pending_payment"])).count()
    if stuck:
        add("🚚", f"{stuck} سفارش در آماده‌سازی/انتظار پرداخت",
            "برخی بدون محموله ثبت‌شده مانده‌اند",
            "برنامه‌ریزی محموله و اطلاع‌رسانی به خریدار", "sky")
    # تیم‌ها
    gap = sum(max(0, t.needed - t.members) for t in db.query(Team).all())
    if gap:
        add("🧑‍🌾", f"کسری {gap} نفر نیرو در تیم‌ها", "هدف برداشت هفته در خطر است",
            "استفاده از نیروی روزمزد فصلی یا جابه‌جایی بین قطعه‌ها", "amb")
    # مغایرت‌های قاعده‌محور
    for a in anomaly_scan(db)[:2]:
        add("🔍", f"نیازمند بررسی: {a['kind']}", a["detail"], "رسیدگی واحد مالی/تأمین", "pink")
    if not insights:
        add("✅", "هیچ ریسک فعالی یافت نشد", "همه شاخص‌ها در محدوده طبیعی", "—", "grn")
    return {"rows": insights, "freshness": fresh_now(),
            "source": "موتور قواعد روی وضعیت سامانه — هر مورد با اقدام پیشنهادی",
            "note": "خروجی فقط پیشنهاد است؛ اقدام از مسیرهای مجاز سامانه انجام می‌شود"}
