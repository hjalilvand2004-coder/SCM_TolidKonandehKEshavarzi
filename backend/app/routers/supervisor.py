"""سرپرست برداشت — برنامه، تیم‌ها، تأیید کارکرد، کیفیت و سورت."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import (Batch, HarvestPlan, Plot, SortRecord, SystemLog, Team,
                      User, WorkLog)

router = APIRouter(prefix="/api/supervisor", tags=["supervisor"], dependencies=[Depends(require_role("supervisor", "producer", "admin"))])


class TeamIn(BaseModel):
    name: str
    plot_code: str
    members: int = 4
    shift: str = "صبح (۰۶–۱۴)"


class SortIn(BaseModel):
    batch_code: str
    grade: str = "درجه یک"
    weight_kg: float = 0
    packaging: str = "PK-036"


@router.get("/plan")
def plan(db: Session = Depends(get_db)):
    rows = db.query(HarvestPlan).order_by(HarvestPlan.id).all()
    status_fa = {"running": "در اجرا", "pending": "در انتظار تأیید", "done": "انجام شد"}
    return {
        "kpis": [
            {"label": "هدف برداشت هفته", "value": "۴۶ تن", "hint": "تاکنون: ۲۸ تن (۶۱٪)", "tone": "grad"},
            {"label": "نیروی فعال", "value": sum(t.members for t in db.query(Team).all()), "hint": "در ۴ قطعه", "tone": "grad"},
            {"label": "دستور کار در اجرا", "value": db.query(HarvestPlan).filter(HarvestPlan.status == "running").count(), "hint": "WO-038 در حال اجرا", "tone": "sky"},
            {"label": "ریسک کمبود نیرو", "value": 1, "hint": "C2 — پیشنهاد دستیار فعال است", "tone": "amb"},
        ],
        "plan": [
            {"day": h.day_jalali, "plot_code": h.plot.code, "plot_title": h.plot.title, "target_ton": h.target_ton,
             "crew_count": h.crew_count, "hours": h.hours, "status": h.status, "status_fa": status_fa[h.status]}
            for h in rows
        ],
    }


@router.get("/teams")
def teams(db: Session = Depends(get_db)):
    rows = db.query(Team).all()
    return {"teams": [
        {"id": t.id, "name": t.name, "plot_code": t.plot.code, "plot_title": t.plot.title,
         "members": t.members, "needed": t.needed, "shift": t.shift}
        for t in rows
    ]}


@router.post("/teams", status_code=201)
def create_team(body: TeamIn, db: Session = Depends(get_db), user: User = Depends(require_role("supervisor", "admin"))):
    plot = db.query(Plot).filter(Plot.code == body.plot_code).first()
    if not plot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "قطعه یافت نشد")
    t = Team(name=body.name.strip() or "تیم جدید", plot_id=plot.id, members=min(12, max(1, body.members)), needed=8, shift=body.shift, created_by_id=user.id)
    db.add(t)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت تیم برداشت", ref=f"{t.name} → {plot.code}"))
    db.commit()
    return {"message": f"تیم «{t.name}» با {t.members} نیرو برای {plot.code} ثبت شد"}


@router.get("/approvals")
def approvals(db: Session = Depends(get_db)):
    rows = db.query(WorkLog).filter(WorkLog.status == "pending").order_by(WorkLog.id).all()
    approved_today = db.query(WorkLog).filter(WorkLog.status == "approved").count()
    return {
        "sums": {"pending": len(rows), "approved": approved_today, "rejected": 0, "day_person": 218},
        "rows": [
            {"id": l.id, "worker": l.worker.name if l.worker else (l.worker_name or "—"), "kind": l.kind,
             "activity": l.activity, "amount": l.amount}
            for l in rows
        ],
    }


@router.post("/worklogs/{log_id}/approve")
def approve_one(log_id: int, db: Session = Depends(get_db), user: User = Depends(require_role("supervisor", "producer", "admin"))):
    l = db.get(WorkLog, log_id)
    if not l:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "کارکرد یافت نشد")
    if l.status == "approved":
        raise HTTPException(status.HTTP_409_CONFLICT, "قبلاً تأیید شده است")
    l.status = "approved"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تأیید کارکرد", ref=f"WL-{log_id}"))
    db.commit()
    return {"message": f"کارکرد {(l.worker.name if l.worker else l.worker_name)} تأیید شد"}


@router.post("/worklogs/approve-all")
def approve_all(db: Session = Depends(get_db), user: User = Depends(require_role("supervisor", "admin"))):
    rows = db.query(WorkLog).filter(WorkLog.status == "pending").all()
    for l in rows:
        l.status = "approved"
    db.add(SystemLog(ts="همین حالا", username=user.name, event=f"تأیید گروهی {len(rows)} کارکرد", ref="bulk"))
    db.commit()
    return {"count": len(rows), "message": f"{len(rows)} کارکرد انتخاب‌شده تأیید شد"}


@router.get("/sorts")
def sorts(db: Session = Depends(get_db)):
    rows = db.query(SortRecord).order_by(SortRecord.id.desc()).limit(20).all()
    return {"sorts": [
        {"id": s.id, "batch_code": s.batch.code, "grade": s.grade, "weight_kg": s.weight_kg, "packaging": s.packaging,
         "status_fa": "تأییدشده" if s.id <= 2 else "تازه ثبت‌شده"}
        for s in rows
    ], "batches": [{"code": b.code, "label": f"{b.code} — {b.product}"} for b in db.query(Batch).all()]}


@router.post("/sorts", status_code=201)
def create_sort(body: SortIn, db: Session = Depends(get_db), user: User = Depends(require_role("supervisor", "admin"))):
    b = db.query(Batch).filter(Batch.code == body.batch_code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    s = SortRecord(batch_id=b.id, grade=body.grade, weight_kg=body.weight_kg or 300, packaging=body.packaging)
    db.add(s)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت سورت بچ", ref=body.batch_code))
    db.commit()
    return {"message": f"سورت {body.batch_code} ثبت شد — موجودی قابل فروش به‌روزرسانی شد"}
