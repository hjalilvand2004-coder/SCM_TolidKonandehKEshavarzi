"""مدل‌های افزوده نسخه ۳٫۰ — طبق SRS نسخه ۰٫۴ (گذار به سامانه عملیاتی).
هر موجودیتِ پیشنهادی سند: Organization/Farm، Party، ProductionCycle، ContractRef،
PurchaseOrder، InventoryMovement، BatchLineage، PayrollRun/Slip، JournalEntry/Line،
OpenItem/Settlement، CustomerCase، Channel/PriceList/ChannelListing، IntegrationEvent.
پول همیشه Integer (ریال) است؛ وزن کیلوگرم با آستانه اختلاف مجاز ±۰٫۰۵ کیلو تطبیق می‌شود.
"""
from datetime import datetime

from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import relationship

from .database import Base


class Organization(Base):
    """سازمان — محدوده بالایی دسترسی و دفتر کل مرجع (تصمیم معماری مالی)."""
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)
    ledger_owner = Column(String(24), default="self")   # self = کشتیار۳۶۰ مرجع | external = سامانه مالی بیرونی
    created_at = Column(DateTime, default=datetime.utcnow)


class Farm(Base):
    __tablename__ = "farms"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # FRM-01
    name = Column(String(120), nullable=False)                   # زرین‌دشت
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)


class Party(Base):
    """طرف تجاری — هر شخص/شرکت یک پرونده با چند نقش (OPS-01)."""
    __tablename__ = "parties"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # PRT-01
    name = Column(String(160), nullable=False)
    kind = Column(String(16), default="person")                 # person|company
    roles = Column(String(200), default="")                     # «مالک زمین، تأمین‌کننده»
    phone = Column(String(32), default="")
    rating = Column(Integer, default=80)                        # امتیاز همکاری ۰..۱۰۰
    docs_status = Column(String(32), default="کامل")            # اعتبار مدارک
    created_at = Column(DateTime, default=datetime.utcnow)


class ProductionCycle(Base):
    """پرونده تولید — مرکز سامانه (قطعه × فصل × محصول)."""
    __tablename__ = "productioncycles"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # CYC-1405-A3
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    season_code = Column(String(16), nullable=False)            # 1405-AUT
    crop = Column(String(80), nullable=False)                   # انار
    status = Column(String(24), default="در جریان")             # در جریان|برداشت|بسته|قرنطینه
    area_ha = Column(Float, default=0)
    expected_ton = Column(Float, default=0)
    started_at = Column(String(32), default="")                 # تاریخ شمسی

    plot = relationship("Plot")


class ContractRef(Base):
    """ارجاع قرارداد به CLM — هشت مرحله CLM، فقط نسخه معتبر نمایش داده می‌شود (OPS-03)."""
    __tablename__ = "contractrefs"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), unique=True, nullable=False)      # CL-1405-012
    party_id = Column(Integer, ForeignKey("parties.id"), nullable=False)
    kind = Column(String(24), default="اجاره زمین")             # اجاره زمین|تأمین|پیمان خدمت
    stage = Column(String(24), default="اجرا")                  # درخواست|تدوین|بازبینی و ریسک|مذاکره|تأیید|امضا|آرشیو و اجرا|تمدید یا خاتمه
    version = Column(Integer, default=1)
    valid = Column(Boolean, default=True)                       # پیش‌نویس/منقضی معتبر نیست
    effective_date = Column(String(32), default="")
    renew_due = Column(String(32), default="")                  # موعد تمدید
    deposit_rial = Column(Integer, default=0)                   # ضمانت
    installments = Column(Integer, default=2)                   # تعداد اقساط
    annual_rent_rial = Column(Integer, default=0)
    drift_note = Column(String(240), default="")                # اختلاف داده محلی و قرارداد منبع
    clm_code = Column(String(32), default="")                   # کد پرونده در سامانه CLM (8072)
    clm_status = Column(String(32), default="")                 # وضعیت خام CLM
    clm_stage = Column(String(24), default="")                  # مرحله نگاشت‌شده هشت‌گانه
    clm_amount_rial = Column(Integer, default=0)
    clm_renew_due = Column(String(32), default="")
    clm_synced_at = Column(String(40), default="")              # زمان آخرین همگام‌سازی موفق
    party = relationship("Party")


class MaterialItem(Base):
    """نهاده و مواد اولیه با واحد و تبدیل واحد (OPS-01)."""
    __tablename__ = "materials"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # MAT-07
    name = Column(String(120), nullable=False)                  # کود فسفاته
    category = Column(String(40), default="نهاده")              # نهاده|بسته‌بندی|سایر
    unit = Column(String(16), default="کیلو")                   # واحد پایه
    conv_factor = Column(Float, default=1.0)                    # تبدیل واحد (کیسه ۲۵ کیلویی = ۲۵)
    conv_unit = Column(String(24), default="")


