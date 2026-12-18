"""ویجت فرمان هوشمند — پارس فرمان فارسی، پیشنهاد اقدام با تأیید، اجرای مجوزدار (فصل ۶/۷ SRS)."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..services_commands import execute_action, parse_command

router = APIRouter(prefix="/api/commands", tags=["commands"])


class ParseIn(BaseModel):
    text: str


class ExecIn(BaseModel):
    action: dict   # {id, type, params} — پلان امضاشده از پاسخ parse


@router.get("/chips")
def chips(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """پیشنهادهای سریع متناسب با نقش و مجوز کاربر."""
    base = ["خلاصه امروز", "موجودی آزاد چیست؟", "وضعیت قرارداد از CLM"]
    role_extra = {
        "producer": ["دستور کار برداشت برای قطعه A3 با ۶ نفر", "۵ کیلو از بچ B-1405-021 رزرو کن",
                     "بچ B-1405-018 را به دلیل بازبینی کیفیت قرنطینه کن", "قیمت انار را ۱۵۰۰۰۰۰ کن",
                     "برای کود نیتروژنه ۳۰۰ کیلو به قیمت ۸۵۰۰ خرید ثبت کن", "نقدینگی چقدر است؟"],
        "supervisor": ["موجودی آزاد چیست؟", "خلاصه امروز"],
        "accountant": ["دوره را قفل کن", "نقدینگی چقدر است؟", "تراز آزمایشی برقرار است؟"],
        "buyer": ["وضعیت سفارش‌های من", "موجودی فروشگاه"],
        "worker": ["خلاصه امروز"],
        "admin": base + ["دوره را قفل کن", "وضعیت قرارداد از CLM"],
    }
    return {"chips": role_extra.get(user.role, base)[:7],
            "hint": "فرمان را بنویسید؛ پیشنهاد اجرا با تأیید شما اعمال می‌شود — هر اجرا ممیزی دارد."}


@router.post("/parse")
def parse(body: ParseIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """پارس فرمان فارسی → پاسخ مستند + (در صورت اقدام) پلان امضاشده برای تأیید."""
    return parse_command(db, user, body.text)


@router.post("/execute")
def execute(body: ExecIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """اجرا فقط پس از تأیید کاربر و با کنترل مجوز سمت سرور + ممیزی کامل."""
    a = body.action or {}
    params = dict(a.get("params") or {})
    params["type"] = a.get("type", "")
    return execute_action(db, user, str(a.get("id", "")), params)
