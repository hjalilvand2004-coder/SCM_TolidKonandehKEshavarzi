# -*- coding: utf-8 -*-
"""عملیات فروش نسخه ۴٫۰ — پنل بدون وابستگی روزانه به برنامه‌نویس:
سفارش‌های وب‌استور (جستجو/فیلتر/تغییر وضعیت/کد رهگیری/لغو با آزادسازی موجودی/بازپرداخت + خروجی CSV)،
کوپن‌ها (حداقل خرید، سقف مصرف، محدودیت دسته)، روش‌های ارسال، تنوع و تصاویر کاتالوگ (با متن جایگزین)،
هشدار کم‌موجودی، قیف تحلیلی، لاگ تغییرات حساس و تیکت‌های پشتیبانی/مرجوعی.
دسترسی نقش‌محور: سفارش‌ها admin|sales|support — کاتالوگ admin|supply — کوپن/ارسال admin — محتوا admin|content."""
import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_role
from ..models import Product, SystemLog, SystemSetting, User
from ..models_v4 import (AuditLog, Coupon, ProductImage, ProductVariant, ShippingMethod,
                         ShopEvent, StoreOrder, StoreOrderItem, SupportTicket)
from ..routers.shop import STATUS_FA, fa_norm, fa_key, get_content, to_fa_digits

router = APIRouter(prefix="/api/admin/v4", tags=["admin-v4"])


def audit(db: Session, user, action, entity, entity_id, detail=""):
    db.add(AuditLog(username=user.name, role=user.role, action=action, entity=entity,
                    entity_id=str(entity_id), detail=detail[:400]))


# ───────────────────────── سفارش‌های فروشگاه ─────────────────────────
orders_dep = Depends(require_role("admin", "sales", "support"))


@router.get("/store-orders")
def store_orders(q: str = "", st: str = "", db: Session = Depends(get_db), user=orders_dep):
    rows = db.query(StoreOrder).order_by(StoreOrder.id.desc()).all()
    nq = fa_key(q)
    out = []
    for o in rows:
        hay = fa_key(" ".join([o.code, o.guest_name, o.guest_phone, o.city]))
        if nq and nq.replace(" ", "") not in hay:
            continue
        if st and o.status != st:
            continue
        out.append({
            "code": o.code, "name": o.guest_name, "phone": o.guest_phone, "city": o.city,
            "address": o.address, "status": o.status, "status_fa": STATUS_FA.get(o.status, o.status),
            "total_rial": o.total_rial, "total_toman": to_fa_digits(f"{o.total_rial // 10:,}".replace(",", "٬")),
            "shipping_name": o.shipping_name, "tracking_code": o.tracking_code,
            "coupon_code": o.coupon_code, "discount_rial": o.discount_rial,
            "created": o.created_at.strftime("%Y-%m-%d %H:%M") if o.created_at else "",
            "items": [{"name": i.name, "sku": i.sku, "qty": i.qty, "unit_price_rial": i.unit_price_rial}
                      for i in db.query(StoreOrderItem).filter(StoreOrderItem.order_id == o.id).all()],
        })
    return {"orders": out, "count": len(out),
            "statuses": [{"id": k, "fa": v} for k, v in STATUS_FA.items()]}


class OrderStatusIn(BaseModel):
    status: str
    tracking_code: str = ""


_ALLOWED = {
    "preparing": {"paid"},                       # آماده‌سازی پس از پرداخت
    "shipped": {"preparing"},                    # ارسال با کد رهگیری
    "delivered": {"shipped"},                    # تحویل
    "cancelled": {"paid", "preparing"},          # لغو پیش از ارسال — موجودی آزاد می‌شود
    "refund_approved": {"return_requested"},     # تأیید مرجوعی — بازپرداخت + بازگشت به انبار
    "return_rejected": {"return_requested"},     # رد مرجوعی پس از بررسی کیفیت
}


