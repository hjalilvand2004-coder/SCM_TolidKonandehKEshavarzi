#!/bin/bash
# اجرای کامل فول‌استک روی یک پورت — FastAPI + React بیلدشده + دیتابیس
set -e
cd "$(dirname "$0")/.."

echo "🌾 کشتیار۳۶۰ — اجرای فول‌استک"
if [ ! -d frontend/node_modules ]; then
  echo "۱) نصب وابستگی‌های فرانت…"
  (cd frontend && npm install --no-audit --no-fund)
fi
if [ ! -d frontend/dist ]; then
  echo "۲) بیلد فرانت React…"
  (cd frontend && npm run build)
fi
echo "۳) راه‌اندازی FastAPI روی http://127.0.0.1:8000"
echo "   حساب‌های نمایشی: admin / producer / supervisor / worker / accountant / buyer — رمز: Keshtyar@1405"
(cd backend && exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000)
