# -*- coding: utf-8 -*-
"""patch_backend_v32.py — backend نسخه ۳٫۲: جدول syssettings + endpoints تم + bump نسخه"""
import io, os, re

R = os.path.join(os.path.dirname(__file__), "..", "backend", "app")

# ۱) models.py — جدول تنظیمات سراسری
p = os.path.join(R, "models.py")
s = io.open(p, encoding="utf-8").read()
s += """

class SystemSetting(Base):
    \"\"\"تنظیمات سراسری سامانه (کلید/مقدار) — پیش‌فرض تم برای همه کاربران (نسخه ۳٫۲).\"\"\"
    __tablename__ = "syssettings"
    key = Column(String(64), primary_key=True)
    value = Column(String(240), default="")
    updated_at = Column(String(24), default="")
"""
io.open(p, "w", encoding="utf-8").write(s)

# ۲) config.py — نسخه + پالت‌های مجاز
p = os.path.join(R, "config.py")
s = io.open(p, encoding="utf-8").read()
s = s.replace('APP_VERSION = "3.1.0"', 'APP_VERSION = "3.2.0"')
s += """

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
"""
io.open(p, "w", encoding="utf-8").write(s)

# ۳) admin.py — endpoints پیش‌فرض تم (فقط مدیر)
p = os.path.join(R, "routers", "admin.py")
s = io.open(p, encoding="utf-8").read()
s = s.replace(
    "from ..models import (IntegrationOutbox, IntegrationService,\n"
    "                      OptionalFieldProbe, SystemLog, User)",
    "from ..config import APP_VERSION, THEME_MODES, THEME_PALETTES\n"
    "from ..models import (IntegrationOutbox, IntegrationService,\n"
    "                      OptionalFieldProbe, SystemLog, SystemSetting, User)")
s += '''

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
                      username: str = Depends(require_role("admin"))):
    """مدیر طیف رنگی و حالت پیش‌فرض سامانه را برای همه تعیین می‌کند."""
    if body.mode not in THEME_MODES:
        raise HTTPException(status_code=422, detail=f"حالت نامعتبر — مجاز: {list(THEME_MODES)}")
    if body.palette not in THEME_PALETTES:
        raise HTTPException(status_code=422, detail=f"پالت نامعتبر — مجاز: {list(THEME_PALETTES)}")
    _set_setting(db, "theme_mode", body.mode, username)
    _set_setting(db, "theme_palette", body.palette, username)
    db.commit()
    return {"ok": True, "mode": body.mode, "palette": body.palette,
            "message": f"پیش‌فرض تم سامانه روی «{THEME_MODES[body.mode]} / {THEME_PALETTES[body.palette]}» ثبت شد"}
'''
io.open(p, "w", encoding="utf-8").write(s)

# ۴) main.py — endpoint عمومی پیش‌فرض تم (پیش از ورود هم در دسترس است)
p = os.path.join(R, "main.py")
s = io.open(p, encoding="utf-8").read()
old = 'for r in (auth, admin, producer, supervisor, worker, accountant, buyer,'
new = '''@app.get("/api/meta/theme", tags=["meta"])
def public_theme_default():
    """پیش‌فرض تم برای صفحه ورود و کاربرانِ بدون انتخاب شخصی — عمومی، بدون احراز هویت."""
    db = SessionLocal()
    try:
        rows = {r.key: r.value for r in db.query(SystemSetting).all()}
    finally:
        db.close()
    return {"mode": rows.get("theme_mode") or "dark",
            "palette": rows.get("theme_palette") or "aurora"}


for r in (auth, admin, producer, supervisor, worker, accountant, buyer,'''
assert old in s; s = s.replace(old, new, 1)
s = s.replace("from .models import", "from .models import")  # (نopc)
io.open(p, "w", encoding="utf-8").write(s)

# اطمینان از import SystemSetting در main.py
s = io.open(p, encoding="utf-8").read()
if "SystemSetting" not in s.split("def public_theme_default")[0]:
    s = s.replace("from .database import Base, SessionLocal, engine",
                  "from .database import Base, SessionLocal, engine\nfrom .models import SystemSetting")
    io.open(p, "w", encoding="utf-8").write(s)

# ۵) VERSION
io.open(os.path.join(os.path.dirname(__file__), "..", "VERSION"), "w").write("3.2.0")

import ast
for f in [os.path.join(R, "models.py"), os.path.join(R, "config.py"),
          os.path.join(R, "routers", "admin.py"), os.path.join(R, "main.py")]:
    ast.parse(io.open(f, encoding="utf-8").read())
print("✅ backend نسخه ۳٫۲ اعمال شد (models/config/admin/main/VERSION) — سینتکس سالم")
