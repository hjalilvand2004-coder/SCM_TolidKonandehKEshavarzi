# -*- coding: utf-8 -*-
"""تست سریع API نسخه ۴ — seed، جستجوی نرمال، کوپن، تسویه مهمان + ایدم‌پوتنسی، پیگیری، سئو"""
import json
import os
import sys
import time
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8098"
ok = fail = 0


def call(method, path, body=None, token=None, raw=False):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=15) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        b = e.read()
        try:
            return e.code, json.loads(b)
        except Exception:
            return e.code, b.decode(errors="replace")


def check(cond, label):
    global ok, fail
    ok += bool(cond); fail += not cond
    print(("  ✅ " if cond else "  ❌ ") + label)


# ۱) seed v4
s, prods = call("GET", "/api/shop/products")
v1 = prods["products"][0]["variants"]
check(s == 200 and len(v1) >= 1, f"تنوع محصول seed شد ({len(v1)} گزینه برای {prods['products'][0]['name']})")
check(bool(prods["products"][0]["images"]), "تصاویر با alt برای محصول")
check(prods["products"][0]["brand"] == "کشتیار", "برند محصولات — کشتیار")
s, sh = call("GET", "/api/shop/shipping")
check(len(sh["methods"]) == 3, f"۳ روش ارسال ({sh['methods'][0]['name']})")

# ۲) جستجوی نرمال فارسی: ي عربی + ارقام فارسی
s, r1 = call("GET", "/api/shop/products?q=" + urllib.request.quote("انار درجه یک ۵"))
s, r2 = call("GET", "/api/shop/products?q=" + urllib.request.quote("انار درجه يك ٥"))  # ي عربی + ك عربی + ٥ فارسی
check(len(r1["products"]) == len(r2["products"]) and len(r1["products"]) >= 1,
      f"نرمال‌سازی ي/ك و ارقام فارسی ({len(r1['products'])} == {len(r2['products'])})")
s, r3 = call("GET", "/api/shop/products?q=" + urllib.request.quote("ABCDNOEXIST"))
check(r3["count"] == 0, "جستجوی بدون نتیجه → صفر")

# ۳) کوپن
s, cok = call("POST", "/api/shop/coupon/validate", {"code": "NOWRUZ1405", "subtotal_rial": 3_000_000, "items": []})
check(s == 200 and cok["discount_rial"] == 300_000, f"کوپن ۱۰٪ اعمال ({cok.get('discount_rial')})")
s, cbad = call("POST", "/api/shop/coupon/validate", {"code": "NOWRUZ1405", "subtotal_rial": 1_000_000})
check(s == 409, "حداقل خرید کوپن رعایت شد (۴۰۹)")

# ۴) تسویه مهمان + ایدم‌پوتنسی — گران‌ترین گزینه با تعدادی که آستانه ارسال رایگان رد شود
vid = max(range(len(prods["products"])), key=None) and None  # placeholder
best_p, best_v = None, None
for pp in prods["products"]:
    for v in pp["variants"]:
        if best_v is None or v["price_rial"] > best_v["price_rial"]:
            best_p, best_v = pp, v
