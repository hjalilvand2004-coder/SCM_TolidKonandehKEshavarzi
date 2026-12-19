# -*- coding: utf-8 -*-
"""راه‌اندازی نسخه ۴٫۰ — یک‌بار برای هر بانک:
تنوع پیش‌فرض از خود محصول، تصاویر استودیویی با alt، روش‌های ارسال، کوپن نمونه واقعی،
نقش‌های content و support، کلید TOTP مدیر + مهاجرت ستون‌های سبک."""
import base64
import hashlib
import hmac
import struct
import time

from sqlalchemy import inspect, text

from .database import SessionLocal, engine
from .models import Product, SystemLog, User
from .models_v4 import (Coupon, ProductImage, ProductVariant, ShippingMethod,
                        StoreOrder, StoreOrderItem)


def _totp(secret_b32: str, step: int = 30, digits: int = 6, t: int = None) -> str:
    """TOTP استاندارد RFC-6238 با کتابخانه استاندارد — بدون وابستگی بیرونی."""
    key = base64.b32decode(secret_b32, casefold=True)
    counter = int(t if t is not None else time.time()) // step
    msg = struct.pack(">Q", counter)
    dig = hmac.new(key, msg, hashlib.sha1).digest()
    off = dig[-1] & 0x0F
    code = (struct.unpack(">I", dig[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


# کلید نمایشی مستندشده در راهنمای پنل — مدیر می‌تواند از «امنیت» بازتولیدش کند
DEMO_TOTP_SECRET = "JBSWY3DPEHPK3PXP"


def _ensure_columns_v4():
    insp = inspect(engine)
    if "users" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("users")}
        if "totp_secret" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE users ADD COLUMN totp_secret VARCHAR(64) DEFAULT ''"))
    if "products" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("products")}
        if "brand" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE products ADD COLUMN brand VARCHAR(64) DEFAULT 'کشتیار'"))


# نقشه تصویر بر اساس کلیدواژه نام محصول — عکس اصلی + عکس بسته‌بندی/جزئیات
_IMG_MAP = [
    ("انار", [("/img/pomegranate.jpg", "انار درجه یک تازه — نمای اصلی"),
              ("/img/pomegranate-box.jpg", "بسته‌بندی کارتنی انار — سورت‌شده")]),
    ("انگور", [("/img/grape.jpg", "انگور عسکری تازه — خوشه با برگ"),
               ("/img/pomegranate-box.jpg", "بسته‌بندی انگور — کارتنی سورت‌شده")]),
    ("زعفران", [("/img/saffron.jpg", "زعفران دسته اول — شیشه شاخه‌های سرخ"),
                ("/img/saffron-gift.jpg", "بسته‌بندی هدیه زعفران — ویال‌های شیشه‌ای")]),
    ("آب‌انار", [("/img/juice.jpg", "آب‌انار طبیعی ۱۰۰٪ — بطری شیشه‌ای"),
                 ("/img/pomegranate.jpg", "از انار خود باغ — بدون شکر افزوده")]),
    ("خرما", [("/img/dates.jpg", "خرمای مضافتی تازه — کاسه چوبی"),
              ("/img/pomegranate-box.jpg", "بسته‌بندی خرما — کارتنی")]),
    ("کشمش", [("/img/raisins.jpg", "کشمش پلویی طلایی — پارکی چوبی"),
              ("/img/pomegranate-box.jpg", "بسته‌بندی کشمش — کارتنی")]),
]
_FALLBACK_IMG = [("/img/pomegranate-box.jpg", "بسته‌بندی محصول باغ کشتیار")]


def seed_v4_if_empty(db) -> bool:
    """یک‌بار اجرا: اگر هیچ تنوعی نبود، تمام دارایی‌های فروشگاه v4 ساخته می‌شود."""
    _ensure_columns_v4()
    if db.query(ProductVariant).count() > 0:
        return False

    # ۱) تنوع و تصویر برای هر محصول فعال
    for p in db.query(Product).all():
        if not p.brand:
            p.brand = "کشتیار"
        n = 5.0 if "۵ کیلویی" in p.name else (10.0 if "۱۰" in p.name else (3.0 if "۳ کیلویی" in p.name else 1.0))
        v1 = ProductVariant(product_id=p.id, label=p.name.split("—")[-1].strip() if "—" in p.name else "بسته استاندارد",
                            sku=f"P{p.id}-V1", price_rial=p.price_rial, stock_kg=p.stock_kg, sort=0)
        db.add(v1)
        imgs = next((imgs for key, imgs in _IMG_MAP if key in p.name), _FALLBACK_IMG)
        for i, (url, alt) in enumerate(imgs):
            db.add(ProductImage(product_id=p.id, url=url, alt=alt, sort=i))
    db.flush()

    # ۲) تنوع دوم برای تنوع انتخاب — بسته بزرگ با قیمت واقعی‌تر (تخفیف حجمی)
    for p in db.query(Product).all():
        if p.stock_kg >= 10:
            big_kg = 10.0 if "۵ کیلویی" in p.name else (6.0 if "۳ کیلویی" in p.name else 2.0)
            db.add(ProductVariant(product_id=p.id, label=f"بسته بزرگ {('۱۰' if big_kg == 10 else ('۶' if big_kg == 6 else '۲'))} کیلویی" if "کیلویی" in p.name else f"بسته بزرگ ({big_kg:g} واحد)",
                                  sku=f"P{p.id}-V2", price_rial=int(p.price_rial * (big_kg / max(n, 1)) * 0.95 / 1000) * 1000,
                                  stock_kg=round(p.stock_kg / 2), sort=1))
    db.flush()

    # ۳) روش‌های ارسال با هزینه و زمان تقریبی — شفاف پیش از پرداخت
    if db.query(ShippingMethod).count() == 0:
        db.add_all([
            ShippingMethod(name="پیک شهری (زرین‌دشت و حاشیه)", cost_rial=350_000, eta_fa="همان روز تا ۶ ساعت", free_over_rial=5_000_000, sort=0),
            ShippingMethod(name="پست پیشتاز سراسری", cost_rial=450_000, eta_fa="۲ تا ۳ روز کاری", free_over_rial=5_000_000, sort=1),
            ShippingMethod(name="باربری تخصصی میوه (بزرگ)", cost_rial=800_000, eta_fa="۳ تا ۵ روز کاری", free_over_rial=0, sort=2),
        ])

    # ۴) کوپن واقعی قابل آزمایش — ۱۰٪ با حداقل خرید ۲۰۰ هزار تومان و سقف ۱۰۰ بار
    if db.query(Coupon).count() == 0:
        db.add(Coupon(code="NOWRUZ1405", kind="percent", value=10, min_purchase_rial=2_000_000, max_uses=100))

    # ۴٫۵) سفارش نمونه برای نمایش پیگیری و آزمایش دستیار — قیمت لحظه ثبت همان قیمت قدیمی است (اسنپ‌شات تاریخی)
    if db.query(StoreOrder).count() == 0:
        v0 = db.query(ProductVariant).order_by(ProductVariant.id).first()
        if v0 is not None:
            ship0 = db.query(ShippingMethod).order_by(ShippingMethod.sort).first()
            so = StoreOrder(code="SO1-101", guest_name="مشتری نمونه", guest_phone="09120000111",
                            city="زرین‌دشت", address="خیابان اصلی، مجتمع کشت و صنعت کشتیار، پلاک ۱",
                            items_subtotal_rial=v0.price_rial, shipping_cost_rial=ship0.cost_rial if ship0 else 450_000,
                            total_rial=v0.price_rial + (ship0.cost_rial if ship0 else 450_000),
                            shipping_method_id=ship0.id if ship0 else None,
                            shipping_name=ship0.name if ship0 else "پست پیشتاز سراسری",
                            tracking_code="PST-1405-88123", status="shipped", payment_status="paid")
            db.add(so)
            db.flush()
            db.add(StoreOrderItem(order_id=so.id, variant_id=v0.id, product_id=v0.product_id,
                                  name=v0.label, sku=v0.sku, qty=1, unit_price_rial=v0.price_rial,
                                  line_total_rial=v0.price_rial))


    # ۵) نقش‌های عملیاتی جدید: محتوا و پشتیبانی + کلید TOTP مدیر
    from .security import hash_password
    for username, name, role, pw in [("content", "کارشناس محتوا", "content", "Content@1405"),
                                     ("support", "کارشناس پشتیبانی", "support", "Support@1405")]:
        if not db.query(User).filter(User.username == username).first():
            db.add(User(username=username, name=name, role=role, password_hash=hash_password(pw), phone="۰۹۱۵۰۰۰۰۰۰۰"))
    admin = db.query(User).filter(User.role == "admin").first()
    if admin is not None and not getattr(admin, "totp_secret", ""):
        admin.totp_secret = DEMO_TOTP_SECRET
    db.add(SystemLog(ts="نسخه ۴٫۰", username="سیستم", event="راه‌اندازی فروشگاه آماده‌فروش", ref="v4-seed"))
    db.commit()
    return True


def totp_now(secret_b32: str) -> str:
    return _totp(secret_b32)


def totp_verify(secret_b32: str, code: str, window: int = 1) -> bool:
    """پنجره ±۱ گام (۳۰ ثانیه) برای تأخیر ساعت."""
    now = int(time.time())
    return any(hmac.compare_digest(_totp(secret_b32, t=now - w * 30), (code or "").strip()) for w in range(-window, window + 1))
