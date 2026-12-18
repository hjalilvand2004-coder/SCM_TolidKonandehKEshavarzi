# -*- coding: utf-8 -*-
"""مدل‌های نسخه ۴٫۰ — فروشگاه آماده فروش:
تنوع محصول، تصاویر با متن جایگزین، کد تخفیف، روش‌های ارسال، سفارش فروشگاه (خرید مهمان + ایدم‌پوتنسی)،
آدرس خریدار، تیکت پشتیبانی/مرجوعی، لاگ تغییرات حساس، رویدادهای تحلیلی تجمیعی."""
from datetime import datetime

from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, Text)

from .database import Base


class ProductVariant(Base):
    __tablename__ = "productvariants"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    label = Column(String(80), nullable=False)              # «۵ کیلویی» / «۴٫۶ گرمی»
    sku = Column(String(32), unique=True, nullable=False)   # کد یکتای هر گزینه — P1-V1
    price_rial = Column(Integer, nullable=False)
    compare_at_rial = Column(Integer, default=0)            # قیمت قبل از تخفیف (خط‌خورده) — ۰ = بدون تخفیف
    stock_kg = Column(Float, default=0)
    active = Column(Boolean, default=True)
    sort = Column(Integer, default=0)


class ProductImage(Base):
    __tablename__ = "productimages"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    url = Column(String(240), nullable=False)               # /img/pomegranate.jpg
    alt = Column(String(240), default="")                   # متن جایگزین (دسترس‌پذیری/سئو)
    sort = Column(Integer, default=0)


class Coupon(Base):
    __tablename__ = "coupons"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), unique=True, nullable=False)  # NOWRUZ1405
    kind = Column(String(12), default="percent")            # percent|amount
    value = Column(Integer, nullable=False)                 # درصد یا مبلغ ریالی
    min_purchase_rial = Column(Integer, default=0)
    max_uses = Column(Integer, default=0)                   # ۰ = بی‌سقف
    used_count = Column(Integer, default=0)
    category = Column(String(48), default="")               # محدودیت دسته — خالی = همه
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ShippingMethod(Base):
    __tablename__ = "shippingmethods"
    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False)
    cost_rial = Column(Integer, default=0)
    eta_fa = Column(String(48), default="")                 # «۱ روز کاری»
    free_over_rial = Column(Integer, default=0)             # ۰ = ارسال رایگان ندارد
    active = Column(Boolean, default=True)
    sort = Column(Integer, default=0)


class StoreOrder(Base):
    """سفارش فروشگاه وب — خرید مهمان یا خریدار واردشده؛ جدای از Order دمو رزروی نسخه ۳."""
    __tablename__ = "storeorders"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)          # SO2-105
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # مهمان = خالی
    guest_name = Column(String(120), default="")
    guest_phone = Column(String(32), default="")            # احراز مالکیت پیگیری
    city = Column(String(64), default="")
    address = Column(String(300), default="")
    postal_code = Column(String(16), default="")
    note = Column(String(300), default="")
    items_subtotal_rial = Column(Integer, default=0)
    discount_rial = Column(Integer, default=0)
    shipping_cost_rial = Column(Integer, default=0)
    total_rial = Column(Integer, default=0)
    coupon_code = Column(String(32), default="")
    shipping_method_id = Column(Integer, ForeignKey("shippingmethods.id"), nullable=True)
    shipping_name = Column(String(80), default="")
    tracking_code = Column(String(48), default="")
    status = Column(String(24), default="paid")             # paid|preparing|shipped|delivered|cancelled|return_requested|refund_approved|return_rejected
    payment_status = Column(String(24), default="paid")     # paid|failed|pending — درگاه نمایشی
    idempotency_key = Column(String(64), unique=True, nullable=True)  # پاسخ تکراری درگاه = سفارش تکراری نیست
    created_at = Column(DateTime, default=datetime.utcnow)


class StoreOrderItem(Base):
    __tablename__ = "storeorderitems"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("storeorders.id"), nullable=False, index=True)
    variant_id = Column(Integer, ForeignKey("productvariants.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    name = Column(String(200), default="")                  # نام + لیبل تنوع — اسنپ‌شات
    sku = Column(String(32), default="")
    qty = Column(Integer, default=1)
    unit_price_rial = Column(Integer, default=0)            # قیمت لحظه ثبت
    line_total_rial = Column(Integer, default=0)


class Address(Base):
    __tablename__ = "addresses"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(64), default="خانه")
    city = Column(String(64), default="")
    address = Column(String(300), default="")
    postal_code = Column(String(16), default="")
    is_default = Column(Boolean, default=False)


class SupportTicket(Base):
    __tablename__ = "supporttickets"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)  # TK-041
    order_code = Column(String(24), default="")
    name = Column(String(120), default="")
    phone = Column(String(32), default="")
    kind = Column(String(16), default="support")            # return|support
    message = Column(String(500), default="")
    status = Column(String(16), default="open")             # open|resolved|rejected
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    """ثبت تغییرات حساس — چه کسی، چه چیزی، چه زمانی."""
    __tablename__ = "auditlog"
    id = Column(Integer, primary_key=True)
    username = Column(String(64), default="")
    role = Column(String(32), default="")
    action = Column(String(80), nullable=False)             # order_status|variant_update|coupon_create|…
    entity = Column(String(40), default="")
    entity_id = Column(String(40), default="")
    detail = Column(String(400), default="")
    at = Column(DateTime, default=datetime.utcnow)


class ShopEvent(Base):
    """رویدادهای تحلیلی تجمیعی — بدون داده شخصی (سئو/تحلیل پایه نسخه اول)."""
    __tablename__ = "shopevents"
    id = Column(Integer, primary_key=True)
    event = Column(String(32), nullable=False)              # view_product|add_to_cart|begin_checkout|purchase
    product_id = Column(Integer, nullable=True)
    session = Column(String(40), default="")                # شناسه ناشناس مرورگر
    at = Column(DateTime, default=datetime.utcnow)