@router.post("/store-orders/{code}/status")
def set_order_status(code: str, body: OrderStatusIn, db: Session = Depends(get_db),
                     user: User = Depends(require_role("admin", "sales"))):
    """تغییر وضعیت با قواعد گذار — لغو/بازپرداخت موجودی را آزاد می‌کند؛ کد رهگیری فقط در ارسال."""
    o = db.query(StoreOrder).filter(StoreOrder.code == code).first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارش یافت نشد")
    if body.status not in _ALLOWED:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "وضعیت نامعتبر است")
    if o.status not in _ALLOWED[body.status]:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"گذار «{STATUS_FA.get(o.status)} → {STATUS_FA.get(body.status)}» مجاز نیست")
    if body.status == "shipped" and not fa_norm(body.tracking_code):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "برای ارسال، کد رهگیری لازم است")
    o.status = body.status
    if body.status == "shipped":
        o.tracking_code = fa_norm(body.tracking_code)
    if body.status in ("cancelled", "refund_approved"):
        for i in db.query(StoreOrderItem).filter(StoreOrderItem.order_id == o.id).all():
            v = db.get(ProductVariant, i.variant_id)
            if v is not None:
                v.stock_kg += i.qty
                p = db.get(Product, v.product_id)
                if p is not None:
                    p.stock_kg = sum(x.stock_kg for x in db.query(ProductVariant).filter(ProductVariant.product_id == p.id))
    audit(db, user, "order_status", "storeorders", o.code, f"{o.status} — رهگیری: {o.tracking_code or '—'}")
    db.add(SystemLog(ts="همین حالا", username=user.name, event="وضعیت سفارش وب", ref=o.code))
    db.commit()
    return {"message": f"وضعیت {o.code} → «{STATUS_FA.get(body.status)}»", "status": o.status,
            "tracking_code": o.tracking_code}