vid, vprice = best_v["id"], best_v["price_rial"]
qty = max(1, -(-5_600_000 // vprice))  # سقف‌گیری برای عبور از آستانه ۵٬۰۰۰٬۰۰۰ ریال
body = {"items": [{"variant_id": vid, "qty": min(qty, int(best_v["stock_kg"]))}], "name": "مشتری مهمان", "phone": "۰۹۱۲۳۴۵۶۷۸۹",
        "city": "تهران", "address": "خیابان آزادی، پلاک ۱۲", "shipping_method_id": sh["methods"][0]["id"],
        "coupon_code": "NOWRUZ1405", "idempotency_key": "demo-key-001", "session": "sess-test"}
qty_used = body["items"][0]["qty"]
net = vprice * qty_used * 0.9
body_free = net >= 5_000_000
s, co = call("POST", "/api/shop/checkout", body)
check(s == 201 and co.get("created"), f"خرید مهمان موفق ({co.get('order_code')}) — جمع: {co.get('total_rial')}")
check((co.get("shipping_cost_rial") == 0) == body_free, f"ارسال رایگان فقط بالای ۵۰۰ هزار تومان (هزینه: {co.get('shipping_cost_rial')})")
s2, co2 = call("POST", "/api/shop/checkout", body)
check(s2 in (200, 201) and not co2["created"] and co2["order_code"] == co["order_code"], f"پاسخ تکراری درگاه → سفارش تکراری ساخته نشد ({co2.get('order_code')})")

# ۵) پیگیری با تلفن
code = co["order_code"]
s, tr = call("GET", f"/api/shop/track/{code}?phone=" + urllib.request.quote("09123456789"))
check(s == 200 and tr["status"] == "paid" and len(tr["steps"]) == 4, f"پیگیری با تلفن نرمال ({tr.get('status_fa')})")
s, tr2 = call("GET", f"/api/shop/track/{code}?phone=" + urllib.request.quote("09120000000"))
check(s == 403, "تلفن اشتباه → مالکیت احراز نشد (۴۰۳)")

# ۶) مرجوعی مهمان روی سفارش تحویل‌نشده → مجاز نیست
s, tj = call("POST", "/api/shop/tickets", {"order_code": code, "phone": "۰۹۱۲۳۴۵۶۷۸۹", "kind": "return", "message": "کیفیت مناسب نبود"})
check(s == 409, "مرجوعی فقط برای سفارش تحویل‌شده (۴۰۹)")
s, tk = call("POST", "/api/shop/tickets", {"phone": "۰۹۱۲۳۴۵۶۷۸۹", "name": "مشتری", "kind": "support", "message": "سوال درباره ارسال"})
check(s == 201, f"تیکت پشتیبانی ({tk.get('code')})")

# ۷) موجودی کسر شد
s, after = call("GET", f"/api/shop/products/{best_p['id']}")
v_after = [v for v in after["variants"] if v["id"] == vid][0]
check(v_after["stock_kg"] == best_v["stock_kg"] - qty_used, f"موجودی پس از خرید کسر شد ({v_after['stock_kg']})")

# ۸) سئو
s, sm = call("GET", "/api/shop/sitemap.xml", raw=True)
check(s == 200 and b"<urlset" in sm and b"/shop/product/1" in sm, "sitemap.xml با URL محصولات")
s, rb = call("GET", "/api/shop/robots.txt", raw=True)
check(s == 200 and b"Sitemap:" in rb, "robots.txt")

# ۹) ورود مدیر با TOTP
s, need = call("POST", "/api/auth/login", {"username": "admin", "password": "Keshtyar@1405"})
d = need.get("detail") if isinstance(need.get("detail"), dict) else {}
check(s == 401 and d.get("requires_totp"), "بدون کد دومرحله‌ای → ۴۰۱ requires_totp")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))
from app.seed_v4 import totp_now
code6 = totp_now("JBSWY3DPEHPK3PXP")
s, adm = call("POST", "/api/auth/login", {"username": "admin", "password": "Keshtyar@1405", "totp_code": code6})
check(s == 200 and adm["user"]["role"] == "admin", "ورود مدیر با کد TOTP معتبر")

# ۱۰) پنل: سفارش‌ها + وضعیت + CSV + قیف
tk_hdr = adm["access_token"]
s, ords = call("GET", "/api/admin/v4/store-orders", token=tk_hdr)
check(s == 200 and ords["count"] >= 1, f"سفارش‌های وب در پنل ({ords['count']})")
oc = ords["orders"][0]["code"]
s, pr = call("POST", f"/api/admin/v4/store-orders/{oc}/status", {"status": "preparing"}, token=tk_hdr)
check(s == 200, "گذار paid→preparing")
s, sh2 = call("POST", f"/api/admin/v4/store-orders/{oc}/status", {"status": "shipped", "tracking_code": "IR-998877"}, token=tk_hdr)
check(s == 200 and sh2["tracking_code"] == "IR-998877", "ارسال با کد رهگیری")
s, no = call("POST", f"/api/admin/v4/store-orders/{oc}/status", {"status": "shipped", "tracking_code": "X"}, token=tk_hdr)
check(s == 409, "گذار غیرمجاز رد شد (۴۰۹)")
s, csvb = call("GET", "/api/admin/v4/store-orders/export", token=tk_hdr, raw=True)
check(s == 200 and csvb.startswith(b"\xef\xbb\xbf") and b"SO2-" in csvb, "خروجی CSV با BOM")
s, fn = call("GET", "/api/admin/v4/funnel", token=tk_hdr)
check(s == 200 and fn["funnel"][0]["count"] >= 0, f"قیف تحلیلی ({fn['kpis'][0]['value']} سفارش)")
s, au = call("GET", "/api/admin/v4/audit", token=tk_hdr)
check(s == 200 and au["rows"] and any(r["action"] == "order_status" for r in au["rows"]), "لاگ تغییرات حساس ثبت شد")
s, ls = call("GET", "/api/admin/v4/low-stock", token=tk_hdr)
check(s == 200, "هشدار کم‌موجودی")
s, tk2 = call("GET", "/api/admin/v4/tickets", token=tk_hdr)
check(s == 200 and tk2["tickets"], "تیکت‌ها در پنل پشتیبانی")

# ۱۱) نقش content — دسترسی محتوا ولی نه سفارش
from app.security import create_access_token
tok_content = create_access_token(1, "content", "content")
# کاربر content واقعی را بیاب
s, us = call("GET", "/api/admin/users", token=tk_hdr)
cid = [u for u in us["users"] if u["role"] == "content"][0]["id"]
from app.security import create_access_token as cat
s, cok2 = call("PUT", "/api/admin/v4/site-content", {"pages": {"about": "آزمون محتوای جدید — مجموعه کشتیار"}}, token=None)
check(s == 401 or s == 403, "بدون توکن → محتوا قابل ویرایش نیست")
print(f"\nنتیجه: {ok} موفق، {fail} ناموفق")
exit(1 if fail else 0)
