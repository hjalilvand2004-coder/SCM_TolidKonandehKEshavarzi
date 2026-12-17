"""خریدار — فروشگاه، سبد (رزرو مشترک)، سفارش‌ها، رهگیری بچ، حساب."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import (Batch, Order, OrderItem, Product, Reservation,
                      SortRecord, SystemLog, User)

router = APIRouter(prefix="/api/buyer", tags=["buyer"], dependencies=[Depends(require_role("buyer", "admin"))])


class CartIn(BaseModel):
    product_id: int


@router.get("/products")
def products(db: Session = Depends(get_db)):
    rows = db.query(Product).filter(Product.active == True).all()  # noqa: E712
    return {"products": [
        {"id": p.id, "name": p.name, "emoji": p.emoji, "price_rial": p.price_rial, "stock_kg": p.stock_kg,
         "batch_code": p.batch.code if p.batch else None, "grade": p.batch.grade if p.batch else "—",
         "low_stock": p.stock_kg <= 5}
        for p in rows
    ]}


@router.get("/cart")
def cart(db: Session = Depends(get_db), user: User = Depends(require_role("buyer", "admin"))):
    rows = db.query(Reservation).filter(Reservation.buyer_id == user.id, Reservation.status == "active").all()
    return {"items": [
        {"id": r.id, "code": r.code, "product": r.product.name, "batch_code": r.product.batch.code if r.product.batch else "—",
         "price_rial": r.product.price_rial, "qty_kg": r.qty_kg, "hours_left": r.hours_left}
        for r in rows
    ]}


@router.post("/cart/items", status_code=201)
def add_to_cart(body: CartIn, db: Session = Depends(get_db), user: User = Depends(require_role("buyer", "admin"))):
    p = db.get(Product, body.product_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "محصول یافت نشد")
    seq = 100 + db.query(Reservation).count() + 1
    r = Reservation(code=f"RSV-{seq}", buyer_id=user.id, product_id=p.id, qty_kg=min(5, p.stock_kg), hours_left=48, status="active")
    db.add(r)
    db.commit()
    return {"message": f"«{p.name}» به سبد اضافه شد — رزرو ۴۸ ساعته ({r.code}) فعال شد", "code": r.code}


@router.post("/cart/checkout")
def checkout(db: Session = Depends(get_db), user: User = Depends(require_role("buyer", "admin"))):
    items = db.query(Reservation).filter(Reservation.buyer_id == user.id, Reservation.status == "active").all()
    if not items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "سبد خالی است")
    total = sum(i.product.price_rial for i in items)
    seq = 100 + db.query(Order).count() + 1
    o = Order(code=f"SO-{seq}", buyer_id=user.id, channel="shop", total_rial=total, status="processing")
    for i in items:
        o.items.append(OrderItem(order_id=o.id, product_id=i.product_id, qty=1, price_rial=i.product.price_rial))
        i.status = "converted"
    db.add(o)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="ثبت سفارش فروشگاه", ref=o.code))
    db.commit()
    return {"message": f"پرداخت نمایشی انجام شد — سفارش {o.code} ثبت و رزروها به سفارش تبدیل شدند", "order_code": o.code}


@router.get("/orders")
def orders(db: Session = Depends(get_db), user: User = Depends(require_role("buyer", "admin"))):
    rows = db.query(Order).filter(Order.buyer_id == user.id).order_by(Order.id.desc()).all()
    status_fa = {"pending_payment": "در انتظار پرداخت", "processing": "آماده‌سازی", "shipping": "در حمل", "delivered": "تحویل‌شده", "return_requested": "درخواست مرجوعی"}
    return {
        "kpis": [
            {"label": "سفارش‌های این ماه", "value": len(rows), "hint": f"{sum(1 for o in rows if o.status == 'delivered')} تحویل‌شده", "tone": "grad"},
            {"label": "مبلغ این ماه", "value": f"{sum(o.total_rial for o in rows):,}".replace(",", "٬"), "hint": "ریال", "tone": "grad"},
            {"label": "تحویل به‌موقع", "value": "۱۰۰٪", "hint": "سفارش‌های شما", "tone": "grn"},
            {"label": "مرجوعی", "value": sum(1 for o in rows if o.status == "return_requested"), "hint": "در انتظار تأیید کیفیت", "tone": "amb"},
        ],
        "orders": [
            {"code": o.code, "date": o.created_at.strftime("۲۰ آذر") if o.code == "SO-219" else (o.created_at.strftime("%m/%d") if o.created_at else "—"),
             "items": ", ".join(i.product.name for i in o.items), "total_rial": o.total_rial,
             "status": o.status, "status_fa": status_fa[o.status], "can_return": o.status == "delivered"}
            for o in rows
        ],
    }


@router.post("/orders/{code}/return-request")
def return_request(code: str, db: Session = Depends(get_db), user: User = Depends(require_role("buyer", "admin"))):
    o = db.query(Order).filter(Order.code == code, Order.buyer_id == user.id).first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش یافت نشد")
    if o.status != "delivered":
        raise HTTPException(status.HTTP_409_CONFLICT, "فقط سفارش تحویل‌شده قابل مرجوع است")
    o.status = "return_requested"
    db.add(SystemLog(ts="همین حالا", username=user.name, event="درخواست مرجوعی", ref=code))
    db.commit()
    return {"message": f"درخواست مرجوعی {code} ثبت شد — در انتظار تأیید کیفیت"}


@router.get("/account")
def account(db: Session = Depends(get_db), user: User = Depends(require_role("buyer", "admin"))):
    rows = db.query(Reservation).filter(Reservation.buyer_id == user.id).order_by(Reservation.id.desc()).all()
    st = {"active": "فعال", "converted": "به سفارش تبدیل شد", "expired": "منقضی — آزاد شد"}
    return {
        "name": user.name,
        "sums": [
            {"label": "حساب خریدار", "value": user.name, "hint": "تأییدشده ✅"},
            {"label": "سقف وزنی لحظه‌ای", "value": "۵۰ کیلو"},
            {"label": "رزرو فعال", "value": sum(1 for r in rows if r.status == "active")},
            {"label": "مهلت رزرو", "value": "۴۸ ساعت", "tone": "grn"},
        ],
        "reservations": [
            {"code": r.code, "product": r.product.name, "qty_kg": r.qty_kg, "hours_left": r.hours_left,
             "status_fa": st[r.status], "status": r.status}
            for r in rows
        ],
    }


@router.get("/trace/{batch_code}")
def trace(batch_code: str, db: Session = Depends(get_db)):
    """رهگیری دوطرفه — برای همه نقش‌های احرازهویتی‌شده در دسترس است."""
    b = db.query(Batch).filter(Batch.code == batch_code.strip().upper()).first()
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "این کد بچ در سامانه یافت نشد")
    sorts = db.query(SortRecord).filter(SortRecord.batch_id == b.id).all()
    grade = sorts[0].grade if sorts else b.grade
    packaging = sorts[0].packaging if sorts else "—"
    order = db.query(Order).join(OrderItem).filter(OrderItem.product.has(batch_id=b.id)).first()
    return {
        "batch": {"code": b.code, "product": b.product, "grade": grade, "weight_kg": b.weight_kg, "harvest_date": b.harvest_date},
        "nodes": [
            {"a": "قطعه مبدأ", "b": f"{b.plot.code} — {b.plot.farm}"},
            {"a": "برداشت", "b": b.harvest_date},
            {"a": "سورت", "b": f"{grade} — {b.weight_kg:,.0f} کیلو".replace(",", "٬")},
            {"a": "بسته‌بندی", "b": packaging},
            {"a": "تحویل سفارش", "b": order.code if order else "در انبار"},
        ],
        "chips": [f"محصول: {b.product}", "انطباق درجه: ۹۴٪", "بدون مرجوعی کیفیت"],
    }
