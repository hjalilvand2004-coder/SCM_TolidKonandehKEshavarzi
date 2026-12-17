"""احراز هویت — لاگین نقش‌محور و پروفایل کاربر."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..security import create_access_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

ROLE_META = {
    "admin":      {"name": "مدیر سامانه", "icon": "🛡️", "c1": "#a78bfa", "c2": "#7c3aed", "username": "admin"},
    "producer":   {"name": "تولیدکننده / مدیر مزرعه", "icon": "🌾", "c1": "#34d399", "c2": "#059669", "username": "producer"},
    "supervisor": {"name": "سرپرست برداشت", "icon": "🧺", "c1": "#38bdf8", "c2": "#0284c7", "username": "supervisor"},
    "worker":     {"name": "کارگر", "icon": "👷", "c1": "#2dd4bf", "c2": "#0d9488", "username": "worker"},
    "accountant": {"name": "حسابدار", "icon": "🧾", "c1": "#fbbf24", "c2": "#d97706", "username": "accountant"},
    "buyer":      {"name": "خریدار", "icon": "🛍️", "c1": "#f472b6", "c2": "#db2777", "username": "buyer"},
}


class LoginIn(BaseModel):
    username: str
    password: str


def _user_out(u: User) -> dict:
    return {"id": u.id, "username": u.username, "name": u.name, "role": u.role, "phone": u.phone}


@router.get("/roles")
def roles():
    """فهرست نقش‌ها برای صفحه لاگین — با رنگ تم هر نقش."""
    return [{"key": k, **v} for k, v in ROLE_META.items()]


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.username == body.username.strip()).first()
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "نام کاربری یا رمز عبور اشتباه است")
    if not u.active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "حساب شما غیرفعال است")
    u.last_login = datetime.utcnow()
    db.commit()
    return {"access_token": create_access_token(u.id, u.role, u.username), "token_type": "bearer", "user": _user_out(u), "role_meta": ROLE_META[u.role]}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": _user_out(user), "role_meta": ROLE_META.get(user.role, {"name": user.role, "icon": "👤", "c1": "#a78bfa", "c2": "#7c3aed"})}
