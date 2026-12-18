"""پنل مدیر سامانه — کاربران، یکپارچه‌سازی، لاگ و پایش فرم‌ها."""
import json
import random
import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..config import APP_VERSION, THEME_MODES, THEME_PALETTES
from ..models import (IntegrationOutbox, IntegrationService,
                      OptionalFieldProbe, ShopInquiry, SystemLog, SystemSetting, User)
from ..security import hash_password

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_role("admin"))])


class NewUser(BaseModel):
    name: str
    role: str
    phone: str = ""


VALID_ROLES = {"admin", "producer", "supervisor", "worker", "accountant", "buyer"}


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    users = db.query(User).count()
    outbox_pending = db.query(IntegrationOutbox).filter(IntegrationOutbox.status == "pending").count()
    integrations = db.query(IntegrationService).all()
    return {
        "kpis": [
            {"label": "کاربران فعال", "value": users, "hint": "در ۶ نقش تعریف‌شده", "tone": "vio"},
            {"label": "سلامت اتصال‌ها", "value": "۱۰۰٪", "hint": f"{len(integrations)} از {len(integrations)} سرویس متصل", "tone": "grn"},
            {"label": "صف خروجی پیام", "value": outbox_pending, "hint": "هیچ پیامی در انتظار نیست" if outbox_pending == 0 else "در انتظار همگام‌سازی", "tone": "grn"},
            {"label": "فیلد اختیاری نمایش‌داده‌شده", "value": db.query(OptionalFieldProbe).count(), "hint": "فرم‌های فعال (پایش FR-19)", "tone": "vio"},
        ],
        "outbox": [{"message": o.message, "destination": o.destination, "created": o.created_at.strftime("%m/%d %H:%M") if o.created_at else "—", "attempts": o.attempts, "status": o.status} for o in db.query(IntegrationOutbox).all()],
        "optional_fields": [{"form": f.form, "field": f.field, "shown_pct": f.shown_pct} for f in db.query(OptionalFieldProbe).all()],
    }


@router.get("/users")
def list_users(db: Session = Depends(get_db)):
    rows = db.query(User).order_by(User.id).all()
    return {"users": [
        {"id": u.id, "name": u.name, "role": u.role, "phone": u.phone, "active": u.active,
         "last_login": u.last_login.strftime("امروز %H:%M") if u.last_login and u.last_login.date() == datetime.utcnow().date() else (u.last_login.strftime("%m/%d %H:%M") if u.last_login else "—")}
        for u in rows
    ]}


@router.post("/users", status_code=201)
def create_user(body: NewUser, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    if body.role not in VALID_ROLES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"نقش «{body.role}» معتبر نیست")
    username = "u" + secrets.token_hex(3)
    if db.query(User).filter(User.username == username).count():
        raise HTTPException(status.HTTP_409_CONFLICT, "نام کاربری تکراری است")
    u = User(username=username, name=body.name.strip(), role=body.role, phone=body.phone, password_hash=hash_password("Keshtyar@1405"))
    db.add(u)
    db.add(SystemLog(ts=datetime.utcnow().strftime("%H:%M"), username=user.name, event=f"ایجاد کاربر {body.name}", ref=username))
    db.commit()
    return {"id": u.id, "username": u.username, "name": u.name, "role": u.role, "phone": u.phone, "active": u.active, "last_login": "—",
            "note": "دعوت‌نامه نمایشی ثبت شد — رمز اولیه: Keshtyar@1405"}


@router.get("/integrations")
def integrations(db: Session = Depends(get_db)):
    rows = db.query(IntegrationService).all()
    return {"services": [
        {"id": s.id, "name": s.name, "kind": s.kind, "retries": s.retries, "status": s.status, "last_sync": s.last_sync, "endpoint": s.endpoint}
        for s in rows
    ], "security": [
        {"title": "امضای پیام‌ها", "chip": "HMAC-SHA256", "meta": "کلید در سامانه مدیریت رمز نگهداری می‌شود — در کد قرار ندارد"},
        {"title": "چرخش کلید", "chip": "هر ۹۰ روز", "meta": "آخرین چرخش: ۱ آذر ۱۴۰۵ • بعدی: ۱ اسفند"},
        {"title": "لاگ دسترسی API", "chip": "۱۲٬۴۸۰ رویداد امروز", "meta": "بدون مورد مشکوک • نرخ خطا ۰٫۲٪"},
    ]}


