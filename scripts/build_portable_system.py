#!/usr/bin/env python3
"""ساخت بسته «سامانه واقعی پرتیبل کشتیار۳۶۰» برای ویندوز — بدون نیاز به پایتون نصب‌شده.
خروجی: dist-portable/Keshtyar360-System/ شامل runtime پایتون embed، کد بک‌اند، فرانت بیلدشده،
بانک SQLite بذرشده، فایل Start-Keshtyar360.bat و README.
اجرا از ریشه مخزن: python3 scripts/build_portable_system.py
"""
import ast
import hashlib
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist-portable", "Keshtyar360-System")
CACHE = "/tmp/keshtyar-build"
PY_VER = "3.12.10"
PY_URL = f"https://www.python.org/ftp/python/{PY_VER}/python-{PY_VER}-embed-amd64.zip"
PY_ZIP = os.path.join(CACHE, "python-embed.zip")
WHEELS = os.path.join(CACHE, "wheels")


def sh(cmd, **kw):
    print(f"  $ {cmd[:110]}")
    subprocess.run(cmd, shell=True, check=True, **kw)


STDLIB_OK = set(sys.stdlib_module_names)


def verify_runtime_imports(app_dir: str, sp_dir: str) -> list[str]:
    """اسکن AST همه ایمپورت‌های بک‌اند → هر ماژول third-party باید پوشه‌ای در site-packages داشته باشد.
    این گارد دقیقاً کلاس باگ «ModuleNotFoundError در بسته پرتیبل» را می‌گیرد."""
    tops = set()
    for dirpath, _dirs, files in os.walk(app_dir):
        for fn in files:
            if fn.endswith(".py"):
                tree = ast.parse(open(os.path.join(dirpath, fn), encoding="utf-8").read())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        tops.update(a.name.split(".")[0] for a in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        tops.add(node.module.split(".")[0])
    have = set(os.listdir(sp_dir))
    return sorted(t for t in tops if t not in STDLIB_OK and t not in have and t != "app")


def main():
    os.makedirs(CACHE, exist_ok=True)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "data"))

    # ۱) پایتون embeddable ویندوز
    if not os.path.exists(PY_ZIP):
        print("↓ دانلود پایتون embeddable ویندوز…")
        urllib.request.urlretrieve(PY_URL, PY_ZIP)
    runtime = os.path.join(OUT, "runtime")
    os.makedirs(os.path.join(runtime, "Lib", "site-packages"), exist_ok=True)
    with zipfile.ZipFile(PY_ZIP) as z:
        z.extractall(runtime)
    # python312._pth — فعال‌سازی site-packages
    pth = os.path.join(runtime, "python312._pth")
    with open(pth, "w", encoding="ascii") as f:
        f.write("python312.zip\n.\nLib\\site-packages\nimport site\n")

    # ۲) wheels ویندوز (win_amd64 / cp312) — بدون کامپایل
    #    منبعِ حقیقت: backend/requirements.txt (نه فهرست هاردکد!) — sync با hash
    reqs = [ln.strip() for ln in open(os.path.join(ROOT, "backend", "requirements.txt"), encoding="utf-8")
            if ln.strip() and not ln.startswith("#")]
    pkgs = " ".join(re.split(r"[\[<>=~!;\s]+", r)[0] for r in reqs)
    req_hash = hashlib.sha256(" ".join(sorted(reqs)).encode()).hexdigest()[:12]
    hash_file = os.path.join(WHEELS, ".reqs-hash")
    need = (not os.path.isdir(WHEELS) or not os.listdir(WHEELS)
            or not os.path.exists(hash_file) or open(hash_file).read().strip() != req_hash)
    if need:
        print(f"↓ دانلود وابستگی‌ها برای win_amd64: {pkgs}")
        os.makedirs(WHEELS, exist_ok=True)
        for stale in os.listdir(WHEELS):
            os.remove(os.path.join(WHEELS, stale))
        sh(f"{sys.executable} -m pip download --platform win_amd64 --python-version 312 "
           f"--only-binary=:all: -d {WHEELS} {pkgs}")
        with open(hash_file, "w") as f:
            f.write(req_hash)
    for w in os.listdir(WHEELS):
        if w.endswith(".whl"):
            with zipfile.ZipFile(os.path.join(WHEELS, w)) as z:
                z.extractall(os.path.join(runtime, "Lib", "site-packages"))
    n_pkgs = len([w for w in os.listdir(WHEELS) if w.endswith(".whl")])
    print(f"  ✓ {n_pkgs} بسته در runtime/Lib/site-packages نصب شد")

    # ۲‌ب) گارد: هر ایمپورت third-party از app/ باید در runtime موجود باشد
    missing = verify_runtime_imports(os.path.join(OUT, "app"), os.path.join(runtime, "Lib", "site-packages"))
    if missing:
        raise SystemExit(f"✗ ماژول(های) گمشده در runtime: {missing} — requirements.txt را کامل کنید")

    # ۳) کد بک‌اند و فرانت بیلدشده
    shutil.copytree(os.path.join(ROOT, "backend", "app"), os.path.join(OUT, "app"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    dist = os.path.join(ROOT, "frontend", "dist")
    web = os.path.join(OUT, "web")
    shutil.copytree(dist, web)
    docs_out = os.path.join(OUT, "docs")
    os.makedirs(docs_out, exist_ok=True)
    doc_src = os.path.join(ROOT, "docs", "سند جامع کارکردها و قابلیت‌ها - کشتیار۳۶۰.pdf")
    if os.path.exists(doc_src):
        shutil.copy2(doc_src, os.path.join(docs_out, "سند جامع کارکردها و قابلیت‌ها - کشتیار۳۶۰.pdf"))
        print("  ✓ سند جامع PDF داخل بسته (docs/) کپی شد")
    print("  ✓ app/ (بک‌اند FastAPI) و web/ (فرانت بیلدشده) کپی شد")

    # ۴) فایل اجرای ویندوز (CRLF + ASCII امن) — پیش از اجرا، نمونه قبلی روی پورت را می‌بندد
    bat = """@echo off
setlocal
chcp 65001 >nul
title Keshtyar360 - Portable System
cd /d "%~dp0"
set "PY=%CD%\\runtime\\python.exe"
if not exist "%PY%" (
  echo [!] runtime\\python.exe not found - extract the FULL package first.
  pause
  exit /b 1
)
set "DATABASE_URL=sqlite:///./data/keshtyar.db"
set "FRONTEND_DIST=web"
if "%SECRET_KEY%"=="" set "SECRET_KEY=change-me-in-production-9f2c1a"
echo   Stopping any previous instance on port 8076 ...
for /f "tokens=5" %%P in ('netstat -aon ^| findstr :8076 ^| findstr LISTENING') do taskkill /F /PID %%P >nul 2>&1
timeout /t 1 /nobreak >nul
echo ==========================================================
echo   Keshtyar360  -  Samaane Modiriat Zanjire Tamin Keshavarzi
echo   ----------------------------------------------------------
echo   Web App : http://127.0.0.1:8076
echo   API Docs: http://127.0.0.1:8076/docs
echo   Database: data\\keshtyar.db  (real SQLite, keep it!)
echo   Version : shown at the bottom of the web page (footer)
echo   Close THIS window to stop the system.
echo ==========================================================
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8076"
"%PY%" -m uvicorn app.main:app --host 0.0.0.0 --port 8076
pause
"""
    with open(os.path.join(OUT, "Start-Keshtyar360.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(bat)
    lnx = """#!/bin/sh
# اجرای سامانه پرتیبل روی لینوکس/مک — پایتون ۳٫۱۲+ لازم است (فقط برای شروع سریع بدون ویندوز)
cd "$(dirname "$0")"
export DATABASE_URL="sqlite:///./data/keshtyar.db"
export FRONTEND_DIST="web"
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8076
"""
    with open(os.path.join(OUT, "run-linux.sh"), "w", encoding="utf-8", newline="\n") as f:
        f.write(lnx)
    os.chmod(os.path.join(OUT, "run-linux.sh"), 0o755)

    # راهنمای ارتقا — مهم‌ترین علت «تغییر نکردن سامانه»، نمونه قدیمی سرور یا پوشه قدیمی است
    upg = """راهنمای ارتقا به نسخه جدید — کشتیار۳۶۰
================================================
اگر بعد از دانلود نسخه جدید، صفحه‌های سایت تغییری نکردند، تقریباً همیشه یکی از این دو دلیل است:
سرور قدیمی هنوز در حال اجراست، یا پوشه قدیمی بسته را باز می‌کنید. مراحل زیر را دقیق انجام دهید:

۱) پنجره سیاه قدیمی سامانه (Keshtyar360) را ببندید؛ اگر باز مانده دکمه ضربدر آن را بزنید.
   اگر مطمئن نیستید، یک‌بار سیستم را ری‌استارت کنید.
۲) فایل زیپ جدید را در یک پوشه جدید استخراج کنید (روی پوشه قدیمی استخراج نکنید).
۳) از داخل پوشه جدید، Start-Keshtyar360.bat را دوبار کلیک کنید.
   این فایل حالا خودش هر نمونه قبلی‌ای که روی پورت ۸۰۷۶ روشن باشد را می‌بندد.
۴) نسخه در حال اجرا را از نشان «نسخه …» در پایین صفحه فروشگاه (فوتر) چک کنید —
   این نشان باید با شماره نسخه زیپ جدید یکی باشد.

حفظ داده‌ها: بانک شما فایل data\\keshtyar.db داخل پوشه بسته است. برای انتقال سفارش‌ها و
داده‌های قبلی، همین فایل را از پوشه قدیمی به پوشه جدید کپی کنید.

اگر باز هم صفحه قدیمی دیده شد: در مرورگر Ctrl+F5 بزنید (از نسخه ۴٫۰٫۳ به بعد دیگر لازم نیست).
"""
    with open(os.path.join(OUT, "UPGRADE.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(upg)

    readme = """کشتیار۳۶۰ — نسخه پرتیبل واقعی (سامانه کامل)
================================================

این بسته یک «سامانه واقعی» است، نه یک صفحه نمایشی:
• بک‌اند FastAPI با دیتابیس واقعی SQLite در پوشه data\\keshtyar.db
• فرانت React بیلدشده در پوشه web
• پایتون جاسازی‌شده در پوشه runtime — هیچ نصبی لازم نیست

اجرا در ویندوز:
1) فایل Start-Keshtyar360.bat را دوبار کلیک کنید.
2) مرورگر خودکار روی http://127.0.0.1:8076 باز می‌شود (اگر نشد، خودتان باز کنید).
3) ورود با حساب‌های نمایشی — رمز همه: Keshtyar@1405
   admin / producer / supervisor / worker / accountant / buyer
4) برای خروج، همین پنجره سیاه را ببندید.

نکته‌های مهم:
• همه داده‌ها در data\\keshtyar.db می‌ماند — پشتیبان‌گیری = کپی همین فایل.
• پورت پیش‌فرض ۸۰۷۶ است؛ اگر اشغال بود در bat عدد را عوض کنید.
• مستندات تعاملی API: http://127.0.0.1:8076/docs
• نسخه ۳٫۰ طبق SRS ۰٫۴: دفتر کل دوطرفه، مرجع واحد موجودی، پرونده تولید،
  حقوق و پیمانکار جداشده، کانال‌های چندگانه، میز کار روزانه و دستیار مستند.
• برای امنیت بیشتر، مقدار SECRET_KEY را در bat تغییر دهید.

اجرا در لینوکس/مک (اختیاری): sh run-linux.sh  — نیازمند پایتون ۳٫۱۲+ سیستم
"""
    with open(os.path.join(OUT, "README.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(readme)

    # ۵) بذر بانک اطلاعاتی واقعی با پایتون لینوکس (همان کد — فایل SQLite بین‌سکویی است)
    print("↓ بذر بانک اطلاعاتی…")
    seed_code = (
        "import sys; sys.path.insert(0, r'%s')\n"
        "from app import models, models_v3  # noqa — مدل‌ها باید پیش از create_all روی Base ثبت شوند\n"
        "from app.database import Base, SessionLocal, engine\n"
        "Base.metadata.create_all(bind=engine)\n"
        "db = SessionLocal()\n"
        "from app.seed import seed_if_empty\n"
        "from app.seed_v3 import seed_v3_if_empty\n"
        "s1 = seed_if_empty(db); s2 = seed_v3_if_empty(db)\n"
        "print('seeded:', s1, s2)\n" % OUT.replace("\\", "/")
    )
    env = dict(os.environ, DATABASE_URL=f"sqlite:///./data/keshtyar.db", PYTHONPATH=os.path.join(OUT, "app"))
    subprocess.run([sys.executable, "-c", seed_code], check=True, cwd=OUT, env=env)

    # ۶) گزارش
    total = 0
    for dirpath, _, files in os.walk(OUT):
        for f in files:
            total += os.path.getsize(os.path.join(dirpath, f))
    print(f"\n✅ بسته ساخته شد: {OUT}")
    print(f"   حجم کل: {total / 1024 / 1024:.1f} MB")
    print(f"   بانک: {os.path.getsize(os.path.join(OUT, 'data', 'keshtyar.db')) / 1024:.0f} KB (seeded)")


if __name__ == "__main__":
    main()