@router.get("/store-orders/export")
def export_orders(db: Session = Depends(get_db), user: User = Depends(require_role("admin", "sales"))):
    """خروجی CSV سفارش‌ها (UTF-8 با BOM برای اکسل)."""
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf)
    w.writerow(["کد سفارش", "نام", "تلفن", "شهر", "نشانی", "اقلام", "تخفیف", "ارسال", "مبلغ کل (تومان)",
                "روش ارسال", "کد رهگیری", "وضعیت", "تاریخ"])
    for o in db.query(StoreOrder).order_by(StoreOrder.id.desc()).all():
        items = db.query(StoreOrderItem).filter(StoreOrderItem.order_id == o.id).all()
        w.writerow([o.code, o.guest_name, o.guest_phone, o.city, o.address,
                    " | ".join(f"{i.name} ×{i.qty}" for i in items), o.discount_rial // 10, o.shipping_cost_rial // 10,
                    o.total_rial // 10, o.shipping_name, o.tracking_code, STATUS_FA.get(o.status, o.status),
                    o.created_at.strftime("%Y-%m-%d") if o.created_at else ""])
    buf.seek(0)
    return StreamingResponse(iter([buf.read()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=store-orders.csv"})


# ───────────────────────── تیکت‌های پشتیبانی/مرجوعی ─────────────────────────
@router.get("/tickets")
def tickets(db: Session = Depends(get_db), user=Depends(require_role("admin", "sales", "support"))):
    rows = db.query(SupportTicket).order_by(SupportTicket.id.desc()).all()
    return {"tickets": [{"code": t.code, "order_code": t.order_code, "name": t.name, "phone": t.phone,
                         "kind": t.kind, "kind_fa": "مرجوعی" if t.kind == "return" else "پشتیبانی",
                         "message": t.message, "status": t.status,
                         "created": t.created_at.strftime("%Y-%m-%d %H:%M") if t.created_at else ""} for t in rows]}


class TicketResolveIn(BaseModel):
    status: str  # resolved|rejected


@router.post("/tickets/{code}/resolve")
def resolve_ticket(code: str, body: TicketResolveIn, db: Session = Depends(get_db),
                   user: User = Depends(require_role("admin", "support"))):
    t = db.query(SupportTicket).filter(SupportTicket.code == code).first()
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "تیکت یافت نشد")
    if body.status not in ("resolved", "rejected"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "وضعیت نامعتبر است")
    t.status = body.status
    audit(db, user, "ticket_resolve", "supporttickets", t.code, body.status)
    db.commit()
    return {"message": f"تیکت {t.code} «{'رسیدگی شد' if body.status == 'resolved' else 'رد شد'}»"}


# ───────────────────────── کوپن‌ها ─────────────────────────
class CouponIn(BaseModel):
    code: str
    kind: str = "percent"
    value: int
    min_purchase_rial: int = 0
    max_uses: int = 0
    category: str = ""
    active: bool = True


@router.get("/coupons")
def list_coupons(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    rows = db.query(Coupon).order_by(Coupon.id.desc()).all()
    return {"coupons": [{"id": c.id, "code": c.code, "kind": c.kind, "value": c.value,
                         "min_purchase_rial": c.min_purchase_rial, "max_uses": c.max_uses,
                         "used_count": c.used_count, "category": c.category, "active": c.active} for c in rows]}


@router.post("/coupons", status_code=201)
def create_coupon(body: CouponIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    code = fa_norm(body.code).upper().replace(" ", "")
    if not code or body.value <= 0 or (body.kind == "percent" and body.value > 90):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "کد و مقدار تخفیف معتبر نیست (درصد حداکثر ۹۰)")
    if db.query(Coupon).filter(Coupon.code == code).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "این کد قبلاً ثبت شده است")
    c = Coupon(code=code, kind=body.kind, value=body.value, min_purchase_rial=body.min_purchase_rial,
               max_uses=body.max_uses, category=fa_norm(body.category), active=body.active)
    db.add(c)
    audit(db, user, "coupon_create", "coupons", code, f"{body.kind} {body.value} — حداقل {body.min_purchase_rial}")
    db.commit()
    return {"message": f"کد تخفیف «{code}» ساخته شد", "id": c.id}


@router.put("/coupons/{cid}")
def update_coupon(cid: int, body: CouponIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    c = db.get(Coupon, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "کوپن یافت نشد")
    c.kind, c.value = body.kind, body.value
    c.min_purchase_rial, c.max_uses = body.min_purchase_rial, body.max_uses
    c.category, c.active = fa_norm(body.category), body.active
    audit(db, user, "coupon_update", "coupons", c.code, f"فعال: {c.active} — مقدار {c.value}")
    db.commit()
    return {"message": "کوپن به‌روزرسانی شد"}


# ───────────────────────── روش‌های ارسال ─────────────────────────
class ShippingIn(BaseModel):
    name: str
    cost_rial: int
    eta_fa: str = ""
    free_over_rial: int = 0
    active: bool = True


@router.get("/shipping")
def list_shipping(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    rows = db.query(ShippingMethod).order_by(ShippingMethod.sort).all()
    return {"methods": [{"id": m.id, "name": m.name, "cost_rial": m.cost_rial, "eta_fa": m.eta_fa,
                         "free_over_rial": m.free_over_rial, "active": m.active} for m in rows]}


@router.post("/shipping", status_code=201)
def create_shipping(body: ShippingIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    if not fa_norm(body.name) or body.cost_rial < 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "نام و هزینه روش ارسال لازم است")
    m = ShippingMethod(name=fa_norm(body.name), cost_rial=body.cost_rial, eta_fa=body.eta_fa,
                       free_over_rial=body.free_over_rial, active=body.active,
                       sort=1 + db.query(ShippingMethod).count())
    db.add(m)
    audit(db, user, "shipping_create", "shippingmethods", m.id, body.name)
    db.commit()
    return {"message": "روش ارسال اضافه شد", "id": m.id}


@router.put("/shipping/{mid}")
def update_shipping(mid: int, body: ShippingIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    m = db.get(ShippingMethod, mid)
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "روش ارسال یافت نشد")
    m.name, m.cost_rial = fa_norm(body.name), body.cost_rial
    m.eta_fa, m.free_over_rial, m.active = body.eta_fa, body.free_over_rial, body.active
    audit(db, user, "shipping_update", "shippingmethods", m.id, f"{m.name} — فعال: {m.active}")
    db.commit()
    return {"message": "روش ارسال به‌روزرسانی شد"}


# ───────────────────────── کاتالوگ: تنوع و تصاویر ─────────────────────────
class VariantIn(BaseModel):
    label: str
    sku: str
    price_rial: int
    compare_at_rial: int = 0
    stock_kg: float = 0
    active: bool = True


def _sync_product(db: Session, pid: int):
    p = db.get(Product, pid)
    if p is not None:
        vs = db.query(ProductVariant).filter(ProductVariant.product_id == pid).all()
        p.stock_kg = max(0, sum(v.stock_kg for v in vs))
        if vs:
            p.price_rial = min(v.price_rial for v in vs)


@router.get("/products/{pid}/variants")
def list_variants(pid: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "supply"))):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "محصول یافت نشد")
    return {"variants": [{"id": v.id, "label": v.label, "sku": v.sku, "price_rial": v.price_rial,
                          "compare_at_rial": v.compare_at_rial or 0, "stock_kg": v.stock_kg,
                          "active": v.active} for v in db.query(ProductVariant).filter(ProductVariant.product_id == pid).order_by(ProductVariant.sort).all()]}


@router.post("/products/{pid}/variants", status_code=201)
def create_variant(pid: int, body: VariantIn, db: Session = Depends(get_db),
                   user: User = Depends(require_role("admin", "supply"))):
    p = db.get(Product, pid)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "محصول یافت نشد")
    sku = fa_norm(body.sku).upper().replace(" ", "")
    if not fa_norm(body.label) or not sku or body.price_rial <= 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "لیبل، کد یکتا و قیمت معتبر لازم است")
    if db.query(ProductVariant).filter(ProductVariant.sku == sku).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "این کد یکتا قبلاً ثبت شده است")
    v = ProductVariant(product_id=pid, label=fa_norm(body.label), sku=sku, price_rial=body.price_rial,
                       compare_at_rial=body.compare_at_rial, stock_kg=body.stock_kg, active=body.active,
                       sort=db.query(ProductVariant).filter(ProductVariant.product_id == pid).count())
    db.add(v)
    _sync_product(db, pid)
    audit(db, user, "variant_create", "productvariants", sku, f"{p.name} — {v.label}")
    db.commit()
    return {"message": "گزینه محصول ساخته شد", "id": v.id}


