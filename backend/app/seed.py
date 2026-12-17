"""دیتای نمایشی بر اساس مدل SRS نسخه ۰٫۳ — فقط یک‌بار (وقتی جدول users خالی است)."""
from sqlalchemy.orm import Session

from .models import (Batch, HarvestPlan, IntegrationOutbox, IntegrationService,
                     Order, OrderItem, OptionalFieldProbe, Period, Plot,
                     Product, Reservation, SortRecord, SystemLog, Team, User,
                     Voucher, WorkLog, WorkOrder)
from .security import hash_password

DEMO_PASSWORD = "Keshtyar@1405"


def seed_if_empty(db: Session) -> bool:
    if db.query(User).count() > 0:
        return False

    pw = hash_password(DEMO_PASSWORD)

    # ── کاربران ۶ نقش + نیروهای اضافه ──
    users = {
        "admin":      User(username="admin", name="داریوش نظری", role="admin", phone="۰۹۱۲ ۱۰۰ ۲۰۳۰", password_hash=pw),
        "producer":   User(username="producer", name="مهدی رستمی", role="producer", phone="۰۹۱۲ ۳۴۵ ۶۷۸۹", password_hash=pw),
        "supervisor": User(username="supervisor", name="سارا محمدی", role="supervisor", phone="۰۹۳۵ ۲۲۴ ۸۸۱۱", password_hash=pw),
        "worker":     User(username="worker", name="رضا کریمی", role="worker", phone="۰۹۳۸ ۷۷۴ ۵۵۲۲", password_hash=pw),
        "accountant": User(username="accountant", name="نیلوفر حسینی", role="accountant", phone="۰۹۱۳ ۵۵۵ ۸۸۴۴", password_hash=pw),
        "buyer":      User(username="buyer", name="علی احمدی", role="buyer", phone="۰۹۱۹ ۸۸۸ ۳۳۱۱", password_hash=pw),
        "worker2":    User(username="worker2", name="فاطمه نوری", role="worker", phone="۰۹۳۹ ۱۱۲ ۴۴۳۳", password_hash=pw),
        "worker3":    User(username="worker3", name="مجید صابری", role="worker", phone="۰۹۳۰ ۵۵۶ ۷۷۸۸", password_hash=pw),
        "worker4":    User(username="worker4", name="حسن قاسمی", role="worker", phone="۰۹۳۷ ۲۲۱ ۹۹۵۵", password_hash=pw),
        "worker5":    User(username="worker5", name="مریم عزیزی", role="worker", phone="۰۹۳۶ ۸۸۳ ۱۱۷۷", password_hash=pw),
    }
    db.add_all(users.values())
    db.flush()  # تخصیص شناسه‌ها قبل از ارجاع

    # ── قطعه‌ها ──
    plots = {
        "A3": Plot(code="A3", title="انار ساوه", farm="زرین‌دشت", area_ha=2.4, status="برداشت", progress=85),
        "B1": Plot(code="B1", title="سیب قرمز", farm="گل‌باران", area_ha=1.8, status="گلدهی", progress=45),
        "C2": Plot(code="C2", title="زعفران", farm="سبزدشت", area_ha=0.9, status="آماده برداشت", progress=90),
        "D1": Plot(code="D1", title="انگور عسکری", farm="بهارستان", area_ha=1.5, status="برداشت", progress=70),
    }
    db.add_all(plots.values())
    db.flush()

    # ── دستور کارها ──
    wo_status = {"WO-041": "pending", "WO-040": "pending", "WO-038": "running", "WO-036": "done", "WO-035": "done"}
    wos = [
        WorkOrder(code="WO-041", op_type="برداشت انار — مرحله ۳", plot_id=plots["A3"].id, date_jalali="۲۶ آذر", crew="۶ نفر", status=wo_status["WO-041"], created_by_id=users["producer"].id),
        WorkOrder(code="WO-040", op_type="سم‌پاشی پیشگیرانه", plot_id=plots["B1"].id, date_jalali="۲۸ آذر", crew="۳ نفر", status=wo_status["WO-040"], created_by_id=users["producer"].id),
        WorkOrder(code="WO-038", op_type="برداشت انگور", plot_id=plots["D1"].id, date_jalali="۲۳ آذر", crew="۸ نفر", status=wo_status["WO-038"], created_by_id=users["producer"].id),
        WorkOrder(code="WO-036", op_type="آبیاری قطره‌ای — دور ۵", plot_id=plots["C2"].id, date_jalali="۲۲ آذر", crew="۲ نفر", status=wo_status["WO-036"], created_by_id=users["producer"].id),
        WorkOrder(code="WO-035", op_type="سورت و درجه‌بندی", plot_id=plots["A3"].id, date_jalali="۲۱ آذر", crew="۴ نفر", status=wo_status["WO-035"], created_by_id=users["producer"].id),
    ]
    db.add_all(wos)

    # ── کارکردها ──
    logs = [
        WorkLog(worker_id=users["worker"].id, kind="daily", activity="برداشت A3", amount="۱ روز", rate_rial=950_000, total_rial=950_000, status="pending", date_jalali="۲۴ آذر", note="ردیف ۴"),
        WorkLog(worker_id=users["worker"].id, kind="daily", activity="برداشت A3", amount="۱ روز", rate_rial=950_000, total_rial=950_000, status="approved", date_jalali="۲۳ آذر"),
        WorkLog(worker_id=users["worker"].id, kind="piece", activity="بسته‌بندی (مقداری)", amount="۸۰ بسته", rate_rial=9_000, total_rial=720_000, status="approved", date_jalali="۲۲ آذر"),
        WorkLog(worker_id=users["worker"].id, kind="daily", activity="برداشت D1", amount="۱ روز", rate_rial=950_000, total_rial=950_000, status="approved", date_jalali="۲۱ آذر"),
        WorkLog(worker_id=users["worker2"].id, kind="piece", activity="سورت درجه‌بندی", amount="۱۲۰ کیلو", rate_rial=18_000, total_rial=2_160_000, status="pending", date_jalali="۲۴ آذر"),
        WorkLog(worker_name="پیمان تراکتور (استیل)", kind="machine", activity="خاک‌ورزی B1", amount="۸ ساعت", rate_rial=1_450_000, total_rial=11_600_000, status="approved", date_jalali="۲۰ آذر"),
        WorkLog(worker_id=users["worker3"].id, kind="daily", activity="آبیاری C2", amount="۱ روز", rate_rial=950_000, total_rial=950_000, status="approved", date_jalali="۲۲ آذر"),
        WorkLog(worker_id=users["worker4"].id, kind="daily", activity="برداشت D1", amount="۱ روز", rate_rial=950_000, total_rial=950_000, status="pending", date_jalali="۲۴ آذر"),
        WorkLog(worker_id=users["worker5"].id, kind="piece", activity="بسته‌بندی", amount="۹۰ بسته", rate_rial=9_000, total_rial=810_000, status="pending", date_jalali="۲۴ آذر"),
    ]
    db.add_all(logs)

    # ── بچ‌ها و محصولات ──
    batches = {
        "B-1405-017": Batch(code="B-1405-017", product="انار ساوه", plot_id=plots["A3"].id, grade="درجه یک", weight_kg=2400, status="رزرو شده", harvest_date="۱۸ آذر"),
        "B-1405-018": Batch(code="B-1405-018", product="انار ساوه", plot_id=plots["A3"].id, grade="درجه دو", weight_kg=1100, status="آزاد", harvest_date="۱۸ آذر"),
        "B-1405-021": Batch(code="B-1405-021", product="انگور عسکری", plot_id=plots["D1"].id, grade="درجه یک", weight_kg=800, status="رزرو شده", harvest_date="۲۳ آذر"),
        "B-1405-009": Batch(code="B-1405-009", product="زعفران دسته اول", plot_id=plots["C2"].id, grade="ویژه", weight_kg=4.2, status="آزاد", harvest_date="۱۰ آبان"),
    }
    db.add_all(batches.values())
    db.flush()

    products = [
        Product(name="انار درجه یک — ۵ کیلویی", emoji="🍎", batch_id=batches["B-1405-017"].id, price_rial=1_480_000, stock_kg=2400),
        Product(name="انگور عسکری — ۳ کیلویی", emoji="🍇", batch_id=batches["B-1405-021"].id, price_rial=720_000, stock_kg=800),
        Product(name="زعفران دسته اول — ۴٫۶ گرمی", emoji="🌿", batch_id=batches["B-1405-009"].id, price_rial=2_350_000, stock_kg=4.2),
        Product(name="انار درجه دو — ۱۰ کیلویی", emoji="🍎", batch_id=batches["B-1405-018"].id, price_rial=960_000, stock_kg=1100),
    ]
    db.add_all(products)
    db.flush()

    # ── سفارش‌ها ──
    so219 = Order(code="SO-219", buyer_id=users["buyer"].id, channel="shop", total_rial=1_480_000, status="delivered")
    so219.items.append(OrderItem(product_id=products[0].id, qty=1, price_rial=1_480_000))
    so222 = Order(code="SO-222", buyer_id=users["buyer"].id, channel="shop", total_rial=4_700_000, status="shipping")
    so222.items.append(OrderItem(product_id=products[2].id, qty=2, price_rial=2_350_000))
    so212 = Order(code="SO-212", buyer_id=users["buyer"].id, channel="shop", total_rial=2_880_000, status="delivered")
    so212.items.append(OrderItem(product_id=products[1].id, qty=4, price_rial=720_000))
    mk941 = Order(code="MK-941", buyer_id=users["buyer"].id, channel="market", total_rial=5_040_000, status="shipping")
    mk941.items.append(OrderItem(product_id=products[0].id, qty=7, price_rial=720_000))
    db.add_all([so219, so222, so212, mk941])

    db.add_all([
        Reservation(code="RSV-088", buyer_id=users["buyer"].id, product_id=products[0].id, qty_kg=5, hours_left=0, status="converted"),
        Reservation(code="RSV-091", buyer_id=users["buyer"].id, product_id=products[2].id, qty_kg=0.1, hours_left=44, status="active"),
        Reservation(code="RSV-083", buyer_id=users["buyer"].id, product_id=products[1].id, qty_kg=3, hours_left=0, status="expired", resolved=True),
    ])

    # ── دوره‌های مالی و اسناد ──
    db.add_all([
        Period(code="PER-1405-09", name="آذر", item_count=52, pending_count=18, total_wage_rial=864_500_000, locked=False),
        Period(code="PER-1405-08", name="آبان", item_count=61, pending_count=0, total_wage_rial=923_000_000, locked=False),
        Period(code="PER-1405-07", name="مهر", item_count=58, pending_count=0, total_wage_rial=888_200_000, locked=True),
        Period(code="PER-1405-06", name="شهریور", item_count=49, pending_count=0, total_wage_rial=790_400_000, locked=True),
    ])
    db.add_all([
        Voucher(code="VC-084", kind="adjust", desc="اصلاح نرخ سورت قطعه A3", amount_rial=12_500_000, period_code="PER-1405-09", created_by_id=users["accountant"].id),
        Voucher(code="VC-083", kind="wage", desc="پرداخت دوره آبان", amount_rial=923_000_000, period_code="PER-1405-08", created_by_id=users["accountant"].id),
        Voucher(code="VC-081", kind="contract", desc="صورتحساب تراکتور مهر", amount_rial=174_000_000, period_code="PER-1405-07", created_by_id=users["accountant"].id),
    ])

    # ── تیم‌ها و برنامه برداشت ──
    db.add_all([
        Team(name="تیم الف", plot_id=plots["A3"].id, members=6, needed=8, created_by_id=users["supervisor"].id),
        Team(name="تیم ب", plot_id=plots["C2"].id, members=3, needed=8, created_by_id=users["supervisor"].id),
        Team(name="تیم ج", plot_id=plots["D1"].id, members=6, needed=6, created_by_id=users["supervisor"].id),
    ])
    db.add_all([
        HarvestPlan(day_jalali="شنبه ۲۷ آذر", plot_id=plots["A3"].id, target_ton=8, crew_count=6, hours="۰۶–۱۴", status="running"),
        HarvestPlan(day_jalali="یک‌شنبه ۲۸ آذر", plot_id=plots["A3"].id, target_ton=10, crew_count=8, hours="۰۶–۱۴", status="pending"),
        HarvestPlan(day_jalali="دوشنبه ۲۹ آذر", plot_id=plots["C2"].id, target_ton=0.5, crew_count=3, hours="۰۵–۱۱", status="pending"),
        HarvestPlan(day_jalali="سه‌شنبه ۳۰ آذر", plot_id=plots["D1"].id, target_ton=7, crew_count=6, hours="۰۶–۱۳", status="pending"),
    ])

    # ── سورت‌ها ──
    db.add_all([
        SortRecord(batch_id=batches["B-1405-017"].id, grade="درجه یک", weight_kg=2400, packaging="PK-033"),
        SortRecord(batch_id=batches["B-1405-018"].id, grade="درجه دو", weight_kg=1100, packaging="PK-034"),
        SortRecord(batch_id=batches["B-1405-021"].id, grade="درجه یک", weight_kg=800, packaging="PK-036"),
    ])

    # ── یکپارچه‌سازی و صف خروجی ──
    db.add_all([
        IntegrationService(name="SSO سازمانی", kind="OAuth2", retries=5, status="connected", last_sync="۲ دقیقه پیش", endpoint="https://sso.example.ir/oauth2"),
        IntegrationService(name="CLM قراردادها", kind="REST / Webhook", retries=5, status="connected", last_sync="۱۴ دقیقه پیش", endpoint="https://clm.example.ir/api/v2"),
        IntegrationService(name="لجستیک و حمل", kind="REST", retries=3, status="connected", last_sync="۳۸ دقیقه پیش", endpoint="https://log.example.ir/api"),
        IntegrationService(name="موجودی و انبار", kind="REST / صف", retries=5, status="connected", last_sync="۱ ساعت پیش", endpoint="https://inv.example.ir/api"),
    ])
    db.add_all([
        IntegrationOutbox(message="تغییر وضعیت سفارش SO-222", destination="موجودی و انبار", attempts=1, status="sent"),
        IntegrationOutbox(message="تحویل محموله SH-067", destination="لجستیک", attempts=1, status="sent"),
        IntegrationOutbox(message="سند اجاره CL-1405-012", destination="CLM", attempts=3, status="sent"),
    ])

    # ── لاگ سیستم ──
    db.add_all([
        SystemLog(ts="۰۹:۴۱", username="سارا محمدی", event="تأیید کارکرد ۶ نیرو", ref="WO-041"),
        SystemLog(ts="۰۹:۱۸", username="علی احمدی", event="مشاهده رهگیری بچ", ref="B-1405-017"),
        SystemLog(ts="۰۹:۰۲", username="نیلوفر حسینی", event="قفل دوره آبان", ref="PER-1405-08"),
        SystemLog(ts="۰۸:۴۲", username="سیستم", event="همگام‌سازی موجودی", ref="MSG-5212", status="ارسال‌شده"),
        SystemLog(ts="۰۸:۳۰", username="رضا کریمی", event="ثبت کارکرد روزانه", ref="WL-1883", status="در انتظار تأیید"),
        SystemLog(ts="۰۷:۵۵", username="مهدی رستمی", event="ثبت دستور کار", ref="WO-043"),
    ])

    # ── پایش فیلدهای اختیاری (FR-19) ──
    db.add_all([
        OptionalFieldProbe(form="فرم ثبت کارکرد", field="توضیح", shown_pct=42),
        OptionalFieldProbe(form="فرم برداشت", field="یادداشت کیفیت", shown_pct=28),
        OptionalFieldProbe(form="فرم فروشگاه", field="کد تخفیف", shown_pct=12),
    ])

    db.commit()
    return True
