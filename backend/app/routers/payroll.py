"""حقوق و جبران خدمات — موتور محاسبه با نرخ و کسر نسخه‌دار، تفکیک پیمانکار (PAY-01..06).
بستن حقوق مستقل از بستن حسابداری است؛ مدل هوش مصنوعی فرمول قانونی را تعیین نمی‌کند."""
import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_role
from ..models import Period, SystemLog, User, WorkLog
from ..models_v3 import (MachineService, OpenItem, PayrollRun, PayrollSlip,
                         UserPermission)
from ..services_v3 import post_entry

router = APIRouter(prefix="/api/payroll", tags=["payroll"])

RULES_VERSION = 1
INSURANCE_PCT = 7.0          # بیمه سهم کارگر — جدول مصوب سال/نوع رابطه کاری
TAX_PCT = 10.0               # مالیات ساده نمایشی — جدول مصوب جایگزین می‌شود
TAX_EXEMPT_RIAL = 100_000_000


def _can_view_payroll(user: User, db: Session) -> bool:
    if user.role in ("admin", "accountant"):
        return True
    return db.query(UserPermission).filter(UserPermission.user_id == user.id,
                                           UserPermission.set_code == "hr").count() > 0


@router.get("/runs")
def list_runs(db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    rows = db.query(PayrollRun).order_by(PayrollRun.id.desc()).all()
    return {"rows": [{"code": r.code, "period": r.period_code, "status_fa": STATUS_FA[r.status],
                      "gross_rial": r.gross_rial, "deductions_rial": r.deductions_rial,
                      "net_rial": r.net_rial, "rules_version": r.rules_version,
                      "slips": len(r.slips)} for r in rows],
            "note": "بستن حقوق مستقل از دوره حسابداری است — هر دو با کنترل خودشان بسته می‌شوند"}


STATUS_FA = {"calc": "محاسبه‌شده", "approved": "تأییدشده", "paid": "پرداخت‌شده", "partial": "پرداخت جزئی"}


@router.post("/runs/calc", status_code=201)
def calc_run(body: dict, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """محاسبه دوره حقوق از کارکردهای تأییدشده + پیش‌نمایش کسورات پیش از تأیید (PAY-02/03)."""
    period_code = body.get("period_code", "PER-1405-08")
    p = db.query(Period).filter(Period.code == period_code).first()
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "دوره یافت نشد")
    existing = db.query(PayrollRun).filter(PayrollRun.period_code == period_code,
                                           PayrollRun.status != "partial").first()
    if existing and existing.status in ("approved", "paid"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"دوره حقوق {existing.code} در وضعیت «{STATUS_FA[existing.status]}» است")
    logs = db.query(WorkLog).filter(WorkLog.period_code == period_code,
                                    WorkLog.status == "approved",
                                    WorkLog.worker_id != None).all()  # noqa: E711 — پیمانکار جدا می‌ماند
    if not logs:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "کارکرد تأییدشده‌ای برای این دوره وجود ندارد")
    if existing is None:
        seq = 1405 + db.query(PayrollRun).count() + 1
        existing = PayrollRun(code=f"PR-{seq}", period_code=period_code,
                              rules_version=RULES_VERSION, created_by=user.name)
        db.add(existing)
        db.flush()
    for slip in existing.slips:
        db.delete(slip)
    db.flush()
    by_worker: dict[int, int] = {}
    for l in logs:
        by_worker[l.worker_id] = by_worker.get(l.worker_id, 0) + l.total_rial
    gross = ded = 0
    for wid, amount in by_worker.items():
        w = db.get(User, wid)
        insurance = int(amount * INSURANCE_PCT / 100)
        tax = int(amount * TAX_PCT / 100) if amount > TAX_EXEMPT_RIAL else 0
        net = amount - insurance - tax
        existing.slips.append(PayrollSlip(worker_id=wid, worker_name=w.name if w else "—",
                                          gross_rial=amount, deductions_rial=insurance + tax,
                                          net_rial=net, status="calc",
                                          breakdown=json.dumps({"مزد": amount, "بیمه": insurance, "مالیات": tax},
                                                               ensure_ascii=False)))
        gross += amount
        ded += insurance + tax
    existing.gross_rial = gross
    existing.deductions_rial = ded
    existing.net_rial = gross - ded
    existing.status = "calc"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="محاسبه دوره حقوق", ref=existing.code))
    db.commit()
    return {"code": existing.code, "message": f"پیش‌نمایش حقوق {existing.code} آماده است — {len(by_worker)} فیش، خالص {existing.net_rial:,} ریال، نسخه قواعد {RULES_VERSION}".replace(",", "٬"),
            "net_rial": existing.net_rial}