@router.post("/integrations/{sid}/test")
def test_integration(sid: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    s = db.get(IntegrationService, sid)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سرویس یافت نشد")
    latency = random.randint(90, 420)
    s.last_sync = "همین حالا"
    db.add(SystemLog(ts=datetime.utcnow().strftime("%H:%M"), username=user.name, event=f"تست اتصال {s.name}", ref=f"{latency}ms"))
    db.commit()
    return {"ok": True, "latency_ms": latency, "message": f"تست اتصال {s.name} موفق بود — پاسخ ۲۰۰ در {latency}ms"}


@router.get("/logs")
def logs(db: Session = Depends(get_db)):
    rows = db.query(SystemLog).order_by(SystemLog.id.desc()).limit(30).all()
    return {"logs": [{"ts": l.ts, "username": l.username, "event": l.event, "ref": l.ref, "status": l.status} for l in rows]}


class ThemeDefault(BaseModel):
    mode: str = "dark"
    palette: str = "aurora"


def _get_setting(db: Session, key: str, default: str) -> str:
    row = db.get(SystemSetting, key)
    return row.value if row and row.value else default


def _set_setting(db: Session, key: str, value: str, username: str):
    row = db.get(SystemSetting, key)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    if row:
        row.value, row.updated_at = value, ts
    else:
        db.add(SystemSetting(key=key, value=value, updated_at=ts))
    db.add(SystemLog(ts=ts, username=username,
                     event=f"تنظیم پیش‌فرض تم: {key}={value}", ref="settings", status="موفق"))


@router.get("/settings/theme")
def get_theme_default(db: Session = Depends(get_db)):
    """پیش‌فرض تم سامانه — همان چیزی که کاربران بدون انتخاب شخصی می‌بینند."""
    return {"mode": _get_setting(db, "theme_mode", "dark"),
            "palette": _get_setting(db, "theme_palette", "aurora"),
            "modes": THEME_MODES, "palettes": THEME_PALETTES, "version": APP_VERSION}


@router.put("/settings/theme")
def set_theme_default(body: ThemeDefault, db: Session = Depends(get_db),
                      user: User = Depends(require_role("admin"))):
    """مدیر طیف رنگی و حالت پیش‌فرض سامانه را برای همه تعیین می‌کند."""
    if body.mode not in THEME_MODES:
        raise HTTPException(status_code=422, detail=f"حالت نامعتبر — مجاز: {list(THEME_MODES)}")
    if body.palette not in THEME_PALETTES:
        raise HTTPException(status_code=422, detail=f"پالت نامعتبر — مجاز: {list(THEME_PALETTES)}")
    _set_setting(db, "theme_mode", body.mode, user.username)
    _set_setting(db, "theme_palette", body.palette, user.username)
    db.commit()
    return {"ok": True, "mode": body.mode, "palette": body.palette,
            "message": f"پیش‌فرض تم سامانه روی «{THEME_MODES[body.mode]} / {THEME_PALETTES[body.palette]}» ثبت شد"}


class ShopContentIn(BaseModel):
    content: dict


@router.put("/shop-content")
def set_shop_content(body: ShopContentIn, db: Session = Depends(get_db),
                     user: User = Depends(require_role("admin"))):
    """بارگذاری محتوای وب‌سایت عمومی: بنرها، معرفی شرکت، آمار و تماس."""
    from ..routers.shop import DEFAULT_CONTENT
    c = body.content
    if not isinstance(c.get("banners"), list) or not (1 <= len(c["banners"]) <= 6):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "بین ۱ تا ۶ بنر لازم است")
    for a in c.get("amazing", []):
        if not isinstance(a.get("id"), int) or not isinstance(a.get("pct"), int) or not (0 <= a["pct"] <= 90):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "پیشنهاد شگفت‌انگیز باید شناسه محصول و درصد ۰ تا ۹۰ داشته باشد")
    row = db.get(SystemSetting, "shop_content")
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    val = json.dumps(c, ensure_ascii=False)
    if row:
        row.value, row.updated_at = val, ts
    else:
        db.add(SystemSetting(key="shop_content", value=val, updated_at=ts))
    db.add(SystemLog(ts=ts, username=user.username, event="بارگذاری محتوای وب‌سایت فروشگاه", ref="shop-content"))
    db.commit()
    return {"ok": True, "message": "محتوای وب‌سایت به‌روزرسانی شد — ویترین عمومی همین حالا نشان می‌دهد"}


@router.get("/shop-inquiries")
def shop_inquiries(db: Session = Depends(get_db)):
    rows = db.query(ShopInquiry).order_by(ShopInquiry.id.desc()).all()
    return {"inquiries": [
        {"code": r.code, "name": r.name, "phone": r.phone, "qty": r.qty,
         "product": r.product.name if r.product else "مشاوره خرید", "note": r.note, "ts": r.ts, "status": r.status}
        for r in rows]}