class PurchaseOrder(Base):
    """خرید — از برنامه تولید تا تطبیق سه‌طرفه سفارش/رسید/صورتحساب (OPS-04)."""
    __tablename__ = "purchaseorders"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # PO-115
    party_id = Column(Integer, ForeignKey("parties.id"), nullable=False)
    cycle_id = Column(Integer, ForeignKey("productioncycles.id"), nullable=True)
    status = Column(String(24), default="درخواست")              # درخواست|استعلام|سفارش داده شد|دریافت جزئی|دریافت کامل|پرداخت شد
    invoice_no = Column(String(40), default="")                 # شماره صورتحساب تأمین‌کننده — تشخیص فاکتور تکراری
    total_rial = Column(Integer, default=0)
    paid_rial = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    party = relationship("Party")
    lines = relationship("PurchaseOrderLine", back_populates="po")


class PurchaseOrderLine(Base):
    __tablename__ = "polines"
    id = Column(Integer, primary_key=True)
    po_id = Column(Integer, ForeignKey("purchaseorders.id"), nullable=False)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=True)
    desc = Column(String(160), default="")
    qty = Column(Float, default=0)
    unit = Column(String(16), default="کیلو")
    unit_price_rial = Column(Integer, default=0)
    received_qty = Column(Float, default=0)                     # دریافت جزئی
    mismatch_note = Column(String(240), default="")             # ثبت مغایرت

    po = relationship("PurchaseOrder", back_populates="lines")
    material = relationship("MaterialItem")


class InventoryState(Base):
    """موجودی به تفکیک وضعیت — فیزیکی، رزروشده، آزاد، قرنطینه، غیرقابل فروش (OPS-07)."""
    __tablename__ = "inventorystates"
    id = Column(Integer, primary_key=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), unique=True, nullable=False)
    physical_kg = Column(Float, default=0)
    reserved_kg = Column(Float, default=0)
    quarantine_kg = Column(Float, default=0)
    unsellable_kg = Column(Float, default=0)
    sell_by = Column(String(32), default="")                    # مهلت فروش / ماندگاری

    batch = relationship("Batch")

    @property
    def free_kg(self) -> float:
        return max(0.0, round(self.physical_kg - self.reserved_kg - self.quarantine_kg - self.unsellable_kg, 3))


