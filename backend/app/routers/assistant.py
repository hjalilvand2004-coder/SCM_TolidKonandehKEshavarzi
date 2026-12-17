"""دستیار مبتنی بر پرونده — پاسخ مستند با استناد، خلاصه صبحگاهی و کشف قاعده‌محور مغایرت (AI-01/02/07).
مرز طراحی: پاسخ عددی از گزارش می‌آید نه مدل؛ خروجی «فقط پیشنهاد» است و اقدام از API عادی می‌گذرد."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..models_v3 import AssistantLog
from ..services_v3 import anomaly_scan, assistant_answer, dumps, morning_brief

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class AskIn(BaseModel):
    question: str


@router.post("/ask")
def ask(body: AskIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not body.question.strip():
        return {"answer": "پرسش خالی است", "citations": [], "intent": "empty"}
    res = assistant_answer(db, body.question, role=user.role)
    log = AssistantLog(user_id=user.id, question=body.question[:300],
                       answer=res["answer"], citations=dumps(res.get("citations", [])),
                       intent=res.get("intent", ""))
    db.add(log)
    db.commit()
    return {**res, "scope": "دسترسی داده پیش از بازیابی کنترل شد — پاسخ فقط از رکوردهای مجاز"}


@router.get("/brief")
def brief(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"role": user.role, "items": morning_brief(db, user.role),
            "note": "خلاصه نقش‌محور با جلوگیری از تکرار — هشدار مفید ملاک است نه تعداد اعلان"}


@router.get("/anomalies")
def anomalies(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in ("admin", "accountant", "producer"):
        return {"rows": [], "note": "دسترسی به کشف مغایرت مالی با نقش شما مجاز نیست"}
    rows = anomaly_scan(db)
    return {"rows": rows,
            "note": "خروجی «نیازمند بررسی» است — نه اتهام و نه رد خودکار پرداخت (AI-07)",
            "count": len(rows)}
