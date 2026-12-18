"""تنظیمات سامانه کشتیار۳۶۰ — از متغیرهای محیطی (فایل .env) خوانده می‌شود."""
import os

# بانک اطلاعاتی: پیش‌فرض SQLite؛ برای PostgreSQL فقط DATABASE_URL را عوض کنید
# مثال: postgresql+psycopg://keshtyar:pass@localhost:5432/keshtyar
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./keshtyar.db")

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production-9f2c1a")
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "8"))

# مسیر خروجی فرانت (frontend/dist) — اگر موجود باشد بک‌اند خودش فرانت را سرو می‌کند
FRONTEND_DIST = os.getenv("FRONTEND_DIST", "frontend/dist")

# CORS برای حالت توسعه (vite روی 5173)
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

APP_NAME = "کشتیار۳۶۰ — سامانه مدیریت زنجیره تأمین کشاورزی"
APP_VERSION = "3.2.0"


# طیف‌های رنگی مجاز تم (نسخه ۳٫۲) — کلیدها با frontend/src/styles.css هماهنگ است
THEME_PALETTES = {
    "aurora": "شفق قطبی",
    "ocean": "اقیانوس",
    "emerald": "زمرد",
    "sunset": "غروب",
    "rose": "رزگلد",
    "mono": "فولادی",
}
THEME_MODES = {"dark": "شب", "light": "روز"}