class InventoryMovement(Base):
    __tablename__ = "inventorymovements"
    id = Column(Integer, primary_key=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    kind = Column(String(24), nullable=False)   # in|out|reserve|release|quarantine|release_quarantine|adjust|split|merge|transform|return
    qty_kg = Column(Float, nullable=False)
    ref = Column(String(48), default="")                        # سفارش/سند مرجع
    reason = Column(String(240), default="")                    # تعدیل بدون دلیل مجاز نیست
    actor = Column(String(80), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("Batch")


class BatchLineage(Base):
    """پدر-فرزندی بچ: تفکیک، تجمیع، تبدیل به بسته (OPS-06 / OPS-09)."""
    __tablename__ = "batchlineage"
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    child_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    kind = Column(String(16), nullable=False)                   # split|merge|transform
    qty_kg = Column(Float, default=0)
    note = Column(String(200), default="")


class Shipment(Base):
    """محموله — اقلام یک سفارش می‌توانند در چند محموله بروند (OPS-08)."""
    __tablename__ = "shipments"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # SH-067
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    status = Column(String(24), default="آماده")                # آماده|در حمل|تحویل جزئی|تحویل شده|آسیب
    qty_kg = Column(Float, default=0)
    shortfall_kg = Column(Float, default=0)                     # کسری ثبت‌شده
    proof = Column(String(120), default="")                     # مدرک تحویل
    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order")


class ChartAccount(Base):
    """کدینگ حساب نسخه‌دار — کل و معین (FIN-01)."""
    __tablename__ = "chartaccounts"
    id = Column(Integer, primary_key=True)
    code = Column(String(12), unique=True, nullable=False)      # 101, 511 ...
    name = Column(String(120), nullable=False)
    kind = Column(String(16), nullable=False)                   # asset|liability|equity|income|expense
    version = Column(Integer, default=1)
    active = Column(Boolean, default=True)


class JournalEntry(Base):
    """سند حسابداری دوطرفه — ثبت قطعی بازنویسی نمی‌شود؛ اصلاح با سند برگشتی/تعدیلی (FIN-06)."""
    __tablename__ = "journalentries"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # JE-341
    event_type = Column(String(32), nullable=False)             # purchase|wage|sale|rent|payout|adjust|commission...
    event_ref = Column(String(48), nullable=False)              # PO-115 / SO-219 / RSV...
    event_uid = Column(String(64), unique=True, nullable=False) # شناسه یکتای رویداد — جلوگیری از سند دوم (FIN-02)
    period_code = Column(String(24), nullable=False)
    status = Column(String(16), default="posted")               # posted|void
    memo = Column(String(240), default="")
    created_by = Column(String(80), default="سیستم")
    posted_at = Column(DateTime, default=datetime.utcnow)
    reversed_by_code = Column(String(24), default="")           # سند برگشتی متناظر

    lines = relationship("JournalLine", back_populates="entry")


class JournalLine(Base):
    __tablename__ = "journallines"
    id = Column(Integer, primary_key=True)
    entry_id = Column(Integer, ForeignKey("journalentries.id"), nullable=False)
    account_code = Column(String(12), nullable=False)
    debit_rial = Column(Integer, default=0)
    credit_rial = Column(Integer, default=0)
    farm = Column(String(80), default="")                       # ابعاد تحلیلی: مزرعه/قطعه/بچ/کانال/طرف
    plot_code = Column(String(16), default="")
    batch_code = Column(String(32), default="")
    channel = Column(String(24), default="")
    party_code = Column(String(24), default="")

    entry = relationship("JournalEntry", back_populates="lines")


class OpenItem(Base):
    """دریافتنی/پرداختنی باز — سررسید، تسویه جزئی و مانده (FIN-03)."""
    __tablename__ = "openitems"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # AR-219 / AP-115
    kind = Column(String(12), nullable=False)                   # receivable|payable
    party_id = Column(Integer, ForeignKey("parties.id"), nullable=True)
    ref = Column(String(32), default="")                        # SO-219 / PO-115
    amount_rial = Column(Integer, default=0)
    settled_rial = Column(Integer, default=0)
    due_date = Column(String(32), default="")

    party = relationship("Party")

    @property
    def open_rial(self) -> int:
        return max(0, self.amount_rial - self.settled_rial)


class Settlement(Base):
    """تسویه — وجه واقعی دریافت/پرداخت‌شده؛ بدون تطبیق «تسویه قطعی» نمایش داده نمی‌شود (FIN-04)."""
    __tablename__ = "settlements"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # STL-701
    open_item_id = Column(Integer, ForeignKey("openitems.id"), nullable=False)
    amount_rial = Column(Integer, default=0)
    method = Column(String(16), default="gateway")              # gateway|bank|cash
    status = Column(String(16), default="matched")              # matched|unmatched|pending|failed
    gateway_ref = Column(String(48), default="")                # استعلام از درگاه، نه فقط نتیجه مرورگر
    created_at = Column(DateTime, default=datetime.utcnow)

    open_item = relationship("OpenItem")


class Channel(Base):
    """کانال فروش با کارمزد و مهلت رزرو مستقل — اصلاح قاعده ثابت ۴۸ ساعت (فصل ۵ SRS)."""
    __tablename__ = "channels"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # shop|market|b2b|contract
    name = Column(String(80), nullable=False)                   # فروشگاه اختصاصی
    kind = Column(String(16), default="direct")                 # direct|b2b|market|contract
    commission_pct = Column(Float, default=0)                   # کارمزد کانال
    reserve_ttl_hours = Column(Integer, default=48)             # مهلت رزرو بر اساس کانال
    active = Column(Boolean, default=True)


class ChannelListing(Base):
    """انتشار محصول در کانال — بدون ساختن موجودی جداگانه برای هر کانال."""
    __tablename__ = "channellistings"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    price_rial = Column(Integer, nullable=False)
    quota_kg = Column(Float, default=0)                         # سهمیه محافظت‌شده کانال
    active = Column(Boolean, default=True)
    status = Column(String(24), default="منتشر شده")
    UniqueConstraint("product_id", "channel_id", name="uq_listing_product_channel")

    product = relationship("Product")
    channel = relationship("Channel")


class PayrollRun(Base):
    """دوره حقوق — وضعیت مستقل از دوره حسابداری اما مرتبط (فصل ۴ SRS)."""
    __tablename__ = "payrollruns"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # PR-1405-08
    period_code = Column(String(24), nullable=False)
    status = Column(String(16), default="calc")                 # calc|approved|paid|partial
    gross_rial = Column(Integer, default=0)
    deductions_rial = Column(Integer, default=0)
    net_rial = Column(Integer, default=0)
    rules_version = Column(Integer, default=1)                  # نسخه قواعد کسر
    created_by = Column(String(80), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    slips = relationship("PayrollSlip", back_populates="run")


class PayrollSlip(Base):
    """فیش حقوقی — بازنویسی نمی‌شود؛ اصلاح معوقه با سند اصلاحی (PAY-05)."""
    __tablename__ = "payrollslips"
    id = Column(Integer, primary_key=True)
    run_id = Column(Integer, ForeignKey("payrollruns.id"), nullable=False)
    worker_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    worker_name = Column(String(120), default="")
    gross_rial = Column(Integer, default=0)
    deductions_rial = Column(Integer, default=0)
    net_rial = Column(Integer, default=0)
    status = Column(String(16), default="calc")                 # calc|approved|paid|failed
    failure_note = Column(String(160), default="")
    breakdown = Column(Text, default="{}")                      # اقلام قابل پیکربندی

    run = relationship("PayrollRun", back_populates="slips")


class MachineService(Base):
    """کارکرد ماشین‌آلات/پیمانکار — هزینه به پرونده تولید منتسب ولی از حقوق کارکنان جداست (PAY-06)."""
    __tablename__ = "machineservices"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, nullable=False)      # SVC-31
    party_id = Column(Integer, ForeignKey("parties.id"), nullable=False)
    cycle_id = Column(Integer, ForeignKey("productioncycles.id"), nullable=True)
    desc = Column(String(160), default="")                      # خاک‌ورزی B1 — تراکتور استیل
    hours = Column(Float, default=0)
    rate_rial = Column(Integer, default=0)
    total_rial = Column(Integer, default=0)
    status = Column(String(16), default="صورتحساب نشده")        # صورتحساب نشده|پرداختنی|پرداخت شده

    party = relationship("Party")


class CustomerCase(Base):
    """پرونده مشتری — پیش‌فاکتور، سفارش، شکایت، مرجوعی، رضایت (فصل ۵ SRS)."""
    __tablename__ = "customercases"
    id = Column(Integer, primary_key=True)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    kind = Column(String(24), default="message")                # pre_invoice|order|complaint|return|satisfaction
    ref = Column(String(32), default="")
    subject = Column(String(160), default="")
    status = Column(String(16), default="open")                 # open|resolved
    created_at = Column(DateTime, default=datetime.utcnow)


class AssistantLog(Base):
    """ردپای دستیار — سؤال، پاسخ، استنادها؛ پاسخ عددی فقط از سرویس گزارش (AI-01)."""
    __tablename__ = "assistantlogs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    question = Column(String(300), default="")
    answer = Column(Text, default="")
    citations = Column(Text, default="[]")
    intent = Column(String(40), default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class IntegrationEvent(Base):
    """صف رویداد یکپارچه‌سازی — خروجی Outbox، ورودی Inbox با شناسه یکتا (فصل ۸ SRS)."""
    __tablename__ = "integrationevents"
    id = Column(Integer, primary_key=True)
    direction = Column(String(8), nullable=False)               # out|in
    service = Column(String(24), nullable=False)                # sso|logistics|clm|chain|market|gateway
    type = Column(String(48), nullable=False)                   # shipment.create|order.received...
    uid = Column(String(64), unique=True, nullable=False)       # خروجی: شناسه رویداد — ورودی: شناسه پیام برای ای‌دمپوтенسی
    payload = Column(Text, default="{}")
    status = Column(String(16), default="pending")              # out: pending|sent|failed — in: done|duplicate|error
    attempts = Column(Integer, default=0)
    last_error = Column(String(240), default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class CommandLog(Base):
    """ممیزی ویجت فرمان هوشمند — فرمان، پلان، نتیجه؛ اجرای اقدام فقط با مجوز و تأیید کاربر."""
    __tablename__ = "commandlogs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(80), default="")
    text = Column(String(300), default="")
    intent = Column(String(40), default="")
    params = Column(Text, default="{}")
    status = Column(String(16), default="parsed")               # parsed|executed|denied|failed|confirmed
    result = Column(String(300), default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class UserPermission(Base):
    """مجوز نقش‌محور با محدوده — نقش با مجوز یکی نیست (فصل ۱ SRS)."""
    __tablename__ = "userpermissions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    set_code = Column(String(24), nullable=False)               # provisioning|warehouse|sales|finance|hr
    scope_type = Column(String(16), default="farm")             # org|farm|plot|dossier|self
    scope_value = Column(String(80), default="")                # نام مزرعه یا کد قطعه
    UniqueConstraint("user_id", "set_code", "scope_type", "scope_value", name="uq_perm")
