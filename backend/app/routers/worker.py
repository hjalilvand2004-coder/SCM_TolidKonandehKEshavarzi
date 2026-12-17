"""کارگر — دستور کار امروز، ثبت کارکرد، دستمزد من."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import HarvestPlan, SystemLog, User, WorkLog, WorkOrder

router = APIRouter(prefix="/api/worker", tags=["worker"], dependencies=[Depends(require_role("worker", "admin"))])


class WorkLogIn(BaseModel):
    kind: str = "daily"          # daily|piece|machine
    amount: str = "۱ روز"
    note: str = ""


RATE = {"daily": 950_000, "piece": 9_000, "machine": 1_450_000}


@router.get("/today")
def today(db: Session = Depends(get_db), user: User = Depends(require_role("worker", "admin"))):
    running = db.query(WorkOrder).filter(WorkOrder.status.in_(["running", "pending"])).all()
    plan_rows = db.query(HarvestPlan).filter(HarvestPlan.status == "running").all()
    month_approved = db.query(WorkLog).filter(WorkLog.worker_id == user.id, WorkLog.status == "approved").count()
    approved_sum = sum(l.total_rial for l in db.query(WorkLog).filter(WorkLog.worker_id == user.id, WorkLog.status == "approved").all())
    return {
        "kpis": [
            {"label": "دستور کار امروز", "value": len(running), "hint": "برداشت صبح • بسته‌بندی عصر", "tone": "grad"},
            {"label": "ساعت کاری امروز", "value": "۰۶–۱۴", "hint": "شیفت صبح — سرپرست: سارا محمدی", "tone": "grad"},
            {"label": "کارکرد ثبت‌شده این ماه", "value": month_approved, "hint": "روزهای تأییدشده", "tone": "grad"},
            {"label": "دستمزد تأییدشده", "value": f"{approved_sum:,}".replace(",", "٬"), "hint": "ریال — دوره آذر تا امروز", "tone": "grn"},
        ],
        "tasks": [
            {"title": "برداشت انار — مرحله ۳", "chip": "در جریان", "chip_tone": "grn", "meta": "۰۶:۰۰ تا ۱۴:۰۰ • ابزار: قیچی برداشت و جعبه • ۶ نفر", "progress": 55},
            {"title": "بسته‌بندی اولیه در محل", "chip": "بعد از ظهر", "chip_tone": "sky", "meta": "۱۵:۰۰ تا ۱۹:۰۰ • انتقال به سردخانه ۲", "progress": 0},
        ],
        "teammates": [
            {"name": user.name + " (شما)", "task": "برداشت ردیف ۴", "status_fa": "در جریان"},
            {"name": "حسن قاسمی", "task": "برداشت ردیف ۳", "status_fa": "در جریان"},
            {"name": "مریم عزیزی", "task": "جعبه‌گذاری", "status_fa": "شروع کرد"},
            {"name": "مجید صابری", "task": "انتقال به سردخانه", "status_fa": "در انتظار محموله"},
        ],
    }


@router.get("/worklogs")
def my_logs(db: Session = Depends(get_db), user: User = Depends(require_role("worker", "admin"))):
    rows = db.query(WorkLog).filter(WorkLog.worker_id == user.id).order_by(WorkLog.id.desc()).all()
    kind_fa = {"daily": "روزمزد", "piece": "مقداری", "machine": "ماشین‌آلات"}
    return {"rows": [
        {"id": l.id, "date_jalali": l.date_jalali, "kind_fa": kind_fa[l.kind], "activity": l.activity, "amount": l.amount,
         "total_rial": l.total_rial, "status": l.status, "status_fa": "تأییدشده" if l.status == "approved" else "در انتظار تأیید سرپرست"}
        for l in rows
    ]}


@router.post("/worklogs", status_code=201)
def add_log(body: WorkLogIn, db: Session = Depends(get_db), user: User = Depends(require_role("worker", "admin"))):
    if body.kind not in RATE:
        return_error = None
    rate = RATE.get(body.kind, RATE["daily"])
    l = WorkLog(worker_id=user.id, kind=body.kind, activity="برداشت A3" if body.kind == "daily" else ("بسته‌بندی (مقداری)" if body.kind == "piece" else "ماشین‌آلات"),
                amount=body.amount, rate_rial=rate, total_rial=rate, status="pending", date_jalali="۲۵ آذر", note=body.note)
    db.add(l)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت کارکرد روزانه", ref=f"WL-{l.id}", status="در انتظار تأیید"))
    db.commit()
    return {"id": l.id, "message": "کارکرد شما ثبت شد و برای تأیید به سرپرست ارسال گردید"}


@router.get("/pay")
def my_pay(db: Session = Depends(get_db), user: User = Depends(require_role("worker", "admin"))):
    approved = sum(l.total_rial for l in db.query(WorkLog).filter(WorkLog.worker_id == user.id, WorkLog.status == "approved").all())
    pending = sum(l.total_rial for l in db.query(WorkLog).filter(WorkLog.worker_id == user.id, WorkLog.status == "pending").all())
    approved_days = db.query(WorkLog).filter(WorkLog.worker_id == user.id, WorkLog.status == "approved", WorkLog.kind == "daily").count()
    return {
        "sums": [
            {"label": "روز تأییدشده", "value": approved_days},
            {"label": "دستمزد تأییدشده (ریال)", "value": f"{approved:,}".replace(",", "٬"), "tone": "grn"},
            {"label": "در انتظار تأیید (ریال)", "value": f"{pending:,}".replace(",", "٬"), "tone": "amb"},
            {"label": "تاریخ پرداخت دوره", "value": "۲۸ آذر"},
        ],
        "split": [{"label": "روزمزد", "value": 11}, {"label": "مقداری", "value": 5.1}],
        "history": [
            {"period": "آبان", "amount": "۱۷٬۴۰۰٬۰۰۰", "date": "۳۰ آبان", "status_fa": "پرداخت‌شده"},
            {"period": "مهر", "amount": "۱۵٬۸۰۰٬۰۰۰", "date": "۳۰ مهر", "status_fa": "پرداخت‌شده"},
        ],
    }
