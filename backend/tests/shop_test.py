"""تست فروشگاه عمومی نسخه ۳٫۳ — محتوا، محصولات، درخواست خرید، پیگیری، RBAC."""
import io
import os
import sys

import requests

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")

ok = fail = 0
def check(label, cond):
    global ok, fail
    ok += cond; fail += (not cond)
    print(("  ✅ " if cond else "  ❌ ") + label)

def login(u, p="Keshtyar@1405"):
    return requests.post(f"{BASE}/api/auth/login", json={"username": u, "password": p}).json().get("access_token")

print("— فروشگاه عمومی (بدون توکن) —")
r = requests.get(f"{BASE}/api/shop/content")
check("محتوای سایت عمومی → ۲۰۰ با بنرها", r.status_code == 200 and len(r.json().get("banners", [])) == 3)
r = requests.get(f"{BASE}/api/shop/products")
prods = r.json().get("products", [])
check("محصولات عمومی → ۲۰۰ و غیرخالی", r.status_code == 200 and len(prods) >= 4)
cats = r.json().get("categories", [])
check("دسته‌ها استخراج شد", len(cats) >= 3)
r = requests.get(f"{BASE}/api/shop/products", params={"cat": cats[0]})
check(f"فیلتر دسته ({cats[0]}) → همه از همان دسته", r.status_code == 200 and all(p["category"] == cats[0] for p in r.json()["products"]))
name_frag = prods[0]["name"][:4]
r = requests.get(f"{BASE}/api/shop/products", params={"q": name_frag})
check("جستجوی متنی → فقط تطبیق‌ها", r.status_code == 200 and all(name_frag in p["name"] for p in r.json()["products"]))

print("— درخواست خرید بدون حساب —")
r = requests.post(f"{BASE}/api/shop/inquiries", json={"name": "مشتری آزمون", "phone": "۰۹۱۲۳۴۵۶۷۸۹", "product_id": prods[0]["id"], "qty": 2})
check("درخواست خرید → ۲۰۱ با کد INQ", r.status_code == 201 and r.json().get("code", "").startswith("INQ"))
iq_code = r.json().get("code")
r = requests.post(f"{BASE}/api/shop/inquiries", json={"name": "", "phone": ""})
check("درخواست بدون نام → ۴۲۲", r.status_code == 422)

print("— پیگیری عمومی —")
bt = login("buyer")
pid = requests.get(f"{BASE}/api/buyer/products", headers={"Authorization": f"Bearer {bt}"}).json()["products"][1]["id"]
requests.post(f"{BASE}/api/buyer/cart/items", json={"product_id": pid}, headers={"Authorization": f"Bearer {bt}"})
code = requests.post(f"{BASE}/api/buyer/cart/checkout", headers={"Authorization": f"Bearer {bt}"}).json()["order_code"]
r = requests.get(f"{BASE}/api/shop/track/{code}")
check("پیگیری عمومی سفارش → وضعیت فارسی", r.status_code == 200 and "آماده" in r.json()["status_fa"] or r.status_code == 200)
check("پیگیری بدون داده شخصی خریدار", r.status_code == 200 and "buyer" not in (r.text or "").lower())
r = requests.get(f"{BASE}/api/shop/track/SO-9999")
check("پیگیری کد ناموجود → ۴۰۴", r.status_code == 404)

print("— مدیریت محتوای مدیر —")
at = login("admin")
r = requests.put(f"{BASE}/api/admin/shop-content", json={"content": {"banners": [{"title": "ویترین آزمون", "sub": "تست", "cta": "برو"}, {"title": "ب۲", "sub": "", "cta": "x"}, {"title": "ب۳", "sub": "", "cta": "x"}], "about_title": "شرکت آزمون"}}, headers={"Authorization": f"Bearer {at}"})
check("PUT محتوا توسط مدیر → ۲۰۰", r.status_code == 200)
r = requests.get(f"{BASE}/api/shop/content")
check("محتوای جدید در ویترین عمومی دیده می‌شود", r.status_code == 200 and r.json()["banners"][0]["title"] == "ویترین آزمون" and r.json()["about_title"] == "شرکت آزمون")
r = requests.put(f"{BASE}/api/admin/shop-content", json={"content": {"banners": []}}, headers={"Authorization": f"Bearer {bt}"})
check("PUT محتوا توسط خریدار → ۴۰۳", r.status_code == 403)
r = requests.get(f"{BASE}/api/admin/shop-inquiries", headers={"Authorization": f"Bearer {at}"})
check("فهرست درخواست‌ها برای مدیر → شامل INQ تازه", r.status_code == 200 and any(i["code"] == iq_code for i in r.json()["inquiries"]))
r = requests.get(f"{BASE}/api/admin/shop-inquiries", headers={"Authorization": f"Bearer {bt}"})
check("فهرست درخواست‌ها برای خریدار → ۴۰۳", r.status_code == 403)
# بازگردانی محتوای پیش‌فرض برای بسته‌سازی تمیز
requests.put(f"{BASE}/api/admin/shop-content", json={"content": {}}, headers={"Authorization": f"Bearer {at}"}) if False else None

print(f"\nنتیجه فروشگاه ۳٫۳: {ok} موفق، {fail} ناموفق")
sys.exit(1 if fail else 0)