@router.put("/products/{pid}/variants/{vid}")
def update_variant(pid: int, vid: int, body: VariantIn, db: Session = Depends(get_db),
                   user: User = Depends(require_role("admin", "supply"))):
    v = db.get(ProductVariant, vid)
    if not v or v.product_id != pid:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "گزینه یافت نشد")
    v.label, v.price_rial = fa_norm(body.label), body.price_rial
    v.compare_at_rial, v.stock_kg, v.active = body.compare_at_rial, body.stock_kg, body.active
    _sync_product(db, pid)
    audit(db, user, "variant_update", "productvariants", v.sku,
          f"قیمت {v.price_rial} — موجودی {v.stock_kg} — فعال: {v.active}")
    db.commit()
    return {"message": "گزینه به‌روزرسانی شد"}


@router.get("/products/{pid}/images")
def list_images(pid: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin", "supply"))):
    return {"images": [{"id": i.id, "url": i.url, "alt": i.alt, "sort": i.sort}
                       for i in db.query(ProductImage).filter(ProductImage.product_id == pid).order_by(ProductImage.sort).all()]}


class ImageIn(BaseModel):
    url: str
    alt: str = ""


@router.post("/products/{pid}/images", status_code=201)
def create_image(pid: int, body: ImageIn, db: Session = Depends(get_db),
                 user: User = Depends(require_role("admin", "supply"))):
    if not db.get(Product, pid):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "محصول یافت نشد")
    if not body.url.startswith("/img/") and not body.url.startswith("http"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "نشانی تصویر معتبر نیست")
    i = ProductImage(product_id=pid, url=body.url[:240], alt=fa_norm(body.alt)[:240],
                     sort=db.query(ProductImage).filter(ProductImage.product_id == pid).count())
    db.add(i)
    audit(db, user, "image_create", "productimages", pid, body.url)
    db.commit()
    return {"message": "تصویر اضافه شد", "id": i.id}


@router.put("/products/{pid}/images/{iid}")
def update_image(pid: int, iid: int, body: ImageIn, db: Session = Depends(get_db),
                 user: User = Depends(require_role("admin", "supply"))):
    i = db.get(ProductImage, iid)
    if not i or i.product_id != pid:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "تصویر یافت نشد")
    i.url, i.alt = body.url[:240], fa_norm(body.alt)[:240]
    audit(db, user, "image_update", "productimages", iid, f"alt: {i.alt}")
    db.commit()
    return {"message": "تصویر به‌روزرسانی شد"}


# کتابخانه تصاویر موجود برای انتخاب در فرم
_IMG_LIBRARY = ["/img/pomegranate.jpg", "/img/pomegranate-box.jpg", "/img/grape.jpg", "/img/saffron.jpg",
                "/img/saffron-gift.jpg", "/img/juice.jpg", "/img/dates.jpg", "/img/raisins.jpg"]


@router.get("/image-library")
def image_library(user: User = Depends(require_role("admin", "supply"))):
    return {"images": _IMG_LIBRARY}


