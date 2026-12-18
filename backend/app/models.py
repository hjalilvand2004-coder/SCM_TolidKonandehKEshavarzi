"""مدل‌های ORM — هر دسته داده فقط یک مسئول دارد (طبق SRS فصل ۶)."""
from datetime import datetime

from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, Text)
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(32), nullable=False, index=True)  # admin|producer|supervisor|worker|accountant|buyer
    phone = Column(String(32), default="")
    active = Column(Boolean, default=True)
    totp_secret = Column(String(64), default="")  # v4: کلید ورود دومرحله‌ای مدیر
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    worklogs = relationship("WorkLog", back_populates="worker", foreign_keys="WorkLog.worker_id")


class Plot(Base):
    __tablename__ = "plots"
    id = Column(Integer, primary_key=True)
    code = Column(String(16), unique=True, nullable=False)      # A3, B1, ...
    title = Column(String(120), nullable=False)                  # انار ساوه
    farm = Column(String(120), default="")
    area_ha = Column(Float, default=0)
    status = Column(String(32), default="در تولید")              # گلدهی|برداشت|آماده برداشت|در تولید
    progress = Column(Integer, default=0)                        # ۰..۱۰۰


class WorkOrder(Base):
    __tablename__ = "workorders"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)       # WO-041
    op_type = Column(String(80), nullable=False)                 # برداشت|آبیاری|سم‌پاشی|...
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    date_jalali = Column(String(32), default="")
    crew = Column(String(32), default="")                        # «۶ نفر»
    status = Column(String(24), default="pending")               # pending|running|done
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    plot = relationship("Plot")


class WorkLog(Base):
    __tablename__ = "worklogs"
    id = Column(Integer, primary_key=True)
    worker_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    worker_name = Column(String(120), default="")                # برای پیمان ماشین‌آلات
    kind = Column(String(16), default="daily")                   # daily|piece|machine
    activity = Column(String(120), nullable=False)
    amount = Column(String(32), default="")                      # «۱ روز» / «۱۲۰ کیلو» / «۸ ساعت»
    rate_rial = Column(Integer, default=0)
    total_rial = Column(Integer, default=0)
    status = Column(String(16), default="pending")               # pending|approved
    date_jalali = Column(String(32), default="")
    note = Column(String(240), default="")
    period_code = Column(String(24), default="PER-1405-09")

    worker = relationship("User", back_populates="worklogs", foreign_keys=[worker_id])


class Batch(Base):
    __tablename__ = "batches"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), unique=True, nullable=False, index=True)  # B-1405-017
    product = Column(String(120), nullable=False)
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    grade = Column(String(24), default="درجه یک")                # درجه یک|درجه دو|صناعتی|ویژه
    weight_kg = Column(Float, default=0)
    status = Column(String(32), default="آزاد")                  # آزاد|رزرو شده|فروش رفته
    harvest_date = Column(String(32), default="")

    plot = relationship("Plot")


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)                   # انار درجه یک — ۵ کیلویی
    emoji = Column(String(8), default="🍎")
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=True)
    price_rial = Column(Integer, nullable=False)
    stock_kg = Column(Float, default=0)
    active = Column(Boolean, default=True)
    brand = Column(String(64), default="کشتیار")  # v4: برند برای جستجو

    batch = relationship("Batch")


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)       # SO-219 / MK-941
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    channel = Column(String(16), default="shop")                 # shop|market|b2b|contract
    total_rial = Column(Integer, default=0)
    status = Column(String(24), default="processing")            # pending_payment|processing|shipping|delivered|return_requested
    market_source_ref = Column(String(48), default="")           # شناسه سفارش در بازار خرد — برای ادغام تکراری
    created_at = Column(DateTime, default=datetime.utcnow)

    buyer = relationship("User")
    items = relationship("OrderItem", back_populates="order")


class OrderItem(Base):
    __tablename__ = "orderitems"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    qty = Column(Integer, default=1)
    price_rial = Column(Integer, default=0)

    order = relationship("Order", back_populates="items")
    product = relationship("Product")


