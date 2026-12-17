"""تولیدکننده / مدیر مزرعه — داشبورد، زمین، کارکرد، برداشت، فروشگاه، گزارش."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import (Batch, Order, Period, Plot, Product, SystemLog, User,
                      WorkLog, WorkOrder)

router = APIRouter(prefix="/api/producer", tags=["producer"], dependencies=[Depends(require_role("producer", "admin"))])


class WorkOrderIn(BaseModel):
    op_type: str
    plot_code: str
    date_jalali: str = ""
    crew: str = ""


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    harvest_season = 860
    pending_logs = db.query(WorkLog).filter(WorkLog.status == "pending").count()
    open_orders = db.query(Order).filter(Order.status.in_(["pending_payment", "processing", "shipping"])).count()
    stock = round(sum(p.stock_kg for p in db.query(Product).all()), 1)
    return {
        "kpis": [
            {"label": "برداشت فصل", "value": f"{harvest_season:,}".replace(",", "٬"), "hint": "تن — در برابر ۷۶۸ تن فصل قبل", "tone": "grad", "spark": [19, 31, 23, 42, 33, 46, 27], "chip": "▲ ۱۲٪"},
            {"label": "سفارش باز", "value": open_orders, "hint": "فروشگاه • بازار خرد", "tone": "grad"},
            {"label": "کارکرد تأییدنشده", "value": pending_logs, "hint": "نیازمند تأیید سرپرست", "tone": "amb"},
            {"label": "موجودی قابل فروش", "value": stock, "hint": "تن — پس از رزروها", "tone": "grn"},
        ],
        "weekly": [{"label": f"هفته {i + 1}", "value": v, "tooltip": f"{v} تن"} for i, v in enumerate([19, 31, 23, 42, 33, 46, 27])],
        "donut": [{"label": "فروشگاه", "pct": 62}, {"label": "بازار خرد", "pct": 31}, {"label": "فروش مستقیم", "pct": 7}],
        "projects": [{"code": p.code, "title": p.title, "farm": p.farm, "status": p.status, "progress": p.progress} for p in db.query(Plot).all()],
        "assistant": {
            "question": "کدام قطعه برای برداشت هفته آینده نیروی کافی ندارد؟",
            "answer": "بر اساس برنامه برداشت هفته آینده (۴۶ تن) و کارکرد تأییدشده، قطعه C2 زعفران با ظرفیت ۸ نیرو در روز، فقط ۳ نیروی تأییدشده دارد. پیشنهاد: انتقال ۲ نیرو از قطعه B1 که در مرحله گلدهی است، یا ثبت پیمان برداشت موقت تا ۲۹ آذر.",
            "refs": ["منبع: برنامه برداشت PC-1405-۱۱", "فقط پیشنهاد — بدون اجرا", "داده در محدوده دسترسی شما"],
        },
    }


@router.get("/plots")
def plots(db: Session = Depends(get_db)):
    return {"plots": [{"code": p.code, "title": p.title, "farm": p.farm, "area_ha": p.area_ha, "status": p.status, "progress": p.progress} for p in db.query(Plot).all()]}


@router.get("/workorders")
def workorders(db: Session = Depends(get_db)):
    rows = db.query(WorkOrder).order_by(WorkOrder.id.desc()).all()
    status_fa = {"pending": "در انتظار تأیید", "running": "در اجرا", "done": "انجام شد"}
    return {"workorders": [
        {"code": w.code, "op_type": w.op_type, "plot_code": w.plot.code, "plot_title": w.plot.title,
         "date_jalali": w.date_jalali, "crew": w.crew, "status": w.status, "status_fa": status_fa[w.status]}
        for w in rows
    ]}


@router.post("/workorders", status_code=201)
def create_workorder(body: WorkOrderIn, db: Session = Depends(get_db), user: User = Depends(require_role("producer", "admin"))):
    plot = db.query(Plot).filter(Plot.code == body.plot_code).first()
    if not plot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "قطعه یافت نشد")
    seq = 100 + db.query(WorkOrder).count() + 1
    wo = WorkOrder(code=f"WO-{seq}", op_type=body.op_type, plot_id=plot.id, date_jalali=body.date_jalali or "۲۹ آذر", crew=body.crew or "۴ نفر", status="pending", created_by_id=user.id)
    db.add(wo)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت دستور کار", ref=wo.code, status="در انتظار تأیید"))
    db.commit()
    return {"code": wo.code, "message": f"دستور کار «{body.op_type} — {plot.code}» ثبت شد و برای تأیید ارسال گردید"}


@router.get("/labor")
def labor(db: Session = Depends(get_db)):
    rows = db.query(WorkLog).order_by(WorkLog.id.desc()).all()
    kind_fa = {"daily": "روزمزد", "piece": "مقداری", "machine": "ماشین‌آلات"}
    total = sum(l.total_rial for l in rows if l.status == "approved")
    return {
        "sums": {"hours": 1284, "approved_days": 218, "machine_hours": 412, "pending": sum(1 for l in rows if l.status == "pending"), "total_rial": total},
        "rows": [
            {"id": l.id, "worker": l.worker.name if l.worker else (l.worker_name or "—"), "kind": l.kind, "kind_fa": kind_fa[l.kind],
             "activity": l.activity, "amount": l.amount, "rate_rial": l.rate_rial, "total_rial": l.total_rial,
             "status": l.status, "status_fa": "تأییدشده" if l.status == "approved" else "در انتظار"}
            for l in rows
        ],
    }


@router.post("/worklogs/{log_id}/approve")
def approve_log(log_id: int, db: Session = Depends(get_db), user: User = Depends(require_role("producer", "supervisor", "admin"))):
    l = db.get(WorkLog, log_id)
    if not l:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "کارکرد یافت نشد")
    if l.status == "approved":
        raise HTTPException(status.HTTP_409_CONFLICT, "این کارکرد قبلاً تأیید شده است")
    l.status = "approved"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تأیید کارکرد", ref=f"WL-{log_id}"))
    db.commit()
    return {"message": f"کارکرد {(l.worker.name if l.worker else l.worker_name)} تأیید شد"}


@router.get("/batches")
def batches(db: Session = Depends(get_db)):
    rows = db.query(Batch).all()
    return {"batches": [
        {"code": b.code, "product": b.product, "grade": b.grade, "weight_kg": b.weight_kg,
         "status": b.status, "harvest_date": b.harvest_date, "plot_code": b.plot.code, "plot_title": b.plot.title}
        for b in rows
    ], "lineage": {
        "order": "SO-219", "nodes": ["A3 — زرین‌دشت", "B-1405-017", "سورت درجه یک — ۲٬۴۰۰ کیلو", "PK-033", "SO-219"]
    }, "grades": [{"label": "درجه یک", "value": 550}, {"label": "درجه دو", "value": 220}, {"label": "صناعتی", "value": 90}]}


@router.get("/orders")
def orders(db: Session = Depends(get_db)):
    rows = db.query(Order).order_by(Order.id.desc()).all()
    status_fa = {"pending_payment": "در انتظار پرداخت", "processing": "آماده‌سازی", "shipping": "در حمل", "delivered": "تحویل‌شده", "return_requested": "درخواست مرجوعی"}
    return {"orders": [
        {"code": o.code, "channel": o.channel, "buyer": o.buyer.name, "total_rial": o.total_rial,
         "items": ", ".join(i.product.name for i in o.items), "status": o.status, "status_fa": status_fa[o.status]}
        for o in rows
    ]}


@router.get("/reports")
def reports(db: Session = Depends(get_db)):
    return {
        "kpis": [{"label": "تحویل به‌موقع", "value": "۹۴٪", "hint": "هدف پایلوت: ۹۰٪", "tone": "grad"},
                 {"label": "حاشیه سود میانگین", "value": "۳۱٪", "hint": "بازه فصل: ۲۸–۳۴٪", "tone": "grad"},
                 {"label": "ضایعات", "value": "۳٫۸٪", "hint": "▼ از ۴٫۴٪ فصل قبل", "tone": "amb"},
                 {"label": "بهای تمام‌شده انار", "value": "۳۱۲ م", "hint": "میلیون ریال / قطعه A3", "tone": "sky"}],
        "costs_a3": [{"label": "نهاده", "value": 118, "color": "sky"}, {"label": "کارکرد", "value": 92, "color": "grad"},
                     {"label": "ماشین‌آلات", "value": 61, "color": "amb"}, {"label": "خدمات", "value": 41, "color": "grn"}],
        "risks": [
            {"title": "انار درجه دو — فروش مستقیم", "chip": "حاشیه ۱۹٪", "meta": "علت مستند: هزینه بسته‌بندی ۱۰ کیلویی بالاتر از نرخ مصوب"},
            {"title": "سفارش MK-941", "chip": "ریسک تأخیر", "meta": "علت مستند: ظرفیت سردخانه در روز تحویل ۹۲٪ است"},
        ],
        "sales_trend": [142, 158, 150, 183, 172, 210, 198, 235, 258],
    }
