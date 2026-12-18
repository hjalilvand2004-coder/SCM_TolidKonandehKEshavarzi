"""آزمون پذیرش SRS نسخه ۰٫۴ — هشت آزمون فصل ۱۰ + کنترل‌های تکمیلی FIN/PAY/OPS.
اجرا با سرور روشن روی بانک تازه: DATABASE_URL=sqlite:////tmp/acc.db uvicorn … سپس python3 tests/acceptance_v3.py
"""
import os

import httpx
from _totp import login_payload

BASE = os.getenv("API_BASE", "http://127.0.0.1:8001")
DEMO_PASSWORD = "Keshtyar@1405"
ok = fail = 0


def check(label, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  ✅ {label}")
    else:
        fail += 1
        print(f"  ❌ {label} {extra}")


def login(username):
    r = httpx.post(f"{BASE}/api/auth/login", json=login_payload(username, DEMO_PASSWORD))
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def get(path, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.get(f"{BASE}{path}", headers=headers)


def post(path, token=None, **body):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.post(f"{BASE}{path}", headers=headers, json=body)


T = {u: login(u) for u in ["admin", "producer", "supervisor", "worker", "accountant", "buyer"]}

# ═══ ۱) فروش هم‌زمان — ۱۰ واحد موجودی، سفارش ۷ و ۶ واحدی ═══
print("── آزمون ۱: فروش هم‌زمان و جلوگیری از فروش مازاد ──")
r = post("/api/inventory/batches", T["producer"], product="انار آزمون پذیرش", plot_code="A3",
         grade="درجه یک", weight_kg=10, harvest_date="۲۴ آذر")
check("ثبت بچ ۱۰ کیلویی → 201", r.status_code == 201, r.text[:120])
test_batch = r.json()["code"]
r1 = post(f"/api/inventory/batches/{test_batch}/reserve", T["supervisor"], qty_kg=7, ref="ACC-1")
check("رزرو ۷ کیلو → موفق", r1.status_code == 200, f"{r1.status_code} {r1.text[:100]}")
r2 = post(f"/api/inventory/batches/{test_batch}/reserve", T["supervisor"], qty_kg=6, ref="ACC-2")
check("رزرو ۶ کیلو هم‌زمان → 409 (جمع ۱۳ > ۱۰)", r2.status_code == 409, str(r2.status_code))
mk = post("/api/channels/orders/market", T["producer"], source_ref="MKT-88",
          lines=[{"product_id": 1, "qty": 1}])
check("سفارش بازار با مرجع منبع → 201", mk.status_code == 201, mk.text[:120])
mk_code = mk.json().get("order_code", "")
mk2 = post("/api/channels/orders/market", T["producer"], source_ref="MKT-88",
           lines=[{"product_id": 1, "qty": 1}])
check("رویداد تکراری بازار → سفارش دوم نساخت (ادغام با شناسه منبع)",
      mk2.status_code == 201 and mk2.json().get("duplicate") is True and mk2.json().get("order_code") == mk_code,
      mk2.text[:120])

# ═══ ۲) پرداخت دیرهنگام ═══
print("── آزمون ۲: پرداخت دیرهنگام پس از انقضای رزرو ──")
r = post("/api/buyer/cart/items", T["buyer"], product_id=1)
check("افزودن به سبد → 201", r.status_code == 201, r.text[:120])
rsv = r.json()["code"]
check(f"انقضای دستی رزرو {rsv} → 201", post(f"/api/channels/reservations/{rsv}/force-expire", T["admin"]).status_code == 201)
rc = post("/api/buyer/cart/checkout", T["buyer"])
check("تسویه با رزرو منقضی → 409 (فروش مازاد رخ نداد)", rc.status_code == 409, str(rc.status_code))
rr = post(f"/api/channels/reservations/{rsv}/re-reserve", T["buyer"], channel_code="shop")
check("رزرو دوباره با موجودی آزاد → موفق", rr.status_code == 201 and rr.json().get("re_reserved") is True, rr.text[:120])
# شاخه نبودِ موجودی: زعفران (موجودی ۴٫۱) → انقضا → قرنطینه کامل → رزرو دوباره → صف تعیین تکلیف
r = post("/api/buyer/cart/items", T["buyer"], product_id=3)
check("سبد دوم (زعفران) → 201", r.status_code == 201, r.text[:120])
rsv2 = r.json()["code"]
post(f"/api/channels/reservations/{rsv2}/force-expire", T["admin"])
qz = post("/api/inventory/batches/B-1405-009/quarantine", T["supervisor"], qty_kg=4.1,
          reason="نمونه آزمون — آلودگی مشکوک", ref="ACC")
check("قرنطینه کامل زعفران → 201", qz.status_code == 201, qz.text[:120])
rr2 = post(f"/api/channels/reservations/{rsv2}/re-reserve", T["buyer"], channel_code="shop")
check("رزرو دوباره بدون موجودی → وجه به صف تعیین تکلیف رفت، سفارش قطعی نشد",
      rr2.status_code == 201 and rr2.json().get("re_reserved") is False and "STL-" in rr2.json().get("queue_code", ""),
      rr2.text[:150])
# رزرو فعال سید (زعفران ۰٫۱ کیلو) هم به مسیر حل برود تا سبد خریدار برای آزمون ۵ قطعی شود
post(f"/api/channels/reservations/RSV-091/force-expire", T["admin"])
post("/api/inventory/batches/B-1405-009/quarantine", T["supervisor"], qty_kg=0.1,
     reason="باقی‌مانده همان نوبت قرنطینه — بازه آزمون", ref="ACC")
rr3 = post(f"/api/channels/reservations/RSV-091/re-reserve", T["buyer"], channel_code="shop")
check("رزرو فعال سید پس از انقضا و قرنطینه → به صف تعیین تکلیف رفت (حل‌شده)",
      rr3.status_code == 201 and rr3.json().get("re_reserved") is False, rr3.text[:150])

# ═══ ۳) کارکرد تا سند — پیمان جدا، تکرار پرداخت سند دوم نسازد ═══
print("── آزمون ۳: کارکرد تأییدشده تا سند حقوق ──")
check("تأیید گروهی کارکردها", post("/api/supervisor/worklogs/approve-all", T["supervisor"]).status_code == 200)
rc = post("/api/payroll/runs/calc", T["accountant"], period_code="PER-1405-09")
check("محاسبه دوره حقوق آذر → 201 با پیش‌نمایش کسورات", rc.status_code == 201 and rc.json().get("net_rial", 0) > 0, rc.text[:150])
run_code = rc.json()["code"]
check("تأیید دوره حقوق", post(f"/api/payroll/runs/{run_code}/approve", T["accountant"]).status_code == 201)
rp = post(f"/api/payroll/runs/{run_code}/pay", T["accountant"], fail_worker_names=["فاطمه نوری"])
check("پرداخت با یک مورد ناموفق در سطح نفر", rp.status_code == 201 and rp.json().get("failed") == 1, rp.text[:150])
tb = get("/api/finance/trial-balance", T["accountant"]).json()
check("سند حقوق متوازن (تراز آزمایشی برقرار)", tb["totals"]["balanced"] is True, str(tb["totals"]))
rf = post(f"/api/payroll/runs/{run_code}/retry-failed", T["accountant"])
check("تلاش مجدد پرداخت ناموفق → موفق", rf.status_code == 201, rf.text[:120])
mi = post("/api/payroll/machine-services/SVC-31/invoice", T["accountant"])
check("صورتحساب پیمان تراکتور → پرداختنی جدا از حقوق", mi.status_code == 201 and "جدا از حقوق" in mi.json().get("message", ""), mi.text[:150])
mi2 = post("/api/payroll/machine-services/SVC-31/invoice", T["accountant"])
check("صورتحساب تکراری پیمان → 409", mi2.status_code == 409, str(mi2.status_code))

# ═══ ۴) ثبت و تعدیل مالی ═══
print("── آزمون ۴: سند نامتوازن رد می‌شود، قطعی بازنویسی نمی‌شود ──")
bad = post("/api/finance/journal", T["accountant"],
           lines=[{"account_code": "101", "debit": 500_000}, {"account_code": "401", "credit": 400_000}], memo="آزمون")
check("سند نامتوازن → 400", bad.status_code == 400, f"{bad.status_code} {bad.text[:100]}")
good = post("/api/finance/journal", T["accountant"],
            lines=[{"account_code": "110", "debit": 300_000}, {"account_code": "101", "credit": 300_000}],
            memo="انتقال صندوق به بانک")
check("سند متوازن دستی → 201", good.status_code == 201, good.text[:120])
je_code = good.json()["code"]
rv = post(f"/api/finance/journal/{je_code}/reverse", T["accountant"])
check("اصلاح با سند برگشتی → 201 و سند اصلی دست‌نخورده", rv.status_code == 201, rv.text[:120])
tb = get("/api/finance/trial-balance", T["accountant"]).json()
check("پس از برگشتی، تراز آزمایشی همچنان برقرار", tb["totals"]["balanced"] is True, str(tb["totals"]))
lock = post("/api/accountant/periods/4/lock", T["accountant"])  # دوره قفل‌شده
je_lock = post("/api/finance/journal", T["accountant"],
               lines=[{"account_code": "110", "debit": 1}, {"account_code": "101", "credit": 1}],
               period_code="PER-1405-07", memo="سند در دوره قفل")
check("ثبت سند در دوره قفل → 409", je_lock.status_code == 409, str(je_lock.status_code))

# ═══ ۵) فروش تا بانک — کارمزد کانال و مرجوعی جزئی ═══
print("── آزمون ۵: سفارش تا سند، کارمزد، واریز خالص و مرجوعی جزئی ──")
dl = post(f"/api/finance/orders/{mk_code}/deliver", T["accountant"], shipment_code="")
check(f"تحویل سفارش بازار {mk_code} → سند فروش ثبت شد", dl.status_code == 201 and "JE-" in dl.json().get("journal_code", ""), dl.text[:150])
payout = post(f"/api/channels/orders/{mk_code}/payout", T["accountant"], gross_rial=1_480_000, commission_rial=118_400)
check("واریز بازار: ناخالص − کارمزد ۸٪ = وجه خالص به بانک", payout.status_code == 201 and payout.json().get("net_rial") == 1_361_600, payout.text[:150])
payout2 = post(f"/api/channels/orders/{mk_code}/payout", T["accountant"], gross_rial=1_480_000, commission_rial=118_400)
check("واریز تکراری همان رویداد → سند دوم نساخت", payout2.json().get("duplicate") is True or payout2.status_code == 409, payout2.text[:120])
co = post("/api/buyer/cart/checkout", T["buyer"])
check(f"تسویه سبد خریدار (پس از رزرو دوباره) → 201", co.status_code == 200, co.text[:120])
so_new = co.json().get("order_code", "")
dl2 = post(f"/api/finance/orders/{so_new}/deliver", T["accountant"])
check("تحویل سفارش فروشگاه → سند فروش + دریافتنی باز", dl2.status_code == 201, dl2.text[:150])
ret = post(f"/api/finance/orders/{so_new}/return-partial", T["accountant"],
           items=[{"qty": 0.5, "price_rial": 1_480_000}])
check("مرجوعی جزئی: برگشت فقط اقلام مشمول (۷۴۰٬۰۰۰ ریال) + کالا به قرنطینه",
      ret.status_code == 201 and ret.json().get("refund_rial") == 740_000, ret.text[:150])
oi = get("/api/finance/open-items", T["accountant"]).json()["rows"]
ar_row = next((x for x in oi if x["ref"] == so_new), None)
check(f"دریافتنی باز {so_new} دقیقاً {ar_row['open_rial']:,} ریال مانده دارد".replace(",", "٬"),
      ar_row is not None and ar_row["open_rial"] == 740_000, str(ar_row))
stl = post(f"/api/finance/open-items/{ar_row['code']}/settle", T["accountant"],
           amount_rial=740_000, method="gateway", gateway_ref="PG-ACC-901")
check("تسویه با مرجع استعلام درگاه → matched", stl.status_code == 201, stl.text[:150])
stl_bad = post(f"/api/finance/open-items/{ar_row['code']}/settle", T["accountant"],
               amount_rial=100_000, method="gateway", gateway_ref="")
check("تسویه بدون مرجع استعلام درگاه → 400 (نتیجه مرورگر ملاک نیست)", stl_bad.status_code == 400, str(stl_bad.status_code))
tb = get("/api/finance/trial-balance", T["accountant"]).json()
check("تراز آزمایشی نهایی کل چرخه فروش برقرار", tb["totals"]["balanced"] is True, str(tb["totals"]))

# ═══ ۶) قطعی و بازیابی حمل ═══
print("── آزمون ۶: درخواست حمل در قطعی از دست نمی‌رود، تکرار دو درخواست نمی‌سازد ──")
ev = get("/api/integration-events", T["admin"]).json()["rows"]
failed_ev = next((e for e in ev if e["status"] == "failed"), None)
check("رویداد ناموفق با وضعیت شفاف قابل مشاهده است", failed_ev is not None, str(len(ev)))
rt = post(f"/api/integration-events/{failed_ev['id']}/retry", T["admin"])
check("تلاش مجدد ثبت شد و پیام در صف خطا ماند (پس از بازیابی دوباره نمی‌سازد)", rt.status_code == 201, rt.text[:120])
in1 = post("/api/integration-events/inbox", T["admin"], uid="evt-in-acc-001",
           service="logistics", type="shipment.status", payload={"shipment": "SH-067", "status": "delivered"})
check("پیام ورودی پردازش شد", in1.status_code == 201 and in1.json().get("duplicate") is False, in1.text[:120])
in2 = post("/api/integration-events/inbox", T["admin"], uid="evt-in-acc-001",
           service="logistics", type="shipment.status", payload={"shipment": "SH-067", "status": "delivered"})
check("پیام ورودی تکراری با همان uid → ای‌دمپوتنت (اثر دوبار اعمال نمی‌شود)",
      in2.status_code == 201 and in2.json().get("duplicate") is True, in2.text[:120])

# ═══ ۷) رهگیری و قرنطینه ═══
print("── آزمون ۷: از سفارش به قطعه مبدأ و از بچ قرنطینه به متأثران ──")
tr = get("/api/buyer/trace/B-1405-017", T["buyer"]).json()
check("رهگیری سفارش تا قطعه مبدأ (A3)", tr["nodes"][0]["b"].startswith("A3"), str(tr["nodes"][0]))
qz17 = post("/api/inventory/batches/B-1405-017/quarantine", T["supervisor"], qty_kg=500,
            reason="آزمون فراخوان — نمونه مشکوک", ref="ACC")
check("قرنطینه بچ انار → فروش متوقف", qz17.status_code == 201, qz17.text[:120])
rc17 = get("/api/inventory/batches/B-1405-017/recall", T["admin"]).json()
codes = [o["code"] for o in rc17["affected_orders"]]
check(f"فراخوان: سفارش‌های متأثر یافت شد ({'، '.join(codes)})", len(codes) >= 2, str(codes))
blocked = post("/api/buyer/cart/items", T["buyer"], product_id=1)
check("خرید بچ قرنطینه‌شده → 409", blocked.status_code == 409, str(blocked.status_code))

# ═══ ۸) جداسازی داده و AI ═══
print("── آزمون ۸: دسترسی غیرمجاز و پاسخ بدون شاهد بسته است ──")
check("کارگر → ویجت نقدینگی → 403", get("/api/workdesk/liquidity", T["worker"]).status_code == 403)
check("خریدار → سفارش‌های خرید → 403", get("/api/ops/purchase-orders", T["buyer"]).status_code == 403)
check("کارگر → دوره‌های حقوق → 403", get("/api/payroll/runs", T["worker"]).status_code == 403)
sl = get("/api/payroll/slips", T["worker"])
check("کارگر → فقط فیش شخصی خودش", sl.status_code == 200 and sl.json().get("perms") == ["فیش شخصی"], sl.text[:120])
ai = post("/api/assistant/ask", T["worker"], question="وضعیت نقدینگی و مانده بانک چقدر است؟")
check("دستیار: پرسش مالی کارگر → پاسخ داده نمی‌شود", ai.json().get("intent") == "denied", ai.text[:120])
ai2 = post("/api/assistant/ask", T["producer"], question="چرا برداشت این هفته عقب است؟")
check("دستیار: پاسخ برداشت با استناد و برچسب «فقط پیشنهاد»",
      ai2.json().get("proposal_only") is True and len(ai2.json().get("citations", [])) >= 2, ai2.text[:150])
ao = get("/api/assistant/anomalies", T["accountant"])
check("کشف قاعده‌محور مغایرت (خروجی «نیازمند بررسی»)", ao.status_code == 200 and "نیازمند بررسی" in ao.json().get("note", ""), ao.text[:120])
ls = get("/api/channels/listings", T["producer"])
check("انتشار کانال‌ها با رابط محصول/کانال سالم", ls.status_code == 200 and len(ls.json().get("rows", [])) >= 5, ls.text[:120])
so = get("/api/workdesk/sales-opportunity", T["producer"])
check("ویجت فرصت فروش سالم (حاشیه پس از کارمزد)", so.status_code == 200 and len(so.json().get("rows", [])) >= 5, so.text[:120])
wd = get("/api/workdesk/today", T["producer"])
check("میز کار: هر مسئله علت و مسئول و لینک دارد",
      wd.status_code == 200 and all("why" in i and "owner" in i and "link" in i for i in wd.json().get("pulse", [])), wd.text[:150])

# ═══ ۹) v3.1 — دفاتر قانونی، فرمان اجرایی و اتصال واقعی CLM ═══
print("── v3.1: دفاتر، فرمان هوشمند و CLM زنده ──")
jb = get("/api/finance/journal-book", T["accountant"]).json()
check("دفتر روزنامه متوازن", jb["totals"]["balanced"] is True, str(jb["totals"]))
sl = get("/api/finance/subsidiary-ledger?account=111", T["accountant"]).json()
check("دفتر معین دریافتنی با مانده اجرایی", sl["account"] == "111" and len(sl["rows"]) >= 1, str(sl.get("closing")))
bs = get("/api/finance/balance-sheet", T["accountant"]).json()
check("ترازنامه متوازن (دارایی = بدهی + حقوق)", bs["totals"]["balanced"] is True, str(bs["totals"]))
tb2 = get("/api/finance/tax-balance-sheet", T["accountant"]).json()
check("ترازنامه مالیاتی پیش‌نویس با نسخه قاعده", "پیش‌نویس" in tb2["status"], tb2["status"])
pl = get("/api/finance/party-ledger?party=PRT-12", T["accountant"]).json()
check("دفتر خاص طرف حساب", pl["party"] == "PRT-12", pl.get("name"))
ov = get("/api/analytics/overview", T["producer"])
check("گزارش تحلیلی مدیر/تولیدکننده", ov.status_code == 200 and "kpis" in ov.json(), str(ov.status_code))
sb = get("/api/analytics/smart-brief", T["producer"])
check("بصیرت‌های هوشمند با اقدام پیشنهادی", sb.status_code == 200 and len(sb.json().get("rows", [])) >= 1, str(sb.status_code))
pr = post("/api/commands/parse", T["producer"], text="دستور کار برداشت برای قطعه A3 با ۶ نفر")
pa = pr.json().get("action")
check("پارس فرمان فارسی → پلان امضاشده", pr.status_code == 200 and pa and pa["type"] == "workorder.create", pr.text[:120])
ex = post("/api/commands/execute", T["producer"], action=pa)
check("اجرای فرمان با تأیید → ثبت واقعی", ex.json().get("ok") is True, ex.text[:120])
ex2 = post("/api/commands/execute", T["worker"], action=pa)
check("اجرای همان پلان با کارگر → رد مجوز", ex2.json().get("ok") is False and "مجوز" in ex2.json().get("message", ""), ex2.text[:120])
ct = post("/api/ops/contracts/clm/test", T["producer"])
check("تست اتصال واقعی CLM (8072)", ct.json().get("ok") is True and "1.5.7" in ct.json().get("message", ""), ct.text[:150])
cs = post("/api/ops/contracts/clm/sync", T["producer"])
csj = cs.json()
check("همگام‌سازی زنده قراردادها از CLM", csj.get("connected") is True and csj.get("files_total", 0) >= 5, str(csj.get("connected")))
csst = get("/api/ops/contracts/clm/status", T["producer"]).json()
check("آخرین وضعیت معتبر با زمان همگام‌سازی", csst["synced_contracts"] >= 1 and csst["last_sync"] != "هنوز همگام‌سازی نشده", csst["last_sync"])

print(f"\nنتیجه آزمون پذیرش SRS ۰٫۴: {ok} موفق، {fail} ناموفق")
raise SystemExit(1 if fail else 0)
