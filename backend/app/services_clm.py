"""آداپتور واقعی سامانه هوشمند مدیریت قراردادها (CLM) — پورت 8072.
مبنا: فصل ۸ SRS ۰٫۴ — دریافت مرحله، نسخه معتبر، سررسید و تعهد در حد واقعاً قابل ارائه.
رفتار قطعی: آخرین وضعیت معتبر با زمان آن نمایش داده می‌شود؛ داده قدیمی به‌عنوان وضعیت لحظه‌ای نمایش داده نمی‌شود.
کشف زنده (تیر ۱۴۰۵): سرور واقعی FastAPI v1.5.7 — احراز هویت با X-Auth-Token (POST /api/auth/login).
"""
import base64
import json
import time
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from .config import APP_VERSION
from .models import SystemLog
from .models_v3 import ContractRef, IntegrationEvent

CLM_BASE_URL = __import__("os").getenv("CLM_BASE_URL", "http://188.212.96.235:8072")
CLM_USERNAME = __import__("os").getenv("CLM_USERNAME", "admin")
CLM_PASSWORD = __import__("os").getenv("CLM_PASSWORD", "admin123")  # حساب نمایشی سرور آزمون — در عملیات از پیکربندی امن
CLM_TIMEOUT = 6.0

_stage_token: dict = {"token": None, "fetched_at": 0.0}

# نگاشت وضعیت‌های CLM به هشت مرحله SRS/CLM در سند نیازمندی‌ها
STAGE_MAP = {
    "ثبت‌شده": "درخواست", "در تدوین": "تدوین", "در بازبینی": "بازبینی و ریسک",
    "در مذاکره": "مذاکره", "در انتظار تأیید": "تأیید", "در انتظار امضا": "امضا",
    "فعال": "آرشیو و اجرا", "منقضی": "تمدید یا خاتمه", "خاتمه‌یافته": "تمدید یا خاتمه",
    "معلق": "مذاکره",
}


class CLMUnavailable(Exception):
    """سرویس CLM در دسترس نیست — پیام شفاف برای کاربر."""


def _token_expiry(token: str) -> float:
    try:
        payload = token.split(".")[0]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.b64decode(payload))
        return float(data.get("exp", 0))
    except Exception:
        return 0.0


def _login() -> str:
    r = httpx.post(f"{CLM_BASE_URL}/api/auth/login",
                   json={"username": CLM_USERNAME, "password": CLM_PASSWORD},
                   timeout=CLM_TIMEOUT)
    r.raise_for_status()
    tk = r.json().get("token")
    if not tk:
        raise CLMUnavailable("پاسخ ورود CLM بدون توکن")
    _stage_token.update(token=tk, fetched_at=time.time())
    return tk


def clm_get(path: str) -> dict:
    """GET احرازشده از CLM — با تلاش مجدد یک‌باره پس از ورود مجدد."""
    if not _stage_token["token"] or _token_expiry(_stage_token["token"]) < time.time() + 60:
        _login()
    r = httpx.get(f"{CLM_BASE_URL}{path}", headers={"X-Auth-Token": _stage_token["token"]},
                  timeout=CLM_TIMEOUT)
    if r.status_code == 401:
        _login()
        r = httpx.get(f"{CLM_BASE_URL}{path}", headers={"X-Auth-Token": _stage_token["token"]},
                      timeout=CLM_TIMEOUT)
    r.raise_for_status()
    return r.json()


def clm_ping() -> dict:
    """تست اتصال — فقط سلامت و نسخه، بدون داده."""
    t0 = time.time()
    r = httpx.get(f"{CLM_BASE_URL}/openapi.json", timeout=CLM_TIMEOUT)
    r.raise_for_status()
    info = r.json().get("info", {})
    return {"ok": True, "version": info.get("version"), "latency_ms": int((time.time() - t0) * 1000),
            "title": info.get("title")}


def fetch_files() -> list[dict]:
    d = clm_get("/api/clm/files")
    return d if isinstance(d, list) else d.get("files", d.get("items", []))


def fetch_alerts() -> list[dict]:
    d = clm_get("/api/clm/alerts")
    return d.get("alerts", []) if isinstance(d, dict) else d


