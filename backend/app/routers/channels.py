"""کانال‌های فروش — چندکاناله با یک مرجع رزرو، کارمزد و مهلت مستقل، ادغام سفارش تکراری
بازار خرد و مسیر پرداخت دیرهنگام (فصل ۵ SRS + آزمون‌های پذیرش)."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import Order, OrderItem, Product, Reservation, SystemLog, User
from ..models_v3 import (Channel, ChannelListing, InventoryState, OpenItem,
                         Settlement)
from ..services_v3 import (channel_of, ensure_inventory_state,
                           move_inventory, post_entry, reservation_expired,
                           sync_product_stock)

router = APIRouter(prefix="/api/channels", tags=["channels"],
                   dependencies=[Depends(require_role("admin", "producer", "accountant", "buyer"))])


class ListingIn(BaseModel):
    product_id: int
    channel_code: str
    price_rial: int
    quota_kg: float = 0


class TTLIn(BaseModel):
    reserve_ttl_hours: int


class MarketOrderIn(BaseModel):
    source_ref: str          # شناسه سفارش در بازار — برای ادغام تکراری
    buyer_id: int = 0        # صفر = خریدار نمایشی
    lines: list[dict]        # [{product_id, qty}]
    total_rial: int = 0


class PayoutIn(BaseModel):
    gross_rial: int
    commission_rial: int


@router.get("")
def channels(db: Session = Depends(get_db)):
    rows = db.query(Channel).order_by(Channel.id).all()
    return {"rows": [{"code": c.code, "name": c.name, "kind": c.kind,
                      "commission_pct": c.commission_pct,
                      "reserve_ttl_hours": c.reserve_ttl_hours,
                      "listings": db.query(ChannelListing).filter(ChannelListing.channel_id == c.id,
                                                                  ChannelListing.active == True).count()}  # noqa: E712
                     for c in rows],
            "rule": "یک مرجع رزرو برای همه کانال‌ها — مهلت رزرو و کارمزد از تنظیمات هر کانال خوانده می‌شود"}


@router.patch("/{code}/ttl")
def set_ttl(code: str, body: TTLIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    ch = channel_of(db, code)
    if body.reserve_ttl_hours < 0 or body.reserve_ttl_hours > 720:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "مهلت رزرو باید بین ۰ و ۷۲۰ ساعت باشد")
    old = ch.reserve_ttl_hours
    ch.reserve_ttl_hours = body.reserve_ttl_hours
    db.add(SystemLog(ts="همین حالا", username=user.name, event="تغییر مهلت رزرو کانال", ref=f"{code}: {old}→{body.reserve_ttl_hours}h"))
    db.commit()
    return {"message": f"مهلت رزرو کانال «{ch.name}» از {old} ساعت به {body.reserve_ttl_hours} ساعت تغییر کرد"}


@router.get("/listings")
def listings(db: Session = Depends(get_db)):
    rows = db.query(ChannelListing).filter(ChannelListing.active == True).all()  # noqa: E712
    return {"rows": [{"id": l.id, "product": l.product.name, "channel": l.channel.name,
                      "channel_code": l.channel.code, "price_rial": l.price_rial,
                      "quota_kg": l.quota_kg or "بدون سهمیه",
                      "free_kg": ensure_inventory_state(db, l.product.batch_id).free_kg if l.product.batch_id else 0,
                      "margin_note": f"پس از کارمزد {l.channel.commission_pct:g}٪: {int(l.price_rial * (100 - l.channel.commission_pct) / 100):,} ریال".replace(",", "٬")}
                     for l in rows]}


@router.post("/listings", status_code=201)
def create_listing(body: ListingIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    p = db.get(Product, body.product_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "محصول یافت نشد")
    if p.batch and p.batch.status == "قرنطینه":
        raise HTTPException(status.HTTP_409_CONFLICT, "محصول بچ قرنطینه‌شده منتشر نمی‌شود")
    ch = channel_of(db, body.channel_code)
    dup = db.query(ChannelListing).filter(ChannelListing.product_id == p.id,
                                          ChannelListing.channel_id == ch.id,
                                          ChannelListing.active == True).first()  # noqa: E712
    if dup:
        raise HTTPException(status.HTTP_409_CONFLICT, "این محصول در کانال منتشر است — بدون موجودی جداگانه، قیمت همان لیست به‌روز می‌شود")
    l = ChannelListing(product_id=p.id, channel_id=ch.id, price_rial=body.price_rial, quota_kg=body.quota_kg)
    db.add(l)
    db.commit()
    return {"message": f"«{p.name}» در کانال «{ch.name}» با قیمت {body.price_rial:,} ریال منتشر شد — موجودی از مرجع واحد".replace(",", "٬")}


@router.post("/orders/market", status_code=201)
def market_order(body: MarketOrderIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer"))):
    """سفارش از بازار خرد — سفارش تکراری با شناسه منبع ادغام می‌شود، نه دوباره ساختن (فصل ۵)."""
    dup = db.query(Order).filter(Order.channel == "market",
                                 Order.market_source_ref == body.source_ref).first() if hasattr(Order, "market_source_ref") else None
    if dup:
        return {"message": f"سفارش تکراری بازار نادیده گرفته شد — مرجع {body.source_ref} قبلاً سفارش {dup.code} است",
                "order_code": dup.code, "duplicate": True}
    ch = channel_of(db, "market")
    buyer_id = body.buyer_id or (db.query(User).filter(User.role == "buyer").first().id if db.query(User).filter(User.role == "buyer").first() else 1)
    seq = 200 + db.query(Order).count() + 1
    o = Order(code=f"MK-{seq}", buyer_id=buyer_id, channel="market", total_rial=0, status="processing")
    total = 0
    for l in body.lines:
        p = db.get(Product, int(l["product_id"]))
        if not p:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "محصول یافت نشد")
        qty = float(l.get("qty", 1) or 1)
        # مرجع واحد موجودی: رزرو واقعی از انبار — نه فقط کم‌کردن عدد
        if p.batch_id:
            try:
                move_inventory(db, p.batch_id, "reserve", qty, ref=f"market:{body.source_ref}", actor=user.name)
                sync_product_stock(db, p.batch_id)
            except PermissionError as e:
                db.rollback()
                raise HTTPException(status.HTTP_409_CONFLICT, f"سهمیه بازار کافی نیست: {e}")
        o.items.append(OrderItem(product_id=p.id, qty=int(qty), price_rial=p.price_rial))
        total += p.price_rial * int(qty)
    o.total_rial = body.total_rial or total
    o.market_source_ref = body.source_ref
    db.add(o)
    db.add(SystemLog(ts="همین حالا", username=user.name, event="دریافت سفارش بازار خرد", ref=f"{o.code} ← {body.source_ref}"))
    db.commit()
    return {"message": f"سفارش بازار {o.code} با مرجع منبع {body.source_ref} ثبت شد", "order_code": o.code, "duplicate": False}


@router.post("/orders/{code}/payout", status_code=201)
def payout(code: str, body: PayoutIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "accountant"))):
    """واریز بازار: فروش ناخالص، کارمزد و وجه خالص جدا ثبت می‌شوند (فصل ۳ SRS)."""
    o = db.query(Order).filter(Order.code == code, Order.channel == "market").first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش بازار یافت نشد")
    if body.gross_rial != o.total_rial:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"ناخالص {body.gross_rial:,} ≠ مبلغ سفارش {o.total_rial:,} ریال".replace(",", "٬"))
    ch = channel_of(db, "market")
    expected = int(o.total_rial * ch.commission_pct / 100)
    if body.commission_rial != expected:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"کارمزد متفاوت با نرخ کانال: انتظار {expected:,} ریال".replace(",", "٬"))
    net = body.gross_rial - body.commission_rial
    entry, existed = post_entry(
        db, event_type="payout", event_ref=o.code,
        lines=[{"account_code": "101", "debit": net, "channel": "market"},
               {"account_code": "513", "debit": body.commission_rial, "channel": "market"},
               {"account_code": "111", "credit": body.gross_rial, "channel": "market"}],
        period_code="PER-1405-09", memo=f"واریز بازار {o.code} — کارمزد کانال جدا", user=user.name)
    oi = db.query(OpenItem).filter(OpenItem.kind == "receivable", OpenItem.ref == o.code).first()
    if oi:
        oi.settled_rial += body.gross_rial
        oi.amount_rial -= body.gross_rial
    db.commit()
    return {"message": f"واریز {o.code}: ناخالص {body.gross_rial:,} − کارمزد {body.commission_rial:,} = {net:,} ریال به بانک — سند {entry.code}".replace(",", "٬") + (" (همان رویداد قبلاً ثبت شده بود — سند دوم نساخت)" if existed else ""),
            "net_rial": net, "journal_code": entry.code, "duplicate": existed}


@router.post("/reservations/{rcode}/force-expire", status_code=201)
def force_expire(rcode: str, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "accountant"))):
    """انقضای دستی رزرو (اقدام عملیاتی ممیزشده) — برای سناریوی پرداخت دیرهنگام."""
    r = db.query(Reservation).filter(Reservation.code == rcode).first()
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "رزرو یافت نشد")
    if r.status != "active":
        raise HTTPException(status.HTTP_409_CONFLICT, "رزرو فعال نیست")
    if r.product.batch_id:
        move_inventory(db, r.product.batch_id, "release", r.qty_kg, ref=rcode, actor=user.name)
        sync_product_stock(db, r.product.batch_id)
    r.status = "expired"
    r.hours_left = 0
    db.add(SystemLog(ts="همین حالا", username=user.name, event="انقضای رزرو", ref=rcode))
    db.commit()
    return {"message": f"رزرو {rcode} منقضی شد و موجودی به انبار بازگشت"}


class ReReserveIn(BaseModel):
    channel_code: str = "shop"


@router.post("/reservations/{rcode}/re-reserve", status_code=201)
def re_reserve(rcode: str, body: ReReserveIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "producer", "accountant", "buyer"))):
    """پرداخت دیرهنگام: ابتدا رزرو دوباره بررسی می‌شود؛ در نبود موجودی، وجه به صف تعیین تکلیف می‌رود —
    هیچ‌گاه سفارش بدون موجودی قطعی نمی‌شود (آزمون پذیرش SRS)."""
    r = db.query(Reservation).filter(Reservation.code == rcode).first()
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "رزرو یافت نشد")
    if r.status != "expired":
        raise HTTPException(status.HTTP_409_CONFLICT, "فقط رزرو منقضی قابل رزرو دوباره است")
    p = r.product
    ttl = channel_of(db, body.channel_code).reserve_ttl_hours
    if p.batch_id:
        st = ensure_inventory_state(db, p.batch_id)
        if st.free_kg >= r.qty_kg:
            move_inventory(db, p.batch_id, "reserve", r.qty_kg, ref=f"re:{rcode}", actor=user.name)
            sync_product_stock(db, p.batch_id)
            r.status = "active"
            r.hours_left = ttl
            r.created_at = datetime.utcnow()
            db.commit()
            return {"message": f"رزرو دوباره انجام شد ({rcode}) با مهلت {ttl} ساعت — امکان تسویه هست", "re_reserved": True,
                    "ttl_hours": ttl}
    # موجودی نیست → صف تعیین تکلیف وجه، نه قطعی‌سازی سفارش
    seq = 900 + db.query(Settlement).count() + 1
    oi = OpenItem(code=f"AR-{seq}", kind="receivable", ref=f"QUEUE-{rcode}",
                  amount_rial=p.price_rial, due_date="تعیین تکلیف")
    db.add(oi)
    db.flush()
    s = Settlement(code=f"STL-{seq}", open_item_id=oi.id, amount_rial=p.price_rial,
                   method="gateway", status="pending",
                   gateway_ref=f"پرداخت دیرهنگام رزرو {rcode}")
    db.add(s)
    r.resolved = True  # وجه به صف رفت — دیگر مانع تسویه‌های بعدی نیست
    db.add(SystemLog(ts="همین حالا", username=user.name, event="وجه پرداخت‌شده بدون موجودی → صف تعیین تکلیف", ref=rcode))
    db.commit()
    return {"message": f"موجودی کافی نیست — وجه رزرو {rcode} به صف تعیین تکلیف/بازپرداخت رفت (STL-{seq})؛ سفارش قطعی نشد", "re_reserved": False,
            "queue_code": f"STL-{seq}"}
