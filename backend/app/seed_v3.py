"""دیتای عملیاتی نسخه ۳٫۰ — مکمل seed نسخه ۲٫۱ طبق SRS ۰٫۴.
همه اعداد با کد محاسبه می‌شوند و با دیتای نمایشی قبلی سازگارند (همان بچ‌ها، سفارش‌ها و دوره‌ها)."""
import json

from sqlalchemy.orm import Session

from .models import (Batch, Order, Period, Product, SystemLog, User)
from .models_v3 import (ChartAccount, Channel, ChannelListing, ContractRef,
                        CustomerCase, IntegrationEvent, InventoryState,
                        JournalEntry, JournalLine, MachineService,
                        MaterialItem, OpenItem, Organization, Party, PayrollRun,
                        PayrollSlip, ProductionCycle, PurchaseOrder,
                        PurchaseOrderLine, Settlement, Shipment, UserPermission)
from .services_v3 import event_uid


def seed_v3_if_empty(db: Session) -> bool:
    """مکمل داده نسخه ۳ — اگر جدول سازمان‌ها خالی است، یک‌بار بسازد."""
    if db.query(Organization).count() > 0:
        return False

    # ── سازمان و مزرعه‌ها ──
    org = Organization(name="زرین‌دشت کشاورزی", ledger_owner="self")
    db.add(org)
    db.flush()

    # ── کدینگ حساب نسخه‌دار (FIN-01) ──
    accounts = [
        ("101", "بانک", "asset"), ("110", "صندوق", "asset"), ("111", "دریافتنی از مشتریان", "asset"),
        ("133", "موجودی محصول", "asset"), ("120", "موجودی نهاده", "asset"),
        ("211", "پرداختنی به تأمین‌کنندگان", "liability"), ("212", "دستمزد پرداختنی", "liability"),
        ("301", "سرمایه", "equity"), ("401", "فروش محصول", "income"),
        ("511", "هزینه دستمزد تولید", "expense"), ("512", "هزینه پیمان و ماشین‌آلات", "expense"),
        ("513", "کارمزد کانال فروش", "expense"), ("521", "هزینه اجاره زمین", "expense"),
        ("531", "هزینه نهاده", "expense"),
    ]
    db.add_all([ChartAccount(code=c, name=n, kind=k) for c, n, k in accounts])
    db.flush()

    # ── طرف‌های تجاری (OPS-01) ──
    parties = {
        "PRT-11": Party(code="PRT-11", name="شرکت زمین‌های ساوه", kind="company",
                        roles="مالک زمین، موجر", phone="۰۲۱ ۳۳۴۴ ۵۵۶۶", rating=92),
        "PRT-12": Party(code="PRT-12", name="شرکت کیمیا نهاده", kind="company",
                        roles="تأمین‌کننده", phone="۰۲۱ ۸۸۷۷ ۶۶۵۵", rating=88),
        "PRT-13": Party(code="PRT-13", name="باربران ساوه", kind="company",
                        roles="حمل‌کننده", phone="۰۹۱۲ ۵۵۵ ۸۸۱۱", rating=76),
        "PRT-14": Party(code="PRT-14", name="خدمات تراکتور استیل", kind="person",
                        roles="پیمانکار", phone="۰۹۳۵ ۴۴۴ ۲۲۳۳", rating=84),
        "PRT-15": Party(code="PRT-15", name="پخش عمده میوه مرکزی", kind="company",
                        roles="خریدار عمده", phone="۰۳۱ ۳۳۲۲ ۱۱۰۰", rating=81),
    }
    db.add_all(parties.values())
    db.flush()

    # ── پرونده‌های تولید (مرکز سامانه) ──
    from .models import Plot
    plots = {p.code: p for p in db.query(Plot).all()}
    cycles = [
        ProductionCycle(code="CYC-1405-A3", plot_id=plots["A3"].id, season_code="1405-AUT",
                        crop="انار", status="برداشت", area_ha=plots["A3"].area_ha,
                        expected_ton=8, started_at="۱ مهر ۱۴۰۵"),
        ProductionCycle(code="CYC-1405-B1", plot_id=plots["B1"].id, season_code="1405-AUT",
                        crop="سیب", status="در جریان", area_ha=plots["B1"].area_ha,
                        expected_ton=6, started_at="۱۵ مهر ۱۴۰۵"),
        ProductionCycle(code="CYC-1405-C2", plot_id=plots["C2"].id, season_code="1405-AUT",
                        crop="زعفران", status="بسته", area_ha=plots["C2"].area_ha,
                        expected_ton=0.5, started_at="۱ مهر ۱۴۰۵"),
    ]
    db.add_all(cycles)
    db.flush()
    cyc = {c.code: c for c in cycles}

    # ── قراردادهای CLM — فقط نسخه معتبر (OPS-03) ──
    db.add_all([
        ContractRef(code="CL-1405-012", party_id=parties["PRT-11"].id, kind="اجاره زمین",
                    stage="آرشیو و اجرا", version=2, valid=True, effective_date="۱ مهر ۱۴۰۵",
                    renew_due="۱ مهر ۱۴۰۶", deposit_rial=50_000_000, installments=2,
                    annual_rent_rial=180_000_000, drift_note=""),
        ContractRef(code="CL-1405-019", party_id=parties["PRT-12"].id, kind="تأمین",
                    stage="تأیید", version=1, valid=True, effective_date="۱ آذر ۱۴۰۵",
                    renew_due="۱ آذر ۱۴۰۶", deposit_rial=10_000_000, installments=1,
                    annual_rent_rial=0, drift_note="قیمت نهاده در قرارداد منبع ۲٪ بالاتر از نرخ فعلی"),
    ])

    # ── نهاده‌ها ──
    mats = {
        "MAT-21": MaterialItem(code="MAT-21", name="کود فسفاته", category="نهاده", unit="کیلو"),
        "MAT-22": MaterialItem(code="MAT-22", name="کود نیتروژنه", category="نهاده", unit="کیلو"),
        "MAT-23": MaterialItem(code="MAT-23", name="ظرف بسته‌بندی ۵ کیلویی", category="بسته‌بندی",
                               unit="عدد", conv_factor=100, conv_unit="کارتن"),
        "MAT-24": MaterialItem(code="MAT-24", name="کارتن ۵ کیلویی", category="بسته‌بندی", unit="عدد"),
    }
    db.add_all(mats.values())
    db.flush()

    # ── خرید و تطبیق سه‌طرفه (OPS-04) ──
    po115 = PurchaseOrder(code="PO-115", party_id=parties["PRT-12"].id, cycle_id=cyc["CYC-1405-A3"].id,
                          status="دریافت کامل", invoice_no="F-8211", total_rial=0)
    po115.lines.append(PurchaseOrderLine(material_id=mats["MAT-21"].id, qty=2000, unit="کیلو",
                                         unit_price_rial=9_500, received_qty=2000))
    po115.total_rial = 2000 * 9_500
    po116 = PurchaseOrder(code="PO-116", party_id=parties["PRT-12"].id, cycle_id=cyc["CYC-1405-A3"].id,
                          status="دریافت جزئی", invoice_no="")
    po116.lines.append(PurchaseOrderLine(material_id=mats["MAT-24"].id, qty=3000, unit="عدد",
                                         unit_price_rial=15_000, received_qty=2000,
                                         mismatch_note="۵۰ عدد آسیب‌دیده در حمل — برای رسیدگی ثبت شد"))
    po116.total_rial = 3000 * 15_000
    db.add_all([po115, po116])
    db.flush()

    # ── پیمان ماشین‌آلات — جدا از حقوق کارکنان (PAY-06) ──
    svc = MachineService(code="SVC-31", party_id=parties["PRT-14"].id, cycle_id=cyc["CYC-1405-B1"].id,
                         desc="خاک‌ورزی قطعه B1 — تراکتور استیل", hours=8,
                         rate_rial=1_450_000, total_rial=8 * 1_450_000)
    db.add(svc)

    # ── وضعیت موجودی بچ‌ها (OPS-07) — هم‌سازگار با دیتای نسخه ۲٫۱ ──
    batches = {b.code: b for b in db.query(Batch).all()}
    states = [
        (batches["B-1405-017"], 2400.0, 120.0, 0.0, "۲۰ دی ۱۴۰۵"),
        (batches["B-1405-018"], 1100.0, 0.0, 100.0, "۱۵ دی ۱۴۰۵"),
        (batches["B-1405-021"], 800.0, 80.0, 0.0, "۳۰ دی ۱۴۰۵"),
        (batches["B-1405-009"], 4.2, 0.1, 0.0, "۲۰ اسفند ۱۴۰۵"),
    ]
    for b, phys, resv, quar, sell_by in states:
        db.add(InventoryState(batch_id=b.id, physical_kg=phys, reserved_kg=resv,
                              quarantine_kg=quar, sell_by=sell_by))
    db.flush()
    # موجودی محصول = آزاد قابل فروش از مرجع واحد
    for p in db.query(Product).all():
        if p.batch_id:
            st = db.query(InventoryState).filter(InventoryState.batch_id == p.batch_id).first()
            p.stock_kg = max(0.0, round(st.physical_kg - st.reserved_kg - st.quarantine_kg, 3))

    # ── محموله‌ها (OPS-08) ──
    orders = {o.code: o for o in db.query(Order).all()}
    db.add_all([
        Shipment(code="SH-067", order_id=orders["SO-222"].id, status="در حمل", qty_kg=4.6, proof=""),
        Shipment(code="SH-068", order_id=orders["SO-219"].id, status="تحویل شده", qty_kg=5, proof="رسید امضاشده"),
        Shipment(code="SH-069", order_id=orders["SO-212"].id, status="تحویل شده", qty_kg=12, proof="رسید امضاشده"),
        Shipment(code="SH-070", order_id=orders["MK-941"].id, status="آماده", qty_kg=35, proof=""),
    ])

    # ── کانال‌ها و انتشار — یک مرجع رزرو، کارمزد و مهلت مستقل (فصل ۵) ──
    channels = [
        Channel(code="shop", name="فروشگاه اختصاصی", kind="direct", commission_pct=0, reserve_ttl_hours=48),
        Channel(code="market", name="بازار خرد", kind="market", commission_pct=8, reserve_ttl_hours=24),
        Channel(code="b2b", name="عمده‌فروشی B2B", kind="b2b", commission_pct=3, reserve_ttl_hours=96),
        Channel(code="contract", name="فروش قراردادی", kind="contract", commission_pct=0, reserve_ttl_hours=0),
    ]
    db.add_all(channels)
    db.flush()
    ch = {c.code: c for c in channels}
    prods = {p.name.split(" — ")[0]: p for p in db.query(Product).all()}
    p_anar1 = db.query(Product).filter(Product.name.contains("درجه یک — ۵")).first()
    p_anar2 = db.query(Product).filter(Product.name.contains("درجه دو")).first()
    p_angur = db.query(Product).filter(Product.name.contains("انگور")).first()
    p_zaaf = db.query(Product).filter(Product.name.contains("زعفران")).first()
    db.add_all([
        ChannelListing(product_id=p_anar1.id, channel_id=ch["shop"].id, price_rial=1_480_000),
        ChannelListing(product_id=p_anar1.id, channel_id=ch["market"].id, price_rial=1_350_000),
        ChannelListing(product_id=p_anar2.id, channel_id=ch["shop"].id, price_rial=960_000),
        ChannelListing(product_id=p_angur.id, channel_id=ch["shop"].id, price_rial=720_000),
        ChannelListing(product_id=p_angur.id, channel_id=ch["b2b"].id, price_rial=650_000, quota_kg=200),
        ChannelListing(product_id=p_zaaf.id, channel_id=ch["shop"].id, price_rial=2_350_000),
    ])

    # ── دوره حقوق آبان — پرداخت‌شده، مستقل از دوره حسابداری (PAY-04) ──
    slips_spec = {"رضا کریمی": 180_000_000, "فاطمه نوری": 210_000_000, "مجید صابری": 175_000_000,
                  "حسن قاسمی": 190_000_000, "مریم عزیزی": 168_000_000}
    run = PayrollRun(code="PR-1405-08", period_code="PER-1405-08", status="paid",
                     rules_version=1, created_by="نیلوفر حسینی")
    db.add(run)
    db.flush()
    workers = {w.name: w for w in db.query(User).filter(User.role == "worker").all()}
    gross = ded_total = 0
    for name, amount in slips_spec.items():
        ins = int(amount * 0.07)
        tax = int(amount * 0.10) if amount > 100_000_000 else 0
        run.slips.append(PayrollSlip(worker_id=workers[name].id if name in workers else None,
                                     worker_name=name, gross_rial=amount,
                                     deductions_rial=ins + tax, net_rial=amount - ins - tax,
                                     status="paid",
                                     breakdown=json.dumps({"مزد": amount, "بیمه": ins, "مالیات": tax},
                                                          ensure_ascii=False)))
        gross += amount
        ded_total += ins + tax
    run.gross_rial = gross
    run.deductions_rial = ded_total
    run.net_rial = gross - ded_total
    db.flush()

    # ── اسناد دفتر کل دوطرفه — همه متوازن، با ای‌دمپوتنسی رویداد (FIN-01/02) ──
    je_specs = [
        # اجاره: قسط اول آذر — debit 521 / credit 211
        ("rent", "CL-1405-012", "q1", [
            ("521", 90_000_000, 0, {"farm": "زرین‌دشت", "plot_code": "A3"}),
            ("211", 0, 90_000_000, {"party_code": "PRT-11", "farm": "زرین‌دشت"}),
        ], "قسط اول اجاره A3 — به ارجاع CLM"),
        # خرید نهاده PO-115 پس از تطبیق — debit 531 / credit 211
        ("purchase", "PO-115", "", [
            ("531", po115.total_rial, 0, {"plot_code": "A3", "party_code": "PRT-12"}),
            ("211", 0, po115.total_rial, {"party_code": "PRT-12"}),
        ], "خرید کود فسفاته — تطبیق سه‌طرفه انجام شد"),
        # حقوق آبان پرداخت‌شده — debit 511 / credit 211 (کسور) / credit 101 (پرداخت)
        ("wage", "PR-1405-08", "seed", [
            ("511", gross, 0, {}),
            ("211", 0, ded_total, {}),
            ("101", 0, gross - ded_total, {}),
        ], "سند حقوق آبان — ۵ فیش پرداخت‌شده"),
        # فروش تحویل‌شده SO-212 — debit 111 / credit 401
        ("sale", "SO-212", "", [
            ("111", orders["SO-212"].total_rial, 0, {"channel": "shop"}),
            ("401", 0, orders["SO-212"].total_rial, {"channel": "shop"}),
        ], "تحقق فروش SO-212 — تحویل شده"),
        # تسویه SO-212 از درگاه — debit 101 / credit 111
        ("settlement", "STL-700", "", [
            ("101", orders["SO-212"].total_rial, 0, {"channel": "shop"}),
            ("111", 0, orders["SO-212"].total_rial, {"channel": "shop"}),
        ], "دریافت وجه SO-212 با استعلام درگاه"),
        # سرمایه افتتاحیه سازمان — پوشش جریان نقد حقوق پرداخت‌شده؛ ترازنامه را متوازن نگه می‌دارد
        ("equity_open", "OPEN-1", "", [
            ("101", 1_200_000_000, 0, {}),
            ("301", 0, 1_200_000_000, {}),
        ], "سرمایه اولیه سازمان — سند افتتاحیه"),
    ]
    for etype, eref, eextra, lines, memo in je_specs:
        db.flush()  # کد سند از شمارش واقعی بانک — pending ها هم دیده شوند
        seq = 100 + db.query(JournalEntry).count() + 1
        e = JournalEntry(code=f"JE-{seq}", event_type=etype, event_ref=eref,
                         event_uid=event_uid(etype, eref, eextra), period_code="PER-1405-09",
                         memo=memo, created_by="سیستم", posted_at=None)
        for acc, d, c, dims in lines:
            e.lines.append(JournalLine(account_code=acc, debit_rial=d, credit_rial=c, **dims))
        db.add(e)
    db.flush()

    # ── دریافتنی / پرداختنی باز + تسویه (FIN-03/04) ──
    ar219 = OpenItem(code="AR-401", kind="receivable", ref="SO-219", amount_rial=orders["SO-219"].total_rial)
    ar222 = OpenItem(code="AR-402", kind="receivable", ref="SO-222", amount_rial=orders["SO-222"].total_rial, due_date="سررسید ۳۰ روزه")
    ap115 = OpenItem(code="AP-401", kind="payable", party_id=parties["PRT-12"].id, ref="PO-115",
                     amount_rial=po115.total_rial)
    db.add_all([ar219, ar222, ap115])
    db.flush()
    stl = Settlement(code="STL-700", open_item_id=ar219.id, amount_rial=orders["SO-219"].total_rial,
                     method="gateway", status="matched", gateway_ref="PG-778812")
    db.add(stl)

    # ── پرونده مشتری (CRM) ──
    buyer = db.query(User).filter(User.role == "buyer").first()
    db.add(CustomerCase(buyer_id=buyer.id, kind="complaint", ref="SO-222",
                        subject="تأخیر در حمل سفارش — درخواست پیگیری", status="open"))

    # ── صف رویدادهای یکپارچه‌سازی — شفاف، بدون موفقیت جعلی (فصل ۸) ──
    db.add_all([
        IntegrationEvent(direction="out", service="logistics", type="shipment.create",
                         uid="evt-out-001-shipment-SH-070",
                         payload='{"shipment": "SH-070", "order": "MK-941"}',
                         status="failed", attempts=3,
                         last_error="سرویس لجستیک پاسخ نداد — پس از بازیابی همان درخواست دوباره نمی‌سازد"),
        IntegrationEvent(direction="out", service="market", type="catalog.publish",
                         uid="evt-out-002-catalog-anar",
                         payload='{"product": "انار درجه یک", "channel": "market"}', status="sent", attempts=1),
        IntegrationEvent(direction="in", service="logistics", type="shipment.status",
                         uid="evt-in-001-SH-067-status",
                         payload='{"shipment": "SH-067", "status": "in_transit"}', status="done", attempts=1),
    ])

    # ── مجوزها — نقش با مجوز یکی نیست (فصل ۱) ──
    sup = db.query(User).filter(User.username == "supervisor").first()
    prod = db.query(User).filter(User.username == "producer").first()
    acc = db.query(User).filter(User.username == "accountant").first()
    buyer_u = buyer
    db.add_all([
        UserPermission(user_id=sup.id, set_code="hr", scope_type="farm", scope_value="زرین‌دشت"),
        UserPermission(user_id=prod.id, set_code="provisioning", scope_type="farm", scope_value="زرین‌دشت"),
        UserPermission(user_id=prod.id, set_code="warehouse", scope_type="farm", scope_value="زرین‌دشت"),
        UserPermission(user_id=prod.id, set_code="sales", scope_type="farm", scope_value="زرین‌دشت"),
        UserPermission(user_id=acc.id, set_code="finance", scope_type="org", scope_value="زرین‌دشت کشاورزی"),
        UserPermission(user_id=buyer_u.id, set_code="sales", scope_type="self", scope_value=""),
    ])

    db.add(SystemLog(ts="۰۸:۳۰", username="سیستم", event="به‌روزرسانی داده عملیاتی نسخه ۳٫۰", ref="SRS-0.4"))
    db.commit()
    return True
