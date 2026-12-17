"""وابستگی‌های FastAPI: نشست دیتابیس، کاربر جاری و کنترل نقش (RBAC)."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .models_v3 import UserPermission
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if cred is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "توکن ارائه نشده است")
    payload = decode_token(cred.credentials)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "توکن نامعتبر یا منقضی است")
    user = db.get(User, int(payload["sub"]))
    if not user or not user.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "کاربر یافت نشد یا غیرفعال است")
    return user


def require_role(*roles: str):
    """کارخانه وابستگی نقش — مثال: Depends(require_role('admin'))"""
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"دسترسی برای نقش «{user.role}» مجاز نیست — لازم: {'، '.join(roles)}",
            )
        return user
    return checker


def require_permission(*set_codes: str):
    """کنترل مجوز با محدوده — نقش با مجوز یکی نیست (فصل ۱ SRS ۰٫۴).
    مثال: Depends(require_permission('provisioning')) — مدیر سامانه همیشه مجاز است."""
    def checker(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        if user.role == "admin":
            return user
        rows = (db.query(UserPermission)
                .filter(UserPermission.user_id == user.id,
                        UserPermission.set_code.in_(set_codes)).all())
        if not rows:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"مجوز «{' یا '.join(set_codes)}» لازم است — برای نقش «{user.role}» تخصیص نیافته است",
            )
        return user
    return checker