@router.post("/runs/{code}/approve", status_code=201)
def approve_run(code: str, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """تأیید — جداسازی محاسبه، تأیید و آزادسازی پرداخت (PAY-04)."""
    run = db.query(PayrollRun).filter(PayrollRun.code == code).first()
    if not run:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "دوره حقوق یافت نشد")
    if run.status != "calc":
        raise HTTPException(status.HTTP_409_CONFLICT, f"تأیید فقط برای وضعیت محاسبه‌شده مجاز است (فعلی: {STATUS_FA[run.status]})")
    run.status = "approved"
    for s in run.slips:
        s.status = "approved"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تأیید دوره حقوق", ref=code))
    db.commit()
    return {"message": f"دوره حقوق {code} تأیید شد — آماده آزادسازی پرداخت گروهی"}


@router.post("/runs/{code}/pay", status_code=201)
def pay_run(code: str, body: dict, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """پرداخت گروهی — سند حسابداری حقوق ثبت می‌شود؛ پرداخت ناموفق در سطح نفر پیگیری می‌شود (PAY-04/05)."""
    run = db.query(PayrollRun).filter(PayrollRun.code == code).first()
    if not run:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "دوره حقوق یافت نشد")
    if run.status != "approved":
        raise HTTPException(status.HTTP_409_CONFLICT, "پرداخت فقط پس از تأیید دوره حقوق مجاز است")
    fail_names = set(body.get("fail_worker_names", []))  # شبیه‌سازی پرداخت ناموفق برای سناریوی عملیاتی
    paid = failed = 0
    for s in run.slips:
        if s.worker_name in fail_names:
            s.status = "failed"
            s.failure_note = "خطای بانک — حساب مقصد نامعتبر (قابل تلاش مجدد)"
            failed += 1
            continue
        s.status = "paid"
        paid += 1
    # سند فقط برای اقلام پرداخت‌شده — سند همیشه متوازن می‌ماند؛ اقلام ناموفق برای تلاش مجدد می‌ماند
    paid_gross = sum(s.gross_rial for s in run.slips if s.status == "paid")
    paid_ded = sum(s.deductions_rial for s in run.slips if s.status == "paid")
    net_paid = sum(s.net_rial for s in run.slips if s.status == "paid")
    entry, existed = post_entry(
        db, event_type="wage", event_ref=run.code, extra_uid=f"pay:{paid}:{failed}",
        lines=[{"account_code": "511", "debit": paid_gross},
               {"account_code": "211", "credit": paid_ded},
               {"account_code": "101", "credit": net_paid}],
        period_code=run.period_code, memo=f"سند حقوق {run.code} — پرداخت {paid} نفر", user=user.name)
    run.status = "partial" if failed else "paid"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="پرداخت حقوق", ref=f"{code} ({paid} موفق/{failed} ناموفق)"))
    db.commit()
    return {"message": f"پرداخت {run.code}: {paid} موفق، {failed} ناموفق — سند {entry.code}"
                        + (" (سند قبلاً موجود بود — تکرار نشد)" if existed else "")
                        + (f" — ناموفق‌ها: {', '.join(s.worker_name for s in run.slips if s.status == 'failed')}" if failed else ""),
            "journal_code": entry.code, "paid": paid, "failed": failed}


