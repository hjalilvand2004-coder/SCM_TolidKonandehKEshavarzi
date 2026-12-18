# -*- coding: utf-8 -*-
"""آزمون پشتیبان‌گیری و بازیابی — شرط پذیرش سند نیازمندی:
کپی بانک به‌عنوان پشتیبان ← تغییر (سفارش جدید) ← بازگردانی از پشتیبان ← کنترل یکپارچگی داده‌ها."""
import os
import shutil
import sqlite3
import sys
import tempfile
import urllib.request
import json

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8091")
ok = fail = 0


def check(cond, label):
    global ok, fail
    ok += bool(cond); fail += not cond
    print(("  ✅ " if cond else "  ❌ ") + label)


def post(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


db_path = os.environ.get("DB_PATH", "")
assert db_path, "DB_PATH لازم است — مسیر بانک زنده سرور"

# ۱) پشتیبان
backup = os.path.join(tempfile.gettempdir(), "v4_backup_test.db")
src = sqlite3.connect(db_path)
dst = sqlite3.connect(backup)
src.backup(dst)
dst.close(); src.close()
check(os.path.getsize(backup) > 10_000, f"پشتیبان گرفته شد ({os.path.getsize(backup)} بایت)")

# ۲) تغییر: سفارش مهمان جدید
before = sqlite3.connect(db_path).execute("SELECT count(*) FROM storeorders").fetchone()[0]
post("/api/shop/checkout", {"items": [{"variant_id": 1, "qty": 1}], "name": "آزمون بازیابی",
                            "phone": "09155500000", "city": "مشهد", "address": "بلوار آزمون، پلاک ۱",
                            "shipping_method_id": 1})
after = sqlite3.connect(db_path).execute("SELECT count(*) FROM storeorders").fetchone()[0]
check(after == before + 1, f"سفارش جدید ثبت شد ({before} → {after})")

# ۳) بازیابی از پشتیبان
shutil.copy(backup, db_path)
restored = sqlite3.connect(db_path).execute("SELECT count(*) FROM storeorders").fetchone()[0]
check(restored == before, f"بازیابی موفق — سفارش پس از پشتیبان حذف شد ({restored} == {before})")
variants = sqlite3.connect(db_path).execute("SELECT count(*) FROM productvariants").fetchone()[0]
coupons = sqlite3.connect(db_path).execute("SELECT count(*) FROM coupons").fetchone()[0]
check(variants >= 4 and coupons >= 1, f"یکپارچگی داده‌های v4 پس از بازیابی (تنوع: {variants}، کوپن: {coupons})")

# ۴) سرور با بانک بازیابی‌شده پاسخ می‌دهد
with urllib.request.urlopen(BASE + "/api/health", timeout=10) as r:
    check(json.loads(r.read())["status"] == "ok", "سلامت سرور پس از بازیابی")
os.remove(backup)
print(f"\nنتیجه پشتیبان/بازیابی: {ok} موفق، {fail} ناموفق")
sys.exit(1 if fail else 0)
