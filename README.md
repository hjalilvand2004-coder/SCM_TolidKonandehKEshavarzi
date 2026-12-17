# 🌾 کشتیار۳۶۰ — سامانه مدیریت زنجیره تأمین کشاورزی (نسخه فول‌استک)

نسخه **کامل و واقعی** پروژه: بک‌اند **FastAPI** با بانک اطلاعاتی و JWT، فرانت **React (Vite)** با داشبورد اختصاصی **۶ نقش**، به‌همراه **نسخه پرتیبل تک‌فایلی** برای ارائه بدون نصب.

> ⚠️ این نسخه برخلاف نسخه پرتیبل، دیتای واقعی در **بانک اطلاعاتی** می‌نویسد؛ ثبت دستور کار، تأیید کارکرد، سبد خرید و رزرو، قفل دوره و سند تعدیل — همه سمت سرور اعتبارسنجی و ذخیره می‌شوند.

---

## 🏗️ معماری

```
┌─────────────────────────────┐        ┌──────────────────────────────────┐
│  فرانت React (Vite)          │  HTTP  │  بک‌اند FastAPI                   │
│  - صفحه لاگین نقش‌محور       │ ─────► │  - JWT + هش PBKDF2               │
│  - ۶ داشبورد وصل به API      │  /api  │  - RBAC سمت سرور (۶ نقش)         │
│  - تم رنگی اختصاصی هر نقش    │        │  - اعتبارسنجی Pydantic           │
└─────────────────────────────┘        │  - SQLAlchemy ORM                │
                                       └──────────────┬───────────────────┘
                                                      │
                                        ┌─────────────▼─────────────┐
                                        │  بانک اطلاعاتی             │
                                        │  SQLite (پیش‌فرض)          │
                                        │  PostgreSQL (docker/env)   │
                                        └───────────────────────────┘
```

در تولید، خروجی `frontend/dist` توسط خود FastAPI سرو می‌شود — **یک دستور، کل سامانه روی یک پورت**.

## 🚀 اجرا (سه روش)

### روش ۱ — اسکریپت آماده (پیشنهادی)
```bash
bash run.sh
# http://127.0.0.1:8000  باز کنید
```

### روش ۲ — دستی
```bash
# بک‌اند
pip install -r backend/requirements.txt
python3 -m uvicorn app.main:app --port 8000 --app-dir backend

# فرانت (ترمینال دوم، فقط برای توسعه با HMR)
cd frontend && npm install && npm run dev    # http://localhost:5173
```

### روش ۳ — داکر (PostgreSQL)
```bash
cd frontend && npm install && npm run build
docker compose up --build
```

## 👥 حساب‌های نمایشی — هر نقش با داشبورد و ورودی اختصاصی

| نقش | نام کاربری | داشبورد | ورودی‌های واقعی (ذخیره در DB) |
|---|---|---|---|
| 🛡️ مدیر سامانه | `admin` | کاربران، یکپارچه‌سازی، لاگ | ایجاد کاربر، تست اتصال سرویس |
| 🌾 تولیدکننده | `producer` | زنجیره کامل + گزارش‌ها | ثبت دستور کار، تأیید کارکرد |
| 🧺 سرپرست برداشت | `supervisor` | برنامه، تیم‌ها، تأیید، کیفیت | ثبت تیم، تأیید کارکرد (تکی/گروهی)، ثبت سورت |
| 👷 کارگر | `worker` | امروز، ثبت کارکرد، دستمزد | ثبت کارکرد روزانه |
| 🧾 حسابدار | `accountant` | دوره‌ها، بهای تمام‌شده، سندها | **قفل دوره** (با کارکرد در انتظار → 409)، سند تعدیل |
| 🛍️ خریدار | `buyer` | فروشگاه، سفارش‌ها، رهگیری، حساب | افزودن به سبد (رزرو ۴۸h در DB)، تسویه → سفارش، مرجوعی |

**رمز همه حساب‌ها:** `Keshtyar@1405`

## 🧪 تست

```bash
# سرور روشن باشد؛ سپس:
python3 backend/tests/smoke_test.py
```
۴۰ بررسی واقعی: لاگین ۶ نقش، رمز اشتباه → 401، نقش ناجور → 403، ثبت/تأیید کارکرد، قفل دوره با قاعده واقعی، سبد → تسویه → سفارش، مرجوعی فقط برای تحویل‌شده، رهگیری بچ.

## 📚 API — نمونه مسیرها

| متد | مسیر | نقش مجاز |
|---|---|---|
| POST | `/api/auth/login` | عمومی |
| GET | `/api/auth/me` | همه احرازهویتی‌ها |
| GET/POST | `/api/admin/users` | فقط admin |
| POST | `/api/producer/workorders` | producer |
| POST | `/api/supervisor/worklogs/{id}/approve` | supervisor (و producer) |
| POST | `/api/worker/worklogs` | worker |
| POST | `/api/accountant/periods/{id}/lock` | فقط accountant |
| POST | `/api/buyer/cart/items` → `/cart/checkout` | فقط buyer |
| GET | `/api/buyer/trace/{batch_code}` | همه احرازهویتی‌ها |

مستندات تعاملی خودکار: `http://127.0.0.1:8000/docs` (Swagger) و `/redoc`.

## 🗄️ مدل داده (۱۸ جدول)

`users` • `plots` • `workorders` • `worklogs` • `batches` • `products` • `orders` + `orderitems` • `reservations` • `periods` • `vouchers` • `teams` • `harvestplans` • `sortrecords` • `integrations` • `outbox` • `syslogs` • `optionalfields`

دیتای نمایشی (seed) از مدل سند SRS نسخه ۰٫۳ می‌آید: بچ `B-1405-017`، پرونده قطعه A3، دوره `PER-1405-09` و… — بار اول اجرا خودکار ساخته می‌شود.

## 📦 نسخه پرتیبل و ریلیزها

`Keshtyar360-Portable.html` در ریشه مخزن همان ارائه تک‌فایلی بدون نصب است (برای ارائه کلاسی/دانلود سریع) — سورس آن در `src/` با `src/build_portable.sh` بازساخت می‌شود. سند SRS در `docs/`.

> 🏷️ **دانلود ریلیز رسمی:** [Releases → v2.0.0-portable](https://github.com/hjalilvand2004-coder/SCM_TolidKonandehKEshavarzi/releases/tag/v2.0.0-portable) — فایل پرتیبل (HTML و ZIP) + سند جامع کارکردها و قابلیت‌ها (PDF) + چک‌سام SHA256.
> سند کامل قابلیت‌ها همچنین در `docs/سند جامع کارکردها و قابلیت‌ها - کشتیار۳۶۰.pdf` موجود است.


## 📁 ساختار مخزن

```
├── backend/          FastAPI: app/{main,models,security,deps,seed,config,database}.py + routers/ + tests/
├── frontend/         React (Vite): src/{pages,dashboards,components} + تم اختصاصی نقش‌ها
├── docs/             سند SRS (docx/pdf)
├── src/              سورس نسخه پرتیبل + اسکریپت build
├── Keshtyar360-Portable.html   آخرین ریلیز پرتیبل (نسخه ۲٫۰)
├── run.sh            اجرای یک‌مرحله‌ای فول‌استک
├── docker-compose.yml + backend/Dockerfile
└── VERSION           2.1.0
```

---

© ۱۴۰۵ — پروژه درسی «مدیریت زنجیره تأمین تولیدکننده کشاورزی». دیتای نمایشی است و هیچ سرویس بیرونی واقعی فراخوانی نمی‌شود.