def sync_contracts(db: Session, user: str = "سیستم") -> dict:
    """همگام‌سازی پرونده‌های قرارداد با CLM — نگاشت وضعیت، نسخه معتبر، سررسید و تعهد.
    خروجی: گزارش اتصال + پرونده‌های نگاشت‌شده + مغایرت‌ها + هشدارها. در قطعی، آخرین وضعیت باقی می‌ماند."""
    t0 = time.time()
    try:
        files = fetch_files()
        alerts = fetch_alerts()
    except (httpx.HTTPError, CLMUnavailable) as e:
        return {"connected": False, "error": f"اتصال به CLM برقرار نشد: {e.__class__.__name__}",
                "note": "آخرین وضعیت معتبر ثبت‌شده نمایش داده می‌شود — داده قدیمی وضعیت لحظه‌ای تلقی نمی‌شود (SRS فصل ۸)"}
    latency = int((time.time() - t0) * 1000)

    contracts = db.query(ContractRef).filter(ContractRef.valid == True).all()  # noqa: E712
    # نگاشت بر اساس نوع قرارداد: اجاره زمین ↔ rent، تأمین ↔ first supply-ish، پیمان ↔ pfi/contract
    kind_ctype = {"اجاره زمین": "rent", "تأمین": ["supply", "pfi", "nda"], "پیمان خدمت": ["contract", "car_sale"]}
    mapped, drift = [], []
    for c in contracts:
        want = kind_ctype.get(c.kind, [])
        f = next((x for x in files if x.get("ctype") in (want if isinstance(want, list) else [want])), None)
        if not f:
            continue
        clm_stage = STAGE_MAP.get(f.get("status"), c.stage)
        rec = {
            "our_contract": c.code, "clm_file": f.get("code"), "title": f.get("title"),
            "counterparty": f.get("counterparty"), "clm_status": f.get("status"),
            "clm_stage_fa": clm_stage, "stage_index": f.get("stage"), "stages_total": f.get("stages_total", 8),
            "amount_rial": int(f.get("amount") or 0), "end_date": f.get("end_date") or "—",
            "days_left": f.get("days_left"), "risk_level": f.get("risk_level"),
            "versions": f.get("versions"), "obligations_overdue": f.get("obligations_overdue"),
        }
        # ثبت نسخه معتبر + وضعیت روی ارجاع محلی — پیش‌نویس/منقضی معتبر نیست (OPS-03)
        c.clm_code = f.get("code")
        c.clm_status = f.get("status")
        c.clm_stage = clm_stage
        c.clm_amount_rial = int(f.get("amount") or 0)
        c.clm_renew_due = f.get("end_date") or c.renew_due
        c.clm_synced_at = datetime.now(timezone.utc).isoformat()
        if c.kind == "اجاره زمین" and rec["amount_rial"] and rec["amount_rial"] != c.annual_rent_rial:
            rec["drift"] = (f"مغایرت مبلغ: CLM {rec['amount_rial']:,} ↔ محلی {c.annual_rent_rial:,} ریال"
                            .replace(",", "٬"))
            drift.append(rec["drift"])
        if f.get("obligations_overdue"):
            drift.append(f"{c.code}: {f['obligations_overdue']} تعهد معوق در CLM — رسیدگی لازم")
        mapped.append(rec)
        db.add(IntegrationEvent(direction="in", service="clm", type="contract.sync",
                                uid=f"clm-sync-{f.get('code')}-{int(t0)}",
                                payload=json.dumps(rec, ensure_ascii=False), status="done", attempts=1))
    db.commit()
    db.add(SystemLog(ts="همین حالا", username=user, event="همگام‌سازی قراردادها با CLM",
                     ref=f"{len(mapped)} پرونده • {latency}ms"))
    db.commit()
    return {"connected": True, "latency_ms": latency, "files_total": len(files),
            "mapped": mapped, "drifts": drift, "alerts": alerts[:8],
            "synced_at": datetime.now(timezone.utc).isoformat(),
            "note": "مراحل از هشت مرحله CLM خوانده شد — داده‌های ناهم‌سنگ برای رسیدگی جدا شدند"}
