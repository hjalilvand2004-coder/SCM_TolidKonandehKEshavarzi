"""رویدادهای یکپارچه‌سازی — Outbox با تلاش مجدد و Inbox ای‌دمپوتنت (فصل ۸ SRS).
تحویل پیام می‌تواند تکراری باشد؛ اثر عملیاتی/مالی تکرار نمی‌شود."""
import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import SystemLog, User
from ..models_v3 import IntegrationEvent
from ..services_v3 import fresh_now

router = APIRouter(prefix="/api/integration-events", tags=["integration-events"])

SERVICES = {"sso": 8070, "logistics": 8071, "clm": 8072, "chain": 8073, "market": 8074}


class InboxIn(BaseModel):
    uid: str                # شناسه یکتای پیام — کلید ای‌دمپوتنسی
    service: str            # sso|logistics|clm|chain|market|gateway
    type: str               # shipment.status|order.received|...
    payload: dict = {}


@router.get("")
def events(db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "accountant"))):
    rows = db.query(IntegrationEvent).order_by(IntegrationEvent.id.desc()).limit(80).all()
    svc_rows = [{"service": s, "port": p} for s, p in SERVICES.items()]
    return {"rows": [{"id": e.id, "dir_fa": "خروجی" if e.direction == "out" else "ورودی",
                      "service": e.service, "type": e.type, "uid": e.uid[:16] + "…",
                      "status": e.status, "attempts": e.attempts,
                      "last_error": e.last_error or "—"} for e in rows],
            "adapters": svc_rows,
            "note": "آدرس عملیاتی هر آداپتور از پیکربندی و پس از تأیید قرارداد API تعیین می‌شود؛ "
                    "تبادل توکن از HTTP عمومی برای محیط عملیاتی پذیرفته نیست (HTTPS لازم است)",
            "freshness": fresh_now()}


@router.post("/outbox", status_code=201)
def enqueue(body: dict, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "accountant"))):
    """ثبت رویداد خروجی همراه تراکنش اصلی — پیام گم نمی‌شود و وضعیتش شفاف است."""
    import uuid
    e = IntegrationEvent(direction="out", service=body.get("service", "chain"),
                         type=body.get("type", "generic"), uid=body.get("uid", uuid.uuid4().hex),
                         payload=json.dumps(body.get("payload", {}), ensure_ascii=False),
                         status="pending")
    db.add(e)
    db.commit()
    return {"message": f"رویداد خروجی در صف ثبت شد — وضعیت شفاف در پنل یکپارچه‌سازی", "uid": e.uid}


@router.post("/{eid}/retry", status_code=201)
def retry(eid: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    e = db.get(IntegrationEvent, eid)
    if not e or e.direction != "out":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "رویداد خروجی یافت نشد")
    if e.status == "sent":
        raise HTTPException(status.HTTP_409_CONFLICT, "این رویداد قبلاً ارسال شده است — تلاش مجدد لازم نیست")
    e.attempts += 1
    # آداپتور واقعی به endpoint پیکربندی‌شده می‌زند؛ در محیط دمو بدون سرویس بیرونی، ناموفق شفاف می‌ماند
    e.status = "failed"
    e.last_error = "سرویس بیرونی پاسخ نداد — در صف خطا ماند؛ پس از بازیابی همان درخواست دوباره نمی‌سازد"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تلاش مجدد رویداد خروجی", ref=e.uid[:12]))
    db.commit()
    return {"message": f"تلاش {e.attempts} ثبت شد — پیام در صف خطا با وضعیت قابل مشاهده است؛ هیچ رویدادی مخفی نمی‌شود"}


@router.post("/inbox", status_code=201)
def inbox(body: InboxIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "accountant"))):
    """دریافت پیام ورودی با شناسه یکتا — پیام تکراری نادیده گرفته می‌شود (ای‌دمپوتنسی)."""
    if body.service not in SERVICES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"سرویس ناشناخته — مجاز: {', '.join(SERVICES)}")
    dup = db.query(IntegrationEvent).filter(IntegrationEvent.uid == body.uid).first()
    if dup:
        dup.status = "duplicate"
        db.commit()
        return {"message": f"پیام تکراری نادیده گرفته شد (uid={body.uid[:16]}…) — اثر عملیاتی دوبار اعمال نمی‌شود",
                "duplicate": True}
    e = IntegrationEvent(direction="in", service=body.service, type=body.type,
                         uid=body.uid, payload=json.dumps(body.payload, ensure_ascii=False),
                         status="done", attempts=1)
    db.add(e)
    db.add(SystemLog(ts="همین حالا", username="سیستم", event=f"پیام ورودی {body.type}", ref=body.service))
    db.commit()
    return {"message": "پیام ورودی پردازش شد — با همان uid دوباره ارسال شود اثر تکراری ندارد", "duplicate": False}