# ───────────────────────── هشدار کم‌موجودی ─────────────────────────
@router.get("/low-stock")
def low_stock(db: Session = Depends(get_db), user: User = Depends(require_role("admin", "warehouse", "supply"))):
    vs = db.query(ProductVariant).filter(ProductVariant.active == True).all()  # noqa: E712
    out = []
    for v in vs:
        if v.stock_kg <= 5:
            p = db.get(Product, v.product_id)
            out.append({"sku": v.sku, "product": p.name if p else "—", "label": v.label,
                        "stock_kg": v.stock_kg, "level": "بحرانی" if v.stock_kg <= 0 else "کم"})
    return {"items": out, "count": len(out)}


# ───────────────────────── قیف تحلیلی (تجمیعی، بدون داده شخصی) ─────────────────────────
@router.get("/funnel")
def funnel(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    cnt = lambda e: db.query(func.count(ShopEvent.id)).filter(ShopEvent.event == e).scalar() or 0  # noqa: E731
    views, carts, begins, purchases = cnt("view_product"), cnt("add_to_cart"), cnt("begin_checkout"), cnt("purchase")
    n_orders = db.query(func.count(StoreOrder.id)).scalar() or 0
    revenue = db.query(func.coalesce(func.sum(StoreOrder.total_rial), 0)).filter(StoreOrder.status != "cancelled").scalar() or 0
    cancelled = db.query(func.count(StoreOrder.id)).filter(StoreOrder.status == "cancelled").scalar() or 0
    returned = db.query(func.count(StoreOrder.id)).filter(StoreOrder.status.in_(["return_requested", "refund_approved"])).scalar() or 0
    pct = lambda a, b: f"{(a * 100 // b)}٪" if b else "—"  # noqa: E731
    return {
        "funnel": [{"event": "مشاهده محصول", "count": views},
                   {"event": "افزودن به سبد", "count": carts, "rate": pct(carts, views)},
                   {"event": "شروع تسویه", "count": begins, "rate": pct(begins, carts)},
                   {"event": "خرید موفق", "count": purchases, "rate": pct(purchases, begins)}],
        "kpis": [{"label": "سفارش‌های وب", "value": to_fa_digits(n_orders)},
                 {"label": "درآمد (تومان)", "value": to_fa_digits(f"{revenue // 10:,}".replace(",", "٬"))},
                 {"label": "لغوشده", "value": to_fa_digits(cancelled)},
                 {"label": "مرجوعی/در بررسی", "value": to_fa_digits(returned)}],
    }


# ───────────────────────── لاگ تغییرات حساس ─────────────────────────
@router.get("/audit")
def audit_log(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(200).all()
    return {"rows": [{"id": r.id, "username": r.username, "role": r.role, "action": r.action,
                      "entity": r.entity, "entity_id": r.entity_id, "detail": r.detail,
                      "at": r.at.strftime("%Y-%m-%d %H:%M") if r.at else ""} for r in rows]}


# ───────────────────────── محتوای صفحات ثابت و سوالات متداول ─────────────────────────
class PagesContentIn(BaseModel):
    pages: dict = {}
    faq: list = []
    featured: list = []
    hero: dict = {}
    services: list = []
    contact: dict = {}
    about_title: str = ""
    about_body: str = ""
    stats: list = []


@router.put("/site-content")
def put_site_content(body: PagesContentIn, db: Session = Depends(get_db),
                     user: User = Depends(require_role("admin", "content"))):
    """محتوای صفحات اعتماد، سوالات متداول، محصولات منتخب و هیرو — نقش محتوا بدون دسترسی به بقیه پنل."""
    cur = get_content(db)
    for k in ("pages", "faq", "featured", "hero", "services", "contact", "about_title", "about_body", "stats"):
        v = getattr(body, k)
        if v:
            cur[k] = v
    for pid in cur.get("featured", []):
        if db.get(Product, pid) is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"محصول منتخب {pid} وجود ندارد")
    row = db.query(SystemSetting).filter(SystemSetting.key == "shop_content").first()
    import json as _json
    if row:
        row.value = _json.dumps(cur, ensure_ascii=False)
    else:
        db.add(SystemSetting(key="shop_content", value=_json.dumps(cur, ensure_ascii=False)))
    audit(db, user, "content_update", "shop_content", "site", "ویرایش محتوای عمومی")
    db.commit()
    return {"message": "محتوای سایت ذخیره و منتشر شد"}
