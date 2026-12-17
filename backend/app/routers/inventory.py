"""انبار و بچ — وضعیت‌های موجودی، حرکت‌ها، تفکیک/تجمیع/تبدیل، قرنطینه و فراخوان (OPS-06/07/09)."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import Batch, Product, SortRecord, SystemLog, User
from ..models_v3 import BatchLineage, InventoryMovement, InventoryState, Shipment
from ..services_v3 import (ensure_inventory_state, merge_batches,
                           move_inventory, split_batch, sync_product_stock,
                           transform_batch)

router = APIRouter(prefix="/api/inventory", tags=["inventory"],
                   dependencies=[Depends(require_role("admin", "producer", "supervisor"))])


class BatchIn(BaseModel):
    product: str
    plot_code: str
    grade: str = "درجه یک"
    weight_kg: float = 0
    harvest_date: str = ""


class QtyIn(BaseModel):
    qty_kg: float
    reason: str = ""
    ref: str = ""


class SplitIn(BaseModel):
    parts: list[dict]     # [{weight_kg, grade, note}]


class MergeIn(BaseModel):
    source_codes: list[str]
    target_code: str


def _state_out(db: Session, b: Batch) -> dict:
    st = ensure_inventory_state(db, b.id)
    return {"code": b.code, "product": b.product, "grade": b.grade, "status": b.status,
            "harvest_date": b.harvest_date, "plot": b.plot.code,
            "physical_kg": st.physical_kg, "reserved_kg": st.reserved_kg,
            "quarantine_kg": st.quarantine_kg, "unsellable_kg": st.unsellable_kg,
            "free_kg": st.free_kg, "sell_by": st.sell_by or "—"}


@router.get("/batches")
def batches(db: Session = Depends(get_db)):
    rows = db.query(Batch).order_by(Batch.id).all()
    return {"rows": [_state_out(db, b) for b in rows],
            "legend": "آزاد = قابل فروش • رزروشده در «رزرو» • قرنطینه تا تعیین تکلیف کیفیت قابل فروش نیست"}


@router.post("/batches", status_code=201)
def create_batch(body: BatchIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "supervisor"))):
    from ..models import Plot
    plot = db.query(Plot).filter(Plot.code == body.plot_code).first()
    if not plot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "قطعه یافت نشد")
    if body.weight_kg <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "وزن بچ باید مثبت باشد")
    seq = 1405000 + db.query(Batch).count() + 1
    b = Batch(code=f"B-{seq}", product=body.product, plot_id=plot.id, grade=body.grade,
              weight_kg=body.weight_kg, status="آزاد", harvest_date=body.harvest_date)
    db.add(b)
    db.flush()
    ensure_inventory_state(db, b.id)  # از صفر — ورود اولیه با حرکت «in» ثبت می‌شود تا موجودی دوبار جمع نشود
    move_inventory(db, b.id, "in", body.weight_kg, ref="create", reason="ثبت بچ جدید", actor=user.name)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت بچ جدید", ref=b.code))
    db.commit()
    return {"code": b.code, "message": f"بچ {b.code} با {body.weight_kg:g} کیلو ثبت و وارد انبار شد"}


@router.post("/batches/{code}/reserve")
def reserve(code: str, body: QtyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "supervisor"))):
    """رزرو از مرجع واحد موجودی — درخواست بیش از آزاد با 409 رد می‌شود (ضد فروش مازاد)."""
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    if b.status == "قرنطینه":
        raise HTTPException(status.HTTP_409_CONFLICT, "بچ قرنطینه‌شده قابل رزرو نیست")
    if body.qty_kg <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "مقدار رزرو باید مثبت باشد")
    try:
        move_inventory(db, b.id, "reserve", body.qty_kg, ref=body.ref, actor=user.name)
        sync_product_stock(db, b.id)
        b.status = "رزرو شده"
        db.commit()
    except PermissionError as e:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    st = ensure_inventory_state(db, b.id)
    return {"message": f"{body.qty_kg:g} کیلو از {b.code} رزرو شد — آزاد: {st.free_kg:g} کیلو"}


@router.post("/batches/{code}/release")
def release(code: str, body: QtyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "supervisor"))):
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    move_inventory(db, b.id, "release", body.qty_kg, ref=body.ref, actor=user.name)
    sync_product_stock(db, b.id)
    st = ensure_inventory_state(db, b.id)
    if st.reserved_kg == 0 and b.status == "رزرو شده":
        b.status = "آزاد"
    db.commit()
    return {"message": f"{body.qty_kg:g} کیلو از رزرو {b.code} آزاد شد — آزاد: {st.free_kg:g} کیلو"}


@router.post("/batches/{code}/adjust", status_code=201)
def adjust(code: str, body: QtyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    """تعدیل فیزیکی — فقط با دلیل ثبت می‌شود و در حرکت‌ها ردپا دارد."""
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    try:
        move_inventory(db, b.id, "adjust", abs(body.qty_kg), ref=body.ref,
                       reason=body.reason, actor=user.name)
        sync_product_stock(db, b.id)
        db.commit()
    except ValueError as e:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    return {"message": f"تعدیل {b.code} با دلیل «{body.reason}» ثبت شد"}


@router.post("/batches/{code}/quarantine", status_code=201)
def quarantine(code: str, body: QtyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "supervisor"))):
    """قرنطینه با تأیید مسئول کیفیت — فروش بچ متوقف می‌شود (OPS-07/09)."""
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    if not body.reason.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "قرنطینه بدون دلیل کیفیت مجاز نیست")
    st = ensure_inventory_state(db, b.id)
    qty = min(body.qty_kg or st.free_kg, st.free_kg)
    if qty <= 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "موجودی آزادی برای قرنطینه وجود ندارد")
    move_inventory(db, b.id, "quarantine", qty, ref=body.ref, reason=body.reason, actor=user.name)
    sync_product_stock(db, b.id)
    b.status = "قرنطینه"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="قرنطینه بچ", ref=code, status="توقف فروش"))
    db.commit()
    return {"message": f"{qty:g} کیلو از {b.code} قرنطینه شد — فروش متوقف؛ فراخوان متأثران در دسترس است"}


@router.post("/batches/{code}/release-quarantine")
def release_quarantine(code: str, body: QtyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    move_inventory(db, b.id, "release_quarantine", abs(body.qty_kg), ref=body.ref,
                   reason=body.reason or "تأیید کیفیت", actor=user.name)
    sync_product_stock(db, b.id)
    st = ensure_inventory_state(db, b.id)
    if st.quarantine_kg == 0 and b.status == "قرنطینه":
        b.status = "آزاد"
    db.commit()
    return {"message": f"قرنطینه {b.code} پس از تأیید کیفیت آزاد شد — آزاد: {st.free_kg:g} کیلو"}


@router.post("/batches/{code}/split", status_code=201)
def split(code: str, body: SplitIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "supervisor"))):
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    try:
        children = split_batch(db, b, body.parts, actor=user.name)
        db.commit()
    except ValueError as e:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    return {"message": f"{b.code} به {len(children)} زیربچ تفکیک شد — تطبیق وزن: درست",
            "children": [c.code for c in children]}


@router.post("/batches/merge", status_code=201)
def merge(body: MergeIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    sources = db.query(Batch).filter(Batch.code.in_(body.source_codes)).all()
    target = db.query(Batch).filter(Batch.code == body.target_code).first()
    if len(sources) < 2 or not target:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "حداقل دو بچ منبع و یک بچ هدف لازم است")
    merge_batches(db, sources, target, actor=user.name)
    db.commit()
    return {"message": f"{len(sources)} بچ در {target.code} تجمیع شد — جمع {target.weight_kg:g} کیلو"}


@router.post("/batches/{code}/transform", status_code=201)
def transform(code: str, body: QtyIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "supervisor"))):
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    if body.qty_kg <= 0 or body.qty_kg > b.weight_kg:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "وزن تبدیل نامعتبر است")
    child = transform_batch(db, b, body.qty_kg, actor=user.name)
    db.commit()
    return {"message": f"تبدیل {b.code} به بسته انجام شد — خروجی {child.code} با {child.weight_kg:g} کیلو"}


@router.get("/batches/{code}/lineage")
def lineage(code: str, db: Session = Depends(get_db)):
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    as_parent = db.query(BatchLineage).filter(BatchLineage.parent_id == b.id).all()
    as_child = db.query(BatchLineage).filter(BatchLineage.child_id == b.id).all()
    children = [db.get(Batch, l.child_id) for l in as_parent]
    parents = [db.get(Batch, l.parent_id) for l in as_child]
    return {"batch": b.code, "parents": [{"code": p.code, "kind": l.kind, "qty_kg": l.qty_kg}
                                         for p, l in zip(parents, as_child)],
            "children": [{"code": c.code, "kind": l.kind, "qty_kg": l.qty_kg, "note": l.note}
                         for c, l in zip(children, as_parent)]}


@router.get("/batches/{code}/movements")
def movements(code: str, db: Session = Depends(get_db)):
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    rows = db.query(InventoryMovement).filter(InventoryMovement.batch_id == b.id).order_by(InventoryMovement.id.desc()).all()
    return {"rows": [{"kind": m.kind, "qty_kg": m.qty_kg, "ref": m.ref or "—",
                      "reason": m.reason or "—", "actor": m.actor} for m in rows]}


@router.get("/batches/{code}/recall")
def recall(code: str, db: Session = Depends(get_db)):
    """فراخوان: از بچ مسئله‌دار به سفارش‌ها و محموله‌های متأثر (OPS-09)."""
    b = db.query(Batch).filter(Batch.code == code).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "بچ یافت نشد")
    from ..models import Order, OrderItem
    orders = (db.query(Order).join(OrderItem).join(Product)
              .filter(Product.batch_id == b.id).distinct().all())
    shipments = db.query(Shipment).filter(Shipment.order_id.in_([o.id for o in orders])).all()
    return {"batch": {"code": b.code, "status": b.status, "product": b.product},
            "affected_orders": [{"code": o.code, "status": o.status, "total_rial": o.total_rial} for o in orders],
            "affected_shipments": [{"code": s.code, "status": s.status, "qty_kg": s.qty_kg} for s in shipments],
            "actions": "فروش بچ متوقف است — برای فراخوان رسمی، مسئول کیفیت تأیید و اطلاع‌رسانی به مشتریان متأثر ثبت می‌شود"}