@router.post("/runs/{code}/retry-failed", status_code=201)
def retry_failed(code: str, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    run = db.query(PayrollRun).filter(PayrollRun.code == code).first()
    if not run:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "دوره حقوق یافت نشد")
    retried = [s for s in run.slips if s.status == "failed"]
    if retried:
        g = sum(s.gross_rial for s in retried)
        d = sum(s.deductions_rial for s in retried)
        n = sum(s.net_rial for s in retried)
        post_entry(db, event_type="wage", event_ref=run.code, extra_uid=f"retry:{len(retried)}",
                   lines=[{"account_code": "511", "debit": g},
                          {"account_code": "211", "credit": d},
                          {"account_code": "101", "credit": n}],
                   period_code=run.period_code,
                   memo=f"تلاش مجدد پرداخت {run.code} — {len(retried)} فیش", user=user.name)
    for s in retried:
        s.status = "paid"
        s.failure_note = ""
    if retried and run.status == "partial":
        run.status = "paid"
    db.commit()
    return {"message": f"تلاش مجدد انجام شد — {len(retried)} فیش پرداخت شد"}


@router.get("/slips")
def slips(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """فیش‌ها — دسترسی بر اساس مجوز hr/مالی با محدوده؛ کارگر فقط فیش خودش را می‌بیند."""
    if user.role == "worker":
        rows = db.query(PayrollSlip).filter(PayrollSlip.worker_id == user.id).all()
        perms = ["فیش شخصی"]
    elif _can_view_payroll(user, db):
        rows = db.query(PayrollSlip).all()
        hr_scope = db.query(UserPermission).filter(UserPermission.user_id == user.id,
                                                   UserPermission.set_code == "hr").first()
        perms = [f"مجوز hr — محدوده: {hr_scope.scope_type}/{hr_scope.scope_value}"] if hr_scope else ["مجوز مالی کامل"]
    else:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "دسترسی به فیش حقوقی مجاز نیست — مجوز «منابع انسانی» لازم است")
    return {"perms": perms,
            "rows": [{"id": s.id, "worker": s.worker_name, "gross_rial": s.gross_rial,
                      "deductions_rial": s.deductions_rial, "net_rial": s.net_rial,
                      "status_fa": STATUS_FA[s.status], "failure_note": s.failure_note,
                      "breakdown": json.loads(s.breakdown or "{}"),
                      "run": s.run.code if s.run else "—"} for s in rows]}


# ─── پیمانکار و ماشین‌آلات — با حقوق کارکنان ادغام نمی‌شود (PAY-06) ───

@router.get("/machine-services")
def machine_services(db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant", "producer"))):
    rows = db.query(MachineService).order_by(MachineService.id).all()
    return {"rows": [{"code": s.code, "desc": s.desc, "party": s.party.name,
                      "hours": s.hours, "rate_rial": s.rate_rial, "total_rial": s.total_rial,
                      "status": s.status} for s in rows],
            "note": "هزینه پیمان به پرونده تولید منتسب ولی از حقوق کارکنان جداست"}


@router.post("/machine-services/{code}/invoice", status_code=201)
def invoice_machine(code: str, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    s = db.query(MachineService).filter(MachineService.code == code).first()
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "خدمات ماشین یافت نشد")
    if s.status != "صورتحساب نشده":
        raise HTTPException(status.HTTP_409_CONFLICT, f"این خدمت در وضعیت «{s.status}» است — صورتحساب تکراری مجاز نیست")
    party = s.party
    s.status = "پرداختنی"
    seq = 400 + db.query(OpenItem).count() + 1
    db.add(OpenItem(code=f"AP-{seq}", kind="payable", party_id=party.id, ref=s.code,
                    amount_rial=s.total_rial, due_date="سررسید پیمان"))
    entry, existed = post_entry(
        db, event_type="contract", event_ref=s.code,
        lines=[{"account_code": "512", "debit": s.total_rial, "party_code": party.code},
               {"account_code": "211", "credit": s.total_rial, "party_code": party.code}],
        period_code="PER-1405-09", memo=f"صورتحساب پیمان {s.desc}", user=user.name)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="صورتحساب پیمانکار", ref=code))
    db.commit()
    return {"message": f"صورتحساب پیمان {s.code}: {s.total_rial:,} ریال پرداختنی شد — سند {entry.code}"
                       + (" (تکراری نبود)" if not existed else "") + " — جدا از حقوق کارکنان".replace(",", "٬"),
            "journal_code": entry.code}