class Reservation(Base):
    __tablename__ = "reservations"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)       # RSV-091
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    qty_kg = Column(Float, default=0)
    hours_left = Column(Integer, default=48)
    status = Column(String(16), default="active")                # active|converted|expired
    resolved = Column(Boolean, default=False)                    # منقضیِ حل‌شده (تاریخچه) مانع تسویه نیست
    created_at = Column(DateTime, default=datetime.utcnow)

    buyer = relationship("User")
    product = relationship("Product")


class Period(Base):
    __tablename__ = "periods"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)       # PER-1405-09
    name = Column(String(32), nullable=False)                    # آذر
    item_count = Column(Integer, default=0)
    pending_count = Column(Integer, default=0)
    total_wage_rial = Column(Integer, default=0)
    locked = Column(Boolean, default=False)


class Voucher(Base):
    __tablename__ = "vouchers"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)       # VC-084
    kind = Column(String(16), default="adjust")                  # adjust|wage|contract
    desc = Column(String(240), default="")
    amount_rial = Column(Integer, default=0)
    period_code = Column(String(24), default="")
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Team(Base):
    __tablename__ = "teams"
    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False)                    # تیم الف
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    members = Column(Integer, default=0)                         # تأییدشده
    needed = Column(Integer, default=8)
    shift = Column(String(32), default="صبح (۰۶–۱۴)")
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    plot = relationship("Plot")


class HarvestPlan(Base):
    __tablename__ = "harvestplans"
    id = Column(Integer, primary_key=True)
    day_jalali = Column(String(48), nullable=False)              # شنبه ۲۷ آذر
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    target_ton = Column(Float, default=0)
    crew_count = Column(Integer, default=0)
    hours = Column(String(16), default="۰۶–۱۴")
    status = Column(String(24), default="pending")               # running|pending|done

    plot = relationship("Plot")


class SortRecord(Base):
    __tablename__ = "sortrecords"
    id = Column(Integer, primary_key=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    grade = Column(String(24), default="درجه یک")
    weight_kg = Column(Float, default=0)
    packaging = Column(String(24), default="")                   # PK-033
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("Batch")


class IntegrationService(Base):
    __tablename__ = "integrations"
    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False)                    # SSO سازمانی
    kind = Column(String(40), default="REST")                    # OAuth2|REST|REST / Webhook|REST / صف
    retries = Column(Integer, default=5)
    status = Column(String(16), default="connected")             # connected|pending|error
    last_sync = Column(String(48), default="")                   # «۲ دقیقه پیش»
    endpoint = Column(String(200), default="")


class IntegrationOutbox(Base):
    __tablename__ = "outbox"
    id = Column(Integer, primary_key=True)
    message = Column(String(240), nullable=False)
    destination = Column(String(80), default="")
    attempts = Column(Integer, default=1)
    status = Column(String(16), default="sent")                  # sent|pending
    created_at = Column(DateTime, default=datetime.utcnow)


class SystemLog(Base):
    __tablename__ = "syslogs"
    id = Column(Integer, primary_key=True)
    ts = Column(String(24), default="")
    username = Column(String(80), default="")
    event = Column(String(240), nullable=False)
    ref = Column(String(64), default="")
    status = Column(String(32), default="موفق")


class OptionalFieldProbe(Base):
    """پایش نمایش فیلدهای اختیاری فرم‌ها (FR-19)."""
    __tablename__ = "optionalfields"
    id = Column(Integer, primary_key=True)
    form = Column(String(120), nullable=False)
    field = Column(String(80), default="")
    shown_pct = Column(Integer, default=0)


class SystemSetting(Base):
    """تنظیمات سراسری سامانه (کلید/مقدار) — پیش‌فرض تم برای همه کاربران (نسخه ۳٫۲)."""
    __tablename__ = "syssettings"
    key = Column(String(64), primary_key=True)
    value = Column(String(240), default="")
    updated_at = Column(String(24), default="")


class ShopInquiry(Base):
    """درخواست خرید بازدیدکننده بدون حساب — از ویترین عمومی فروشگاه (نسخه ۳٫۳)."""
    __tablename__ = "shopinquiries"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, default="")
    name = Column(String(120), nullable=False)
    phone = Column(String(32), default="")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    qty = Column(Integer, default=1)
    note = Column(String(240), default="")
    ts = Column(String(24), default="")
    status = Column(String(24), default="new")  # new|contacted|done
    product = relationship("Product")
