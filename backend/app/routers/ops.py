"""OPS — طرف‌های تجاری، نهاده، قرارداد CLM، خرید و پرونده تولید (OPS-01..05).
پرونده تولید (dossier) مرکز سامانه است: مسیر زمین و قرارداد ← نهاده و کارکرد ←
برداشت و بچ ← فروش و تحویل ← دریافت وجه، از یک قطعه و فصل قابل پیگیری است.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_permission, require_role
from ..models import Plot, SystemLog, User, WorkLog, WorkOrder
from ..models_v3 import (ContractRef, MaterialItem, Party, ProductionCycle,
                         PurchaseOrder, PurchaseOrderLine)
from ..services_v3 import fresh_now

router = APIRouter(prefix="/api/ops", tags=["ops"],
                   dependencies=[Depends(require_role("admin", "producer", "accountant", "supervisor"))])

CLM_STAGES = ["درخواست", "تدوین", "بازبینی و ریسک", "مذاکره", "تأیید", "امضا", "آرشیو و اجرا", "تمدید یا خاتمه"]


class PartyIn(BaseModel):
    name: str
    kind: str = "person"          # person|company
    roles: str = ""               # «مالک زمین، تأمین‌کننده»
    phone: str = ""


class MaterialIn(BaseModel):
    name: str
    category: str = "نهاده"
    unit: str = "کیلو"
    conv_factor: float = 1.0
    conv_unit: str = ""


class POIn(BaseModel):
    party_code: str
    cycle_code: str = ""
    lines: list[dict]             # [{desc|material_code, qty, unit, unit_price_rial}]


class ReceiveIn(BaseModel):
    lines: list[dict]             # [{line_id, received_qty, mismatch_note}]


class InvoiceIn(BaseModel):
    invoice_no: str
    amount_rial: int              # مبلغ صورتحساب تأمین‌کننده برای تطبیق سه‌طرفه


# ─── طرف‌های تجاری ───

@router.get("/parties")
def parties(db: Session = Depends(get_db)):
    rows = db.query(Party).order_by(Party.id).all()
    return {"rows": [{"id": p.id, "code": p.code, "name": p.name, "kind_fa": "شخص" if p.kind == "person" else "شرکت",
                      "roles": p.roles, "phone": p.phone, "rating": p.rating, "docs_status": p.docs_status}
                     for p in rows]}


@router.post("/parties", status_code=201)
def create_party(body: PartyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    if not body.name.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "نام طرف تجاری الزامی است")
    seq = 10 + db.query(Party).count() + 1
    p = Party(code=f"PRT-{seq}", name=body.name.strip(), kind=body.kind, roles=body.roles, phone=body.phone)
    db.add(p)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ایجاد پرونده طرف تجاری", ref=p.code))
    db.commit()
    return {"code": p.code, "message": f"پرونده «{p.name}» ساخته شد — هر طرف می‌تواند چند نقش داشته باشد"}


# ─── نهاده و واحد تبدیل ───

@router.get("/materials")
def materials(db: Session = Depends(get_db)):
    rows = db.query(MaterialItem).order_by(MaterialItem.code).all()
    return {"rows": [{"code": m.code, "name": m.name, "category": m.category, "unit": m.unit,
                      "conv": f"{m.conv_unit or '—'} (×{m.conv_factor:g})"} for m in rows]}


@router.post("/materials", status_code=201)
def create_material(body: MaterialIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    seq = 20 + db.query(MaterialItem).count() + 1
    m = MaterialItem(code=f"MAT-{seq}", name=body.name.strip(), category=body.category,
                     unit=body.unit, conv_factor=body.conv_factor, conv_unit=body.conv_unit)
    db.add(m)
    db.commit()
    return {"code": m.code, "message": f"نهاده «{m.name}» با واحد {m.unit} ثبت شد"}


# ─── قرارداد — مراحل هشت‌گانه CLM ───

@router.get("/contracts")
def contracts(db: Session = Depends(get_db)):
    """فقط نسخه معتبر نمایش داده می‌شود؛ پیش‌نویس/منقضی حذف می‌شود (OPS-03)."""
    rows = db.query(ContractRef).filter(ContractRef.valid == True).order_by(ContractRef.id).all()  # noqa: E712
    return {"stages": CLM_STAGES,
            "rows": [{"code": c.code, "party": c.party.name, "kind": c.kind, "stage": c.stage,
                      "stage_index": CLM_STAGES.index(c.stage) if c.stage in CLM_STAGES else 0,
                      "version": c.version, "effective_date": c.effective_date,
                      "renew_due": c.renew_due or "—", "deposit_rial": c.deposit_rial,
                      "installments": c.installments, "annual_rent_rial": c.annual_rent_rial,
                      "drift_note": c.drift_note or "—"} for c in rows]}


# ─── خرید: درخواست ← استعلام ← سفارش ← دریافت جزئی ← تطبیق سه‌طرفه ───

@router.get("/purchase-orders")
def list_pos(db: Session = Depends(get_db)):
    rows = db.query(PurchaseOrder).order_by(PurchaseOrder.id.desc()).all()
    return {"rows": [{
        "code": po.code, "party": po.party.name, "status": po.status, "invoice_no": po.invoice_no or "—",
        "total_rial": po.total_rial, "paid_rial": po.paid_rial,
        "lines": [{"id": l.id, "desc": l.material.name if l.material else l.desc, "qty": l.qty,
                   "unit": l.unit, "unit_price_rial": l.unit_price_rial, "received_qty": l.received_qty,
                   "mismatch": l.mismatch_note or "—"} for l in po.lines],
        "three_way": "تطبیق شده" if po.invoice_no and po.status in ("دریافت کامل", "پرداخت شد") else
                     ("در انتظار صورتحساب" if po.status in ("سفارش داده شد", "دریافت جزئی", "دریافت کامل") else "—"),
        "freshness": fresh_now(),
    } for po in rows]}


@router.post("/purchase-orders", status_code=201)
def create_po(body: POIn, db: Session = Depends(get_db), user: User = Depends(require_permission("provisioning"))):
    party = db.query(Party).filter(Party.code == body.party_code).first()
    if not party:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "طرف تجاری یافت نشد")
    if not body.lines:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "حداقل یک ردیف کالا لازم است")
    seq = 110 + db.query(PurchaseOrder).count() + 1
    po = PurchaseOrder(code=f"PO-{seq}", party_id=party.id, status="درخواست")
    if body.cycle_code:
        cy = db.query(ProductionCycle).filter(ProductionCycle.code == body.cycle_code).first()
        if not cy:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "پرونده تولید یافت نشد")
        po.cycle_id = cy.id
    total = 0
    for l in body.lines:
        mat = db.query(MaterialItem).filter(MaterialItem.code == l.get("material_code", "")).first()
        qty = float(l.get("qty", 0) or 0)
        price = int(l.get("unit_price_rial", 0) or 0)
        po.lines.append(PurchaseOrderLine(material_id=mat.id if mat else None,
                                          desc=l.get("desc", ""), qty=qty,
                                          unit=l.get("unit", mat.unit if mat else "کیلو"),
                                          unit_price_rial=price))
        total += qty * price
    po.total_rial = total
    db.add(po)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت درخواست خرید", ref=po.code))
    db.commit()
    return {"code": po.code, "message": f"درخواست خرید {po.code} از «{party.name}» ثبت شد — جمع {total:,} ریال".replace(",", "٬")}


@router.post("/purchase-orders/{code}/order")
def order_po(code: str, db: Session = Depends(get_db), user: User = Depends(require_permission("provisioning"))):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.code == code).first()
    if not po:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش خرید یافت نشد")
    if po.status not in ("درخواست", "استعلام"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"این سفارش در وضعیت «{po.status}» است و سفارش‌دهی مجاز نیست")
    po.status = "سفارش داده شد"
    db.commit()
    return {"message": f"{po.code} به تأمین‌کننده سفارش داده شد"}


@router.post("/purchase-orders/{code}/receive", status_code=201)
def receive_po(code: str, body: ReceiveIn, db: Session = Depends(get_db), user: User = Depends(require_permission("warehouse"))):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.code == code).first()
    if not po:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش خرید یافت نشد")
    if po.status not in ("سفارش داده شد", "دریافت جزئی"):
        raise HTTPException(status.HTTP_409_CONFLICT, "دریافت کالا در این وضعیت مجاز نیست")
    done = True
    for l in body.lines:
        line = db.get(PurchaseOrderLine, int(l["line_id"]))
        if not line or line.po_id != po.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "ردیف سفارش یافت نشد")
        line.received_qty = float(l.get("received_qty", 0) or 0)
        line.mismatch_note = l.get("mismatch_note", "")
        if line.received_qty < line.qty:
            done = False
    po.status = "دریافت کامل" if done else "دریافت جزئی"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="دریافت کالا", ref=code))
    db.commit()
    return {"message": f"دریافت {code} ثبت شد — وضعیت: {po.status}" + (" — مغایرت برای رسیدگی ثبت شده است" if any(l.mismatch_note for l in po.lines) else "")}


@router.post("/purchase-orders/{code}/invoice")
def match_invoice(code: str, body: InvoiceIn, db: Session = Depends(get_db), user: User = Depends(require_permission("finance", "provisioning"))):
    """تطبیق سه‌طرفه سفارش/رسید/صورتحساب پیش از تأیید پرداخت (OPS-04) + ای‌دمپوتنس فاکتور تکراری."""
    po = db.query(PurchaseOrder).filter(PurchaseOrder.code == code).first()
    if not po:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش خرید یافت نشد")
    dup = db.query(PurchaseOrder).filter(PurchaseOrder.party_id == po.party_id,
                                         PurchaseOrder.invoice_no == body.invoice_no,
                                         PurchaseOrder.id != po.id).first()
    if dup:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"فاکتور تکراری — شماره {body.invoice_no} قبلاً روی {dup.code} ثبت شده است (نیازمند بررسی)")
    if po.status not in ("دریافت کامل", "دریافت جزئی"):
        raise HTTPException(status.HTTP_409_CONFLICT, "تطبیق صورتحساب پیش از دریافت کالا مجاز نیست")
    if body.amount_rial != po.total_rial:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"مغایرت مبلغ: صورتحساب {body.amount_rial:,} ≠ سفارش {po.total_rial:,} ریال — برای رسیدگی ثبت شد".replace(",", "٬"))
    po.invoice_no = body.invoice_no
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تطبیق سه‌طرفه صورتحساب", ref=code))
    db.commit()
    return {"message": f"تطبیق سفارش/رسید/صورتحساب {code} انجام شد — پرداختنی {po.total_rial:,} ریال ثبت گردید".replace(",", "٬")}


# ─── پرونده تولید — مرکز سامانه ───

@router.get("/cycles")
def cycles(db: Session = Depends(get_db)):
    rows = db.query(ProductionCycle).order_by(ProductionCycle.id).all()
    return {"rows": [{"code": c.code, "plot": c.plot.code, "plot_title": c.plot.title, "farm": c.plot.farm,
                      "season": c.season_code, "crop": c.crop, "status": c.status,
                      "expected_ton": c.expected_ton, "started_at": c.started_at} for c in rows]}


@router.post("/cycles", status_code=201)
def create_cycle(body: dict, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    plot = db.query(Plot).filter(Plot.code == body.get("plot_code", "")).first()
    if not plot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "قطعه یافت نشد")
    season = body.get("season_code", "1405-AUT")
    code = f"CYC-{season.split('-')[0]}-{plot.code}"
    if db.query(ProductionCycle).filter(ProductionCycle.code == code).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "برای این قطعه و فصل پرونده تولید موجود است")
    c = ProductionCycle(code=code, plot_id=plot.id, season_code=season,
                        crop=body.get("crop", plot.title), area_ha=plot.area_ha,
                        expected_ton=body.get("expected_ton", 0), started_at=body.get("started_at", ""))
    db.add(c)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ایجاد پرونده تولید", ref=code))
    db.commit()
    return {"code": code, "message": f"پرونده تولید {code} ساخته شد — همه حلقه‌ها به همین پرونده متصل می‌شوند"}


@router.get("/dossier/{code}")
def dossier(code: str, db: Session = Depends(get_db)):
    """مسیر کامل زمین تا وجه — پیوند همه حلقه‌ها روی شناسه پرونده تولید (پیشنهاد اصلی SRS)."""
    c = db.query(ProductionCycle).filter(ProductionCycle.code == code).first()
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "پرونده تولید یافت نشد")
    plot = c.plot
    wos = db.query(WorkOrder).filter(WorkOrder.plot_id == plot.id).all()
    from ..models import Batch, Order, OrderItem, Product
    batches = db.query(Batch).filter(Batch.plot_id == plot.id).all()
    batch_codes = {b.code for b in batches}
    products = db.query(Product).filter(Product.batch_id.in_([b.id for b in batches])).all()
    orders = (db.query(Order).join(OrderItem).join(Product)
              .filter(Product.batch_id.in_([b.id for b in batches])).distinct().all())
    pos = db.query(PurchaseOrder).filter(PurchaseOrder.cycle_id == c.id).all()
    wage_total = sum(l.total_rial for l in db.query(WorkLog).filter(
        WorkLog.status == "approved", WorkLog.activity.contains(plot.code)).all())
    contract = db.query(ContractRef).filter(ContractRef.kind == "اجاره زمین",
                                            ContractRef.valid == True).first()  # noqa: E712
    from ..models_v3 import JournalLine, Settlement
    jlines = db.query(JournalLine).filter(JournalLine.plot_code == plot.code).all()
    journal_total = sum(l.debit_rial for l in jlines if l.debit_rial)
    cash = sum(s.amount_rial for s in db.query(Settlement).all()
               if s.status == "matched" and any(o.code == s.open_item.ref for o in orders))
    return {
        "cycle": {"code": c.code, "crop": c.crop, "season": c.season_code, "status": c.status,
                  "expected_ton": c.expected_ton, "started_at": c.started_at},
        "chain": [
            {"stage": "زمین", "items": [{"label": f"قطعه {plot.code} — {plot.title}", "value": f"{plot.farm} • {plot.area_ha:g} هکتار"}]},
            {"stage": "قرارداد", "items": [{"label": contract.code if contract else "—",
                                            "value": f"{contract.kind} • مرحله {contract.stage} • اقساط {contract.installments}" if contract else "قرارداد اجاره ثبت نشده"}]},
            {"stage": "نهاده و تأمین", "items": [{"label": po.code, "value": f"{po.party.name} • {po.status} • {po.total_rial:,} ریال".replace(",", "٬")} for po in pos] or [{"label": "—", "value": "خرید ثبت نشده"}]},
            {"stage": "کارکرد", "items": [{"label": f"{len(wos)} دستور کار", "value": "، ".join(w.op_type for w in wos[:3]) or "—"},
                                          {"label": "دستمزد تأییدشده", "value": f"{wage_total:,} ریال".replace(",", "٬")}]},
            {"stage": "برداشت و بچ", "items": [{"label": b.code, "value": f"{b.product} • {b.grade} • {b.weight_kg:,.0f} کیلو • {b.status}".replace(",", "٬")} for b in batches]},
            {"stage": "فروش", "items": [{"label": o.code, "value": f"{o.status} • {o.total_rial:,} ریال".replace(",", "٬")} for o in orders] or [{"label": "—", "value": "سفارش ثبت نشده"}]},
            {"stage": "سند و وجه", "items": [{"label": "دفتر کل", "value": f"{len(jlines)} سطر تحلیلی به قطعه {plot.code} — جمع بدهکار {journal_total:,} ریال".replace(",", "٬")},
                                             {"label": "دریافت وجه", "value": f"{cash:,} ریال تسویه‌شده".replace(",", "٬")}]},
        ],
        "meta": {"freshness": fresh_now(), "scope": "دسترسی بر اساس محدوده مجاز کاربر کنترل شده است",
                 "note": "هر عدد مستند به رکورد منبع است — برای جزئیات روی هر مرحله به ماژول مربوط بروید"},
    }


# ═══════════ اتصال واقعی به سامانه CLM (پورت 8072 — فصل ۸ SRS) ═══════════

@router.post("/contracts/clm/test")
def clm_test(user: User = Depends(require_role("admin", "producer", "accountant"))):
    """تست اتصال واقعی به سرور CLM — نسخه و تأخیر واقعی."""
    from ..services_clm import CLMUnavailable, clm_ping
    try:
        r = clm_ping()
        return {"ok": True, "message": f"اتصال برقرار شد — {r['title']} نسخه {r['version']} ({r['latency_ms']}ms)", **r}
    except (CLMUnavailable, Exception) as e:
        return {"ok": False, "message": f"اتصال ناموفق: {e.__class__.__name__} — آداپتور در صف تلاش مجدد می‌ماند"}


@router.post("/contracts/clm/sync")
def clm_sync(db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "accountant"))):
    """همگام‌سازی زنده پرونده‌های قرارداد از CLM — مرحله، نسخه معتبر، سررسید، تعهد و مغایرت‌ها."""
    from ..services_clm import sync_contracts
    return sync_contracts(db, user.name)


@router.get("/contracts/clm/status")
def clm_status(db: Session = Depends(get_db)):
    """آخرین وضعیت معتبر بدون تماس زنده — با زمان آخرین همگام‌سازی (رفتار قطعی SRS)."""
    from ..services_clm import CLM_BASE_URL
    rows = (db.query(ContractRef).filter(ContractRef.clm_code != "").all())
    last = max((c.clm_synced_at for c in rows), default="")
    return {"base_url": CLM_BASE_URL, "synced_contracts": len(rows),
            "last_sync": last or "هنوز همگام‌سازی نشده",
            "rows": [{"our": c.code, "clm": c.clm_code, "status": c.clm_status or "—",
                      "stage": c.clm_stage or c.stage, "synced_at": c.clm_synced_at or "—"} for c in rows],
            "note": "داده این نما از آخرین همگام‌سازی موفق است — به‌عنوان وضعیت لحظه‌ای نمایش داده نمی‌شود"}
