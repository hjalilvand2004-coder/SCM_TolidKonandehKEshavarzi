"""حسابدار — دوره‌های مالی، بهای تمام‌شده، سندهای تعدیل، گزارش‌ها."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import Period, SystemLog, User, Voucher, WorkLog

router = APIRouter(prefix="/api/accountant", tags=["accountant"], dependencies=[Depends(require_role("accountant", "admin"))])


class VoucherIn(BaseModel):
    desc: str
    amount_rial: int = 0
    period_code: str = "PER-1405-09"


@router.get("/periods")
def periods(db: Session = Depends(get_db)):
    rows = db.query(Period).order_by(Period.id.desc()).all()
    return {
        "sums": [
            {"label": "دوره باز", "value": sum(1 for p in rows if not p.locked)},
            {"label": "دوره قفل‌شده", "value": sum(1 for p in rows if p.locked)},
            {"label": "جمع دستمزد سال (میلیون ریال)", "value": "۷٬۴۲۰", "tone": "grn"},
            {"label": "سند تعدیل سال", "value": db.query(Voucher).filter(Voucher.kind == "adjust").count()},
        ],
        "rows": [
            {"id": p.id, "code": p.code, "name": p.name, "item_count": p.item_count, "pending_count": p.pending_count,
             "total_wage_rial": f"{p.total_wage_rial:,}".replace(",", "٬"), "locked": p.locked,
             "status_fa": "قفل‌شده" if p.locked else "باز"}
            for p in rows
        ],
    }


@router.post("/periods/{pid}/lock")
def lock_period(pid: int, db: Session = Depends(get_db), user: User = Depends(require_role("accountant", "admin"))):
    p = db.get(Period, pid)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "دوره یافت نشد")
    if p.locked:
        raise HTTPException(status.HTTP_409_CONFLICT, "این دوره قبلاً قفل شده است")
    pending = db.query(WorkLog).filter(WorkLog.period_code == p.code, WorkLog.status == "pending").count()
    if pending > 0:
        raise HTTPException(status.HTTP_409_CONFLICT, f"قفل دوره ممکن نیست — {pending} کارکرد در انتظار تأیید است")
    p.locked = True
    db.add(SystemLog(ts="همین حالا", username=user.name, event="قفل دوره مالی", ref=p.code))
    db.commit()
    return {"message": f"دوره {p.name} قفل شد — اصلاح فقط با سند تعدیل"}


@router.get("/costs")
def costs():
    return {
        "kpis": [
            {"label": "قطعه A3 — انار", "value": "۳۱۲ م", "hint": "میلیون ریال • کامل", "tone": "grad"},
            {"label": "قطعه B1 — سیب", "value": "۱۹۸ م", "hint": "تا مرحله گلدهی", "tone": "grad"},
            {"label": "قطعه C2 — زعفران", "value": "۱۴۱ م", "hint": "کامل", "tone": "grad"},
            {"label": "قطعه D1 — انگور", "value": "۸۷ م", "hint": "در حال جمع‌زدن — هزینه ناقص", "tone": "amb"},
        ],
        "stack": [
            {"label": "نهاده", "value": 118, "color": "sky"},
            {"label": "کارکرد نیرو", "value": 92, "color": "grad"},
            {"label": "ماشین‌آلات", "value": 61, "color": "amb"},
            {"label": "خدمات", "value": 41, "color": "grn"},
        ],
    }


@router.get("/vouchers")
def vouchers(db: Session = Depends(get_db)):
    rows = db.query(Voucher).order_by(Voucher.id.desc()).all()
    kind_fa = {"adjust": "تعدیل", "wage": "دستمزد", "contract": "پیمان"}
    return {"rows": [
        {"id": v.id, "code": v.code, "kind_fa": kind_fa[v.kind], "desc": v.desc,
         "amount_rial": v.amount_rial, "period_code": v.period_code,
         "status_fa": "تأییدشده" if v.kind == "adjust" else "پرداخت‌شده"}
        for v in rows
    ], "periods": [{"code": p.code, "name": p.name, "locked": p.locked} for p in db.query(Period).all()]}


@router.post("/vouchers", status_code=201)
def create_voucher(body: VoucherIn, db: Session = Depends(get_db), user: User = Depends(require_role("accountant", "admin"))):
    if not body.desc.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "شرح سند الزامی است")
    p = db.query(Period).filter(Period.code == body.period_code).first()
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "دوره یافت نشد")
    seq = 100 + db.query(Voucher).count() + 1
    v = Voucher(code=f"VC-{seq}", kind="adjust", desc=body.desc.strip(), amount_rial=body.amount_rial, period_code=p.code, created_by_id=user.id)
    db.add(v)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت سند تعدیل", ref=v.code))
    db.commit()
    return {"code": v.code, "message": f"سند تعدیل «{v.desc}» ثبت شد و در بهای تمام‌شده لحاظ می‌گردد"}


@router.get("/reports")
def reports():
    return {
        "sales_trend": [142, 158, 150, 183, 172, 210, 198, 235, 258],
        "costs": [{"label": "نهاده", "value": 1860, "color": "sky"}, {"label": "کارکرد", "value": 1470, "color": "grad"},
                  {"label": "ماشین‌آلات", "value": 660, "color": "amb"}, {"label": "خدمات", "value": 440, "color": "grn"}],
    }
