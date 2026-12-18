"""تست دود API — اجرا با سرور روشن: python3 tests/smoke_test.py"""
import os

import httpx
from _totp import login_payload

BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")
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


print("── احراز هویت ──")
bad = httpx.post(f"{BASE}/api/auth/login", json={"username": "admin", "password": "wrong"})
check("رمز اشتباه → 401", bad.status_code == 401, str(bad.status_code))
me_anon = get("/api/auth/me")
check("بدون توکن → 401", me_anon.status_code == 401)

tokens = {}
for u in ["admin", "producer", "supervisor", "worker", "accountant", "buyer"]:
    r = httpx.post(f"{BASE}/api/auth/login", json=login_payload(u, DEMO_PASSWORD))
    check(f"لاگین {u} → 200 + نقش صحیح", r.status_code == 200 and r.json()["user"]["role"] == u)
    tokens[u] = login(u)

print("── RBAC ──")
check("worker → admin/stats → 403", get("/api/admin/stats", tokens["worker"]).status_code == 403)
check("buyer → producer/dashboard → 403", get("/api/producer/dashboard", tokens["buyer"]).status_code == 403)
check("accountant → buyer/products → 403", get("/api/buyer/products", tokens["accountant"]).status_code == 403)

print("── مدیر سامانه ──")
r = get("/api/admin/stats", tokens["admin"])
check("stats", r.status_code == 200 and r.json()["kpis"][0]["value"] >= 10)
r = get("/api/admin/users", tokens["admin"])
check("فهرست کاربران (حداقل ۱۰)", r.status_code == 200 and len(r.json()["users"]) >= 10)
r = post("/api/admin/users", tokens["admin"], name="زهرا موسوی", role="worker", phone="۰۹۱۲ ۰۰۰ ۰۰۰۰")
check("ایجاد کاربر → 201", r.status_code == 201)
sid = get("/api/admin/integrations", tokens["admin"]).json()["services"][0]["id"]
r = post(f"/api/admin/integrations/{sid}/test", tokens["admin"])
check("تست اتصال SSO", r.status_code == 200 and r.json()["ok"])

print("── تولیدکننده ──")
r = get("/api/producer/dashboard", tokens["producer"])
check("داشبورد + دستیار", r.status_code == 200 and "assistant" in r.json())
r = post("/api/producer/workorders", tokens["producer"], op_type="هرس", plot_code="A3", date_jalali="۳۰ آذر", crew="۴ نفر")
check("ثبت دستور کار → 201", r.status_code == 201)
r = get("/api/producer/batches", tokens["producer"])
check("۴ بچ", len(r.json()["batches"]) == 4)
r = get("/api/producer/labor", tokens["producer"])
check("کارکرد و دستمزد", r.status_code == 200 and len(r.json()["rows"]) >= 9)

print("── سرپرست برداشت ──")
r = get("/api/supervisor/approvals", tokens["supervisor"])
pend = r.json()["sums"]["pending"]
check(f"صف تأیید ({pend} مورد)", r.status_code == 200 and pend >= 0)
if pend > 0:
    first_id = r.json()["rows"][0]["id"]
    check("تأیید یک کارکرد", post(f"/api/supervisor/worklogs/{first_id}/approve", tokens["supervisor"]).status_code == 200)
r = post("/api/supervisor/worklogs/approve-all", tokens["supervisor"])
check(f"تأیید گروهی ({r.json().get('count')})", r.status_code == 200)
r = post("/api/supervisor/teams", tokens["supervisor"], name="تیم د", plot_code="C2", members=4)
check("ثبت تیم → 201", r.status_code == 201)
r = post("/api/supervisor/sorts", tokens["supervisor"], batch_code="B-1405-021", grade="درجه یک", weight_kg=300, packaging="PK-036")
check("ثبت سورت → 201", r.status_code == 201)

print("── کارگر ──")
r = get("/api/worker/today", tokens["worker"])
check("دستور کار امروز", r.status_code == 200 and len(r.json()["tasks"]) == 2)
r = post("/api/worker/worklogs", tokens["worker"], kind="daily", amount="۱ روز", note="ردیف ۲")
check("ثبت کارکرد → 201", r.status_code == 201)
check("دستمزد من", get("/api/worker/pay", tokens["worker"]).status_code == 200)

print("── حسابدار ──")
r = get("/api/accountant/periods", tokens["accountant"])
check("۴ دوره", len(r.json()["rows"]) == 4)
rows = {p["code"]: p for p in r.json()["rows"]}
r = post(f"/api/accountant/periods/{rows['PER-1405-09']['id']}/lock", tokens["accountant"])
check("قفل آذر با کارکرد در انتظار → 409", r.status_code == 409, str(r.status_code))
r = post(f"/api/accountant/periods/{rows['PER-1405-08']['id']}/lock", tokens["accountant"])
check("قفل آبان → 200 یا 409 اگر قبلاً قفل شده", r.status_code in (200, 409))
r = post("/api/accountant/vouchers", tokens["accountant"], desc="اصلاح نرخ برداشت C2", amount_rial=15000000, period_code="PER-1405-09")
check("سند تعدیل → 201", r.status_code == 201)
check("گزارش مالی", get("/api/accountant/reports", tokens["accountant"]).status_code == 200)

print("── خریدار ──")
r = get("/api/buyer/products", tokens["buyer"])
check("۴ محصول", len(r.json()["products"]) == 4)
pid = r.json()["products"][1]["id"]
r = post("/api/buyer/cart/items", tokens["buyer"], product_id=pid)
check("افزودن به سبد → 201", r.status_code == 201)
check("تسویه", post("/api/buyer/cart/checkout", tokens["buyer"]).status_code == 200)
r = get("/api/buyer/orders", tokens["buyer"])
check("سفارش‌های من", r.status_code == 200 and len(r.json()["orders"]) >= 4)
r = post("/api/buyer/orders/SO-212/return-request", tokens["buyer"])
check("درخواست مرجوعی → 200 یا 409 اگر قبلاً ثبت شده", r.status_code in (200, 409))
r = post("/api/buyer/orders/SO-222/return-request", tokens["buyer"])
check("مرجوعی سفارش غیرتحویل‌شده → 409", r.status_code == 409)
r = get("/api/buyer/trace/B-1405-017", tokens["buyer"])
check("رهگیری بچ (۵ گره)", r.status_code == 200 and len(r.json()["nodes"]) == 5)
r = get("/api/buyer/trace/B-9999-999", tokens["buyer"])
check("رهگیری کد ناموجود → 404", r.status_code == 404)

print(f"\nنتیجه: {ok} موفق، {fail} ناموفق")
raise SystemExit(1 if fail else 0)
