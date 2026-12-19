"""نقطه ورود FastAPI — سرویس API + سرو کردن فرانتِ بیلد‌شده. نسخه ۳٫۰ (SRS ۰٫۴)."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from starlette.responses import FileResponse

from .config import APP_NAME, APP_VERSION, CORS_ORIGINS, FRONTEND_DIST
from .database import Base, SessionLocal, engine
from .models import SystemSetting
from .routers import (accountant, admin, admin_v4, analytics, assistant, auth, buyer,
                      channels, commands, finance, integration_events,
                      inventory, ops, payroll, producer, shop, supervisor,
                      workdesk, worker)
from .seed import seed_if_empty
from .seed_v3 import seed_v3_if_empty
from .models_v4 import (Address, AuditLog, Coupon, ProductImage, ProductVariant,
                        ShippingMethod, ShopEvent, StoreOrder, StoreOrderItem,
                        SupportTicket)  # noqa: F401 — ثبت جداول v4
from .seed_v4 import seed_v4_if_empty, _ensure_columns_v4

app = FastAPI(title=APP_NAME, version=APP_VERSION,
              description="سامانه مدیریت زنجیره تأمین کشاورزی — نسخه عملیاتی ۳٫۰: دفتر کل دوطرفه، "
                          "مرجع واحد موجودی، پرونده تولید، حقوق و کانال‌های چندگانه (SRS ۰٫۴)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/meta/theme", tags=["meta"])
def public_theme_default():
    """پیش‌فرض تم برای صفحه ورود و کاربرانِ بدون انتخاب شخصی — عمومی، بدون احراز هویت."""
    db = SessionLocal()
    try:
        rows = {r.key: r.value for r in db.query(SystemSetting).all()}
    finally:
        db.close()
    return {"mode": rows.get("theme_mode") or "dark",
            "palette": rows.get("theme_palette") or "aurora"}


for r in (auth, admin, admin_v4, producer, supervisor, worker, accountant, buyer, shop,
          ops, inventory, finance, payroll, channels, workdesk, assistant,
          integration_events, analytics, commands):
    app.include_router(r.router)


def _ensure_columns():
    """مهاجرت سبک ستون‌های افزوده برای بانک‌های SQLite قدیمی (نسخه ۲٫۱ → ۳٫۰)."""
    insp = inspect(engine)
    if "orders" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("orders")}
        if "market_source_ref" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE orders ADD COLUMN market_source_ref VARCHAR(48) DEFAULT ''"))
    if "contractrefs" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("contractrefs")}
        for col, typ in [("clm_code", "VARCHAR(32) DEFAULT ''"), ("clm_status", "VARCHAR(32) DEFAULT ''"),
                         ("clm_stage", "VARCHAR(24) DEFAULT ''"), ("clm_amount_rial", "INTEGER DEFAULT 0"),
                         ("clm_renew_due", "VARCHAR(32) DEFAULT ''"), ("clm_synced_at", "VARCHAR(40) DEFAULT ''")]:
            if col not in cols:
                with engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE contractrefs ADD COLUMN {col} {typ}"))
    if "reservations" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("reservations")}
        if "resolved" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE reservations ADD COLUMN resolved BOOLEAN DEFAULT 0"))


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    _ensure_columns()
    _ensure_columns_v4()  # ستون‌های v4 پیش از هر seed
    db = SessionLocal()
    try:
        s1 = seed_if_empty(db)
        s2 = seed_v3_if_empty(db)
        s3 = seed_v4_if_empty(db)
        n = _scale_shop_prices_once(db)
        print(f"✅ بانک اطلاعاتی آماده شد — seed نمایشی: {'انجام شد' if s1 else 'موجود بود'} | "
              f"داده عملیاتی v3: {'انجام شد' if s2 else 'موجود بود'}"
              + (f" | قیمت فروشگاه ×۲ ({n} کالا)" if n else ""))
    finally:
        db.close()


def _scale_shop_prices_once(db):
    """بازبینی قیمت ۴٫۰٫۵ — همه قیمت‌های فروشگاه یک‌بار ×۲ (مهاجرت ایدم‌پوتنت با نشانگر در syssettings).
    روی بانک تازه و بانک قدیمی به یک شکل کار می‌کند؛ اقلام سفارش‌های تاریخی دست‌نخورده می‌ماند."""
    from .models import Product, SystemSetting
    from .models_v4 import ProductVariant
    if db.query(SystemSetting).filter(SystemSetting.key == "prices_doubled_v405").first():
        return 0
    n = 0
    for p in db.query(Product).all():
        p.price_rial = p.price_rial * 2
        n += 1
    for v in db.query(ProductVariant).all():
        v.price_rial = v.price_rial * 2
        if v.compare_at_rial:
            v.compare_at_rial = v.compare_at_rial * 2
    db.add(SystemSetting(key="prices_doubled_v405", value="1"))
    db.commit()
    return n


@app.get("/api/health")
def health():
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION}


# ── سرو کردن فرانت React بیلد‌شده — مسیرهای کاندید: بسته پرتیبل (app/../web) و مخزن ──
_here = os.path.dirname(__file__)  # …/app
_candidates = [
    os.path.normpath(os.path.join(_here, "..", FRONTEND_DIST)),        # بسته پرتیبل: app/../web
    os.path.normpath(os.path.join(_here, "..", "..", FRONTEND_DIST)),  # مخزن: ../frontend/dist
]
_dist = next((c for c in _candidates if os.path.isdir(c)), "")
if _dist:
    app.mount("/assets", StaticFiles(directory=os.path.join(_dist, "assets")), name="assets")

    @app.middleware("http")
    async def _hashed_assets_cache(request, call_next):
        """فایل‌های هش‌دار assets کش دائمی می‌گیرند (StaticFiles خودش هدر کش نمی‌گذارد)"""
        resp = await call_next(request)
        if request.url.path.startswith("/assets"):
            resp.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
        return resp

    @app.get("/{path:path}")
    def spa(path: str):
        full = os.path.join(_dist, path)
        if path and os.path.isfile(full):
            # فایل‌های هش‌دار Vite برای همیشه کش می‌شوند؛ بقیه (index.html، تصاویر) همیشه بازبینی می‌شوند
            cc = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
            return FileResponse(full, headers={"Cache-Control": cc})
        # SPA fallback — no-cache تا به‌روزرسانی نسخه فوراً با یک رفرش به کاربر برسد
        return FileResponse(os.path.join(_dist, "index.html"), headers={"Cache-Control": "no-cache"})
