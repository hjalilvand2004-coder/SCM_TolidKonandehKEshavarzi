# -*- coding: utf-8 -*-
"""فروشگاه عمومی نسخه ۴٫۰ — ویترین و موتور خرید:
جستجوی فارسی نرمال‌شده (ی/ي، ک/ك، نیم‌فاصله، ارقام)، فیلتر/مرتب‌سازی، تنوع محصول با قیمت/موجودی/کد یکتا،
تصاویر با alt، روش‌های ارسال با هزینه شفاف، کد تخفیف سمت سرور، خرید مهمان با کلید ایدم‌پوتنسی،
کسر موجودی هنگام پرداخت، پیگیری با احراز مالکیت (کد سفارش + تلفن)، تیکت مرجوعی/پشتیبانی،
رویدادهای تحلیلی تجمیعی، sitemap و robots برای سئو."""
import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Product, SystemLog, SystemSetting
from ..models_v4 import (AuditLog, Coupon, ProductImage, ProductVariant, ShippingMethod,
                         ShopEvent, StoreOrder, StoreOrderItem, SupportTicket)

router = APIRouter(prefix="/api/shop", tags=["shop"])

FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def fa_norm(s: str) -> str:
    """نرمال‌سازی فارسی برای جستجو و مقایسه: ي→ی، ك→ک، أ→ا، ة→ه، ارقام فارسی/عربی→انگلیسی، حذف نیم‌فاصله."""
    if not s:
        return ""
    s = str(s).translate(FA_DIGITS)
    for a, b in [("ي", "ی"), ("ك", "ک"), ("أ", "ا"), ("إ", "ا"), ("ؤ", "و"), ("ة", "ه"),
                 ("\u200c", ""), ("\u200f", ""), ("\u200e", "")]:
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def fa_key(s: str) -> str:
    """کلید بدون فاصله و بدون نشانه‌گذاری برای مدیریت تفاوت فاصله/نیم‌فاصله در تطبیق."""
    return re.sub(r"[\s\u200c\-—ـ_()（）\[\]{}.,،؛;:؟?/\\]+", "", fa_norm(s))


def to_fa_digits(n) -> str:
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def get_content(db: Session) -> dict:
    row = db.query(SystemSetting).filter(SystemSetting.key == "shop_content").first()
    base = {
        "hero": {"title": "میوه و زعفران، مستقیم از باغ کشتیار",
                 "sub": "برداشت روز از قطعه‌های خودمان؛ هر بسته کد بچ دارد و تا لحظه تحویل قابل رهگیری است.",
                 "cta": "مشاهده محصولات", "sub2": "ارسال رایگان برای سفارش بالای ۵۰۰ هزار تومان"},
        "services": [["🚚", "ارسال سریع سراسری"], ["🔍", "رهگیری کد بچ"], ["↩️", "۷ روز ضمانت مرجوعی"],
                     ["💳", "پرداخت امن"], ["🎧", "پشتیبانی سفارش"], ["🏅", "کیفیت سورت‌شده"]],
        "about_title": "مجموعه کشت و صنعت کشتیار",
        "about_body": "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم: برداشت روزانه از قطعه‌های خودمان، درجه‌بندی و سورت در بسته‌بندی بهداشتی، بچ‌دار کردن محصول و رهگیری هر بسته با کد بچ.",
        "stats": [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
        "contact": {"phone": "۰۲۱-۹۱۰۰۰۰۰۰", "address": "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار",
                    "hours": "شنبه تا پنجشنبه ۸ تا ۱۸", "instagram": "@keshtyar360"},
        "pages": {
            "about": "مجموعه کشت و صنعت کشتیار از قطعه‌های باغ خود در زرین‌دشت خراسان، میوه و زعفران را با چرخه کامل کنترل کیفیت تولید می‌کند: برداشت روز، سورت ماشینی درجه‌بندی، بسته‌بندی بهداشتی و درج کد بچ روی هر بسته. کد بچ هر محصول را می‌توانید در همین سایت رهگیری کنید و ببینید محصول از کدام قطعه و در چه تاریخی برداشت شده است.",
            "terms": "۱) ثبت سفارش در سایت به‌معنای پذیرش قیمت و موجودی لحظه ثبت است. ۲) رزرو کالا در جریان پرداخت انجام و با موفقیت پرداخت، موجودی قطعی می‌شود. ۳) لغو سفارش پیش از آماده‌سازی توسط پشتیبانی امکان‌پذیر است و موجودی آزاد می‌شود. ۴) مرجوعی: تا ۷ روز پس از تحویل، در صورت مغایرت کیفیت، از صفحه پیگیری سفارش یا پشتیبانی درخواست ثبت کنید؛ پس از تأیید کیفیت، وجه بازپرداخت می‌شود و کالا به انبار برمی‌گردد. ۵) همه قیمت‌ها به تومان و پرداخت از طریق درگاه امن انجام می‌شود؛ اطلاعات کارت بانکی ذخیره نمی‌شود.",
            "shipping": "محدوده پوشش: سراسر ایران. روش‌های ارسال، هزینه دقیق و زمان تقریبی تحویل هر روش پیش از پرداخت و در مرحله تکمیل خرید نمایش داده می‌شود — هزینه ارسال تا انتخاب شهر و روش، محاسبه و اعلام نمی‌شود تا مبلغ نهایی گمراه‌کننده نباشد. سفارش بالای ۵۰۰ هزار تومان برای پیک شهری و پست پیشتاز رایگان است. بسته‌های میوه با بسته‌بندی هوادار و کارتن سورت ارسال می‌شوند.",
            "privacy": "ما فقط اطلاعاتی را که برای ثبت و تحویل سفارش لازم است دریافت می‌کنیم: نام، شماره تماس و نشانی. هیچ داده شخصی به ابزار تحلیل یا تبلیغات ارسال نمی‌شود؛ آمار سایت فقط به‌صورت تجمیعی و بدون داده هویتی نگهداری می‌شود. اطلاعات کارت بانکی هرگز در سامانه ذخیره نمی‌شود. با درخواست شما سابقه سفارش و نشانی‌های حساب‌تان حذف می‌شود.",
            "contact_body": "تلفن پشتیبانی: ۰۲۱-۹۱۰۰۰۰۰۰ (شنبه تا پنجشنبه ۸ تا ۱۸). نشانی: خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار. اینستاگرام: @keshtyar360. برای پیگیری سفارش بدون تماس، از صفحه «پیگیری سفارش» با کد سفارش و شماره تلفن ثبت‌شده استفاده کنید.",
        },
        "faq": [
            {"q": "خرید بدون ثبت‌نام ممکن است؟", "a": "بله — تکمیل خرید مهمان فعال است؛ فقط نام، تلفن و نشانی لازم است. با کد سفارش و تلفن، وضعیت سفارش را هر لحظه پیگیری کنید."},
            {"q": "هزینه ارسال چگونه محاسبه می‌شود؟", "a": "در مرحله تکمیل خرید، پس از انتخاب شهر و روش ارسال، هزینه دقیق پیش از پرداخت نمایش داده می‌شود. سفارش بالای ۵۰۰ هزار تومان برای پیک شهری و پست رایگان است."},
            {"q": "کالای دریافتی با انتظارم فرق داشت، چه کنم؟", "a": "تا ۷ روز پس از تحویل از صفحه پیگیری سفارش درخواست مرجوعی ثبت کنید؛ پس از تأیید کیفیت، وجه بازپرداخت می‌شود."},
            {"q": "کد بچ چیست و کجا دیده می‌شود؟", "a": "کد یکتای هر محموله برداشت است که روی بسته و صفحه محصول درج می‌شود؛ با آن می‌دانید محصول از کدام قطعه و چه روزی برداشت شده."},
            {"q": "قیمت‌ها تومان است یا ریال؟", "a": "همه قیمت‌های سایت و پنل به تومان و یکدست است؛ مبلغ نهایی پیش از پرداخت مشخص می‌شود."},
        ],
        "featured": [],
    }
    if row and row.value:
        import json as _json
        try:
            stored = _json.loads(row.value)
            for k, v in stored.items():
                if isinstance(v, dict) and isinstance(base.get(k), dict):
                    base[k].update(v)
                else:
                    base[k] = v
        except Exception:
            pass
    return base


def category_of(p: Product) -> str:
    for key in ("انار", "انگور", "زعفران", "خرما", "کشمش", "آب‌انار", "آبمیوه", "خشکبار"):
        if key in p.name:
            return "آبمیوه" if key in ("آب‌انار", "آبمیوه") else key
    return "سایر"


def _variants(db: Session, pid: int):
    return db.query(ProductVariant).filter(ProductVariant.product_id == pid).order_by(ProductVariant.sort).all()


def _images(db: Session, pid: int):
    return db.query(ProductImage).filter(ProductImage.product_id == pid).order_by(ProductImage.sort).all()


def product_payload(db: Session, p: Product) -> dict:
    vs = _variants(db, p.id)
    imgs = _images(db, p.id)
    return {
        "id": p.id, "name": p.name, "emoji": p.emoji, "brand": p.brand or "کشتیار",
        "price_rial": p.price_rial, "stock_kg": p.stock_kg, "active": p.active,
        "batch_code": p.batch.code if p.batch else None,
        "grade": p.batch.grade if p.batch else "—",
        "harvest_date": p.batch.harvest_date if p.batch else "",
        "category": category_of(p), "low_stock": p.stock_kg <= 5,
        "images": [{"url": i.url, "alt": i.alt or p.name} for i in imgs],
        "variants": [{"id": v.id, "label": v.label, "sku": v.sku, "price_rial": v.price_rial,
                      "compare_at_rial": v.compare_at_rial or 0, "stock_kg": v.stock_kg,
                      "active": v.active, "in_stock": v.stock_kg > 0 and v.active} for v in vs],
    }


@router.get("/content")
def shop_content(db: Session = Depends(get_db)):
    c = get_content(db)
    prods = db.query(Product).filter(Product.active == True).all()  # noqa: E712
    feat = [product_payload(db, p) for p in prods if p.id in (c.get("featured") or [])]
    if not feat:
        feat = [product_payload(db, p) for p in prods[:4]]
    return {**c, "featured": feat,
            "categories": sorted({category_of(p) for p in prods}),
            "count_products": len(prods)}


@router.get("/products")
def shop_products(q: str = "", cat: str = "", brand: str = "", sort: str = "pop",
                  min_price: int = 0, max_price: int = 0, in_stock: bool = False,
                  db: Session = Depends(get_db)):
    rows = db.query(Product).filter(Product.active == True).all()  # noqa: E712
    nq = fa_key(q)
    out = []
    for p in rows:
        c = category_of(p)
        if cat and c != cat:
            continue
        if brand and fa_key(brand) != fa_key(p.brand or ""):
            continue
        if nq:
            hay = fa_key(" ".join([p.name, p.brand or "", p.batch.code if p.batch else "", f"P{p.id}"]))
            if nq.replace(" ", "") not in hay:
                continue
        if in_stock and p.stock_kg <= 0:
            continue
        pl = product_payload(db, p)
        price = min([v["price_rial"] for v in pl["variants"]] or [p.price_rial])
        if min_price and price < min_price:
            continue
        if max_price and price > max_price:
            continue
        pl["min_price_rial"] = price
        out.append(pl)
    if sort == "cheap":
        out.sort(key=lambda x: x["min_price_rial"])
    elif sort == "expensive":
        out.sort(key=lambda x: -x["min_price_rial"])
    elif sort == "stock":
        out.sort(key=lambda x: -x["stock_kg"])
    return {"products": out, "categories": sorted({category_of(p) for p in rows}),
            "brands": sorted({p.brand or "کشتیار" for p in rows}), "count": len(out)}


@router.get("/products/{pid}")
def shop_product(pid: int, db: Session = Depends(get_db)):
    p = db.get(Product, pid)
    if not p or not p.active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "این کالا یافت نشد یا غیرفعال است")
    return product_payload(db, p)


@router.get("/shipping")
def shop_shipping(db: Session = Depends(get_db)):
    rows = db.query(ShippingMethod).filter(ShippingMethod.active == True).order_by(ShippingMethod.sort).all()  # noqa: E712
    return {"methods": [{"id": m.id, "name": m.name, "cost_rial": m.cost_rial, "eta_fa": m.eta_fa,
                         "free_over_rial": m.free_over_rial} for m in rows]}


def _coupon_check(db: Session, code: str, subtotal_rial: int) -> Coupon:
    c = db.query(Coupon).filter(Coupon.code == fa_norm(code).upper().replace(" ", "")).first()
    if not c or not c.active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "کد تخفیف معتبر نیست")
    if c.max_uses and c.used_count >= c.max_uses:
        raise HTTPException(status.HTTP_409_CONFLICT, "سقف استفاده از این کد تکمیل شده است")
    if subtotal_rial < c.min_purchase_rial:
        need = to_fa_digits(f"{c.min_purchase_rial // 10:,}".replace(",", "٬"))
        raise HTTPException(status.HTTP_409_CONFLICT, f"حداقل مبلغ سفارش برای این کد {need} تومان است")
    return c


def _coupon_discount(db: Session, c: Coupon, lines, subtotal_rial: int) -> int:
    """lines: [{product_id, line_total_rial}] — محدودیت دسته فقط اقلام همان دسته را مشمول می‌کند."""
    base = subtotal_rial
    if c.category and lines:
        cat_total = 0
        for it in lines:
            p = db.get(Product, it.get("product_id") or 0)
            if p is not None and category_of(p) == c.category:
                cat_total += it.get("line_total_rial", 0)
        if cat_total <= 0:
            raise HTTPException(status.HTTP_409_CONFLICT, f"این کد فقط برای دسته «{c.category}» قابل استفاده است")
        base = cat_total
    disc = base * c.value // 100 if c.kind == "percent" else min(c.value, base)
    return disc


class CouponIn(BaseModel):
    code: str
    subtotal_rial: int = 0
    items: list = []


@router.post("/coupon/validate")
def coupon_validate(body: CouponIn, db: Session = Depends(get_db)):
    c = _coupon_check(db, body.code, body.subtotal_rial)
    disc = _coupon_discount(db, c, body.items, body.subtotal_rial)
    return {"ok": True, "code": c.code, "discount_rial": disc, "message": f"کد تخفیف «{c.code}» اعمال شد"}


def _event(db: Session, event: str, product_id=None, session=""):
    if event in ("view_product", "add_to_cart", "begin_checkout", "purchase"):
        db.add(ShopEvent(event=event, product_id=product_id, session=(session or "")[:40]))


class EventIn(BaseModel):
    event: str
    product_id: int = None
    session: str = ""


@router.post("/events", status_code=201)
def shop_event(body: EventIn, db: Session = Depends(get_db)):
    _event(db, body.event, body.product_id, body.session)
    db.commit()
    return {"ok": True}


class CheckoutItem(BaseModel):
    variant_id: int
    qty: int = Field(ge=1, le=99)


class CheckoutIn(BaseModel):
    items: list[CheckoutItem]
    name: str
    phone: str
    city: str = ""
    address: str
    postal_code: str = ""
    note: str = ""
    shipping_method_id: int
    coupon_code: str = ""
    idempotency_key: str = ""
    session: str = ""


def _norm_phone(p: str) -> str:
    return fa_norm(p).replace(" ", "").replace("-", "")


@router.post("/checkout", status_code=201)
def shop_checkout(body: CheckoutIn, db: Session = Depends(get_db)):
    """خرید مهمان — قیمت/موجودی/تخفیف/ارسال همه سمت سرور محاسبه و اعتبارسنجی می‌شود.
    درخواست تکراری با همان کلید ایدم‌پوتنسی سفارش جدید نمی‌سازد (بازگشت/پاسخ تکراری درگاه ایمن است)."""
    if body.idempotency_key:
        prev = db.query(StoreOrder).filter(StoreOrder.idempotency_key == body.idempotency_key).first()
        if prev:
            return {"order_code": prev.code, "created": False, "total_rial": prev.total_rial,
                    "message": "این درخواست قبلاً ثبت شده است — سفارش تکراری ساخته نشد", "phone": prev.guest_phone}
    phone = _norm_phone(body.phone)
    if not fa_norm(body.name) or len(phone) < 10 or not fa_norm(body.address):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "نام، شماره تماس معتبر و نشانی برای ثبت سفارش لازم است")
    if not body.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "سبد خرید خالی است")
    _event(db, "begin_checkout", None, body.session)
    subtotal, lines = 0, []
    for it in body.items:
        v = db.get(ProductVariant, it.variant_id)
        if not v or not v.active:
            raise HTTPException(status.HTTP_409_CONFLICT, "یکی از کالاهای سبد حذف یا غیرفعال شده است — سبد را به‌روز کنید")
        p = db.get(Product, v.product_id)
        if not p or not p.active:
            raise HTTPException(status.HTTP_409_CONFLICT, "یکی از کالاهای سبد دیگر قابل خرید نیست")
        if v.stock_kg < it.qty:
            raise HTTPException(status.HTTP_409_CONFLICT,
                                f"موجودی «{p.name} — {v.label}» کافی نیست؛ موجودی فعلی: {to_fa_digits(int(v.stock_kg))} عدد. سبد را اصلاح کنید")
        line = v.price_rial * it.qty
        subtotal += line
        lines.append((v, p, it.qty, line))
    discount, coupon_code = 0, ""
    if fa_norm(body.coupon_code):
        cl = [{"product_id": p.id, "line_total_rial": ln} for _, p, _, ln in lines]
        c = _coupon_check(db, body.coupon_code, subtotal)
        discount = _coupon_discount(db, c, cl, subtotal)
        coupon_code = c.code
        c.used_count += 1
    m = db.get(ShippingMethod, body.shipping_method_id)
    if not m or not m.active:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "روش ارسال را انتخاب کنید")
    ship = 0 if (m.free_over_rial and (subtotal - discount) >= m.free_over_rial) else m.cost_rial
    total = subtotal - discount + ship
    seq = 200 + db.query(StoreOrder).count() + 1
    o = StoreOrder(code=f"SO2-{seq}", guest_name=fa_norm(body.name), guest_phone=phone, city=fa_norm(body.city),
                   address=fa_norm(body.address), postal_code=fa_norm(body.postal_code), note=fa_norm(body.note),
                   items_subtotal_rial=subtotal, discount_rial=discount, shipping_cost_rial=ship, total_rial=total,
                   coupon_code=coupon_code, shipping_method_id=m.id, shipping_name=m.name,
                   status="paid", payment_status="paid", idempotency_key=body.idempotency_key or None)
    db.add(o)
    db.flush()
    for v, p, qty, line in lines:
        db.add(StoreOrderItem(order_id=o.id, variant_id=v.id, product_id=p.id,
                              name=f"{p.name} — {v.label}", sku=v.sku, qty=qty,
                              unit_price_rial=v.price_rial, line_total_rial=line))
        v.stock_kg -= qty  # کسر قطعی موجودی هنگام پرداخت موفق
        p.stock_kg = max(0, sum(x.stock_kg for x in _variants(db, p.id)))
    db.add(AuditLog(username=o.guest_name or "مهمان", role="guest", action="order_create",
                    entity="storeorders", entity_id=o.code,
                    detail=f"مبلغ {total} ریال — {len(lines)} قلم — ارسال: {m.name}"))
    db.add(SystemLog(ts="همین حالا", username=o.guest_name or "مهمان", event="سفارش وب‌استور", ref=o.code))
    _event(db, "purchase", None, body.session)
    db.commit()
    return {"order_code": o.code, "created": True, "subtotal_rial": subtotal, "discount_rial": discount,
            "shipping_cost_rial": ship, "total_rial": total, "phone": phone,
            "message": f"پرداخت موفق — سفارش {o.code} ثبت شد؛ با کد سفارش و تلفن، وضعیت را پیگیری کنید"}


STATUS_FA = {"paid": "پرداخت‌شده — ثبت شد", "preparing": "در حال آماده‌سازی", "shipped": "ارسال شد",
             "delivered": "تحویل داده شد", "cancelled": "لغو شد — وجه بازپرداخت می‌شود",
             "return_requested": "درخواست مرجوعی — در بررسی کیفیت", "refund_approved": "مرجوع و بازپرداخت شد",
             "return_rejected": "درخواست مرجوعی پس از بررسی رد شد"}

_FLOW = [("paid", "ثبت و پرداخت"), ("preparing", "آماده‌سازی در بسته‌بندی"),
         ("shipped", "ارسال شد"), ("delivered", "تحویل داده شد")]


@router.get("/track/{order_code}")
def track_order(order_code: str, phone: str = Query(default=""), db: Session = Depends(get_db)):
    """پیگیری با احراز مالکیت: کد سفارش + شماره تلفن ثبت‌شده در همان سفارش."""
    o = db.query(StoreOrder).filter(StoreOrder.code == order_code.strip().upper()).first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارشی با این کد یافت نشد")
    if fa_key(_norm_phone(phone)) != fa_key(o.guest_phone):
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "برای مشاهده، شماره تلفن ثبت‌شده در همین سفارش لازم است — مالکیت سفارش احراز نشد")
    idx = {sid: i for i, (sid, _) in enumerate(_FLOW)}
    cur = idx.get(o.status, 1)
    steps = [{"id": sid, "name": name, "done": i <= cur, "mark": "done" if i < cur else ("current" if i == cur else "todo")}
             for i, (sid, name) in enumerate(_FLOW)]
    if o.status in ("cancelled", "return_requested", "refund_approved", "return_rejected"):
        steps = [s for s in steps if s["id"] == "paid"]
        extra = {"cancelled": "لغو سفارش", "return_requested": "درخواست مرجوعی ثبت شد — در بررسی کیفیت",
                 "refund_approved": "بازپرداخت وجه انجام شد", "return_rejected": "درخواست مرجوعی پس از بررسی رد شد"}
        steps.append({"id": o.status, "name": extra[o.status], "done": True, "mark": "done" if o.status == "refund_approved" else "warn"})
    return {
        "code": o.code, "status": o.status, "payment_status": o.payment_status,
        "status_fa": STATUS_FA.get(o.status, o.status),
        "created": o.created_at.strftime("%Y-%m-%d %H:%M") if o.created_at else "",
        "items": [{"name": i.name, "sku": i.sku, "qty": i.qty, "unit_price_rial": i.unit_price_rial,
                   "line_total_rial": i.line_total_rial} for i in db.query(StoreOrderItem).filter(StoreOrderItem.order_id == o.id).all()],
        "subtotal_rial": o.items_subtotal_rial, "discount_rial": o.discount_rial, "coupon_code": o.coupon_code,
        "shipping_name": o.shipping_name, "shipping_cost_rial": o.shipping_cost_rial,
        "tracking_code": o.tracking_code, "total_rial": o.total_rial, "steps": steps,
        "city": o.city, "address": o.address,
    }


class TicketIn(BaseModel):
    order_code: str = ""
    phone: str
    name: str = ""
    kind: str = "support"
    message: str = Field(min_length=3, max_length=500)


@router.post("/tickets", status_code=201)
def shop_ticket(body: TicketIn, db: Session = Depends(get_db)):
    """درخواست پشتیبانی یا مرجوعی — با تلفن سفارش احراز مالکیت می‌شود."""
    phone = _norm_phone(body.phone)
    o = db.query(StoreOrder).filter(StoreOrder.code == body.order_code.strip().upper()).first() if body.order_code.strip() else None
    if o is not None and fa_key(phone) != fa_key(o.guest_phone):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "شماره تلفن با سفارش مطابقت ندارد")
    if o is not None and body.kind == "return" and o.status != "delivered":
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "مرجوعی فقط برای سفارش تحویل‌شده ثبت می‌شود — وضعیت فعلی: " + STATUS_FA.get(o.status, o.status))
    seq = 100 + db.query(SupportTicket).count() + 1
    t = SupportTicket(code=f"TK-{seq}", order_code=o.code if o else "", name=fa_norm(body.name),
                      phone=phone, kind=body.kind, message=fa_norm(body.message))
    if o is not None and body.kind == "return":
        o.status = "return_requested"
        db.add(AuditLog(username="فروشگاه (مشتری)", role="guest", action="return_request",
                        entity="storeorders", entity_id=o.code, detail=t.code))
    db.add(t)
    db.commit()
    return {"code": t.code, "message": f"درخواست {t.code} ثبت شد — کارشناس پشتیبانی تماس می‌گیرد"}


class InquiryIn(BaseModel):
    name: str
    phone: str
    product_id: int = None
    qty: int = 1
    note: str = ""


@router.post("/inquiries", status_code=201)
def shop_inquiry(body: InquiryIn, db: Session = Depends(get_db)):
    if not fa_norm(body.name) or len(_norm_phone(body.phone)) < 10:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "نام و شماره تماس معتبر لازم است")
    t = SupportTicket(code=f"INQ-{100 + db.query(SupportTicket).count() + 1}",
                      name=fa_norm(body.name), phone=_norm_phone(body.phone), kind="support",
                      message=fa_norm(body.note))
    db.add(t)
    db.commit()
    return {"message": "درخواست ثبت شد — کارشناس فروش تماس می‌گیرد", "kind": "INQ", "code": t.code}


# ── سئو: نقشه سایت و robots ──
@router.get("/sitemap.xml", include_in_schema=False)
def sitemap(db: Session = Depends(get_db)):
    base = "http://188.212.96.235:8076"
    today = datetime.utcnow().strftime("%Y-%m-%d")
    urls = [f"<url><loc>{base}/</loc><lastmod>{today}</lastmod><priority>1.0</priority></url>",
            f"<url><loc>{base}/shop</loc><lastmod>{today}</lastmod><priority>0.9</priority></url>",
            f"<url><loc>{base}/pages/about</loc></url>", f"<url><loc>{base}/pages/faq</loc></url>",
            f"<url><loc>{base}/pages/terms</loc></url>", f"<url><loc>{base}/pages/shipping</loc></url>",
            f"<url><loc>{base}/pages/privacy</loc></url>", f"<url><loc>{base}/pages/contact</loc></url>"]
    for p in db.query(Product).filter(Product.active == True).all():  # noqa: E712
        urls.append(f"<url><loc>{base}/shop/product/{p.id}</loc><lastmod>{today}</lastmod><priority>0.8</priority></url>")
    return Response(content=f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{"".join(urls)}</urlset>',
                    media_type="application/xml")


@router.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots():
    return ("User-agent: *\nAllow: /\nDisallow: /app\nDisallow: /login\n"
            "Sitemap: http://188.212.96.235:8076/api/shop/sitemap.xml\n")


# ── دستیار هوشمند فروشگاه — پاسخ مشتریان از روی داده واقعی سایت (قیمت/ارسال/مرجوعی/پیگیری/سوالات) ──
class AssistantIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)


_ASSISTANT_CHIPS = ["قیمت محصولات", "هزینه ارسال", "شرایط مرجوعی", "پیگیری سفارش", "ساعت کاری و تماس"]
_STOPWORDS = {"چقدر", "چند", "قیمت", "قیمتش", "بها", "چیه", "چیست", "است", "لطفا", "میخوام", "میخوام", "بدون",
              "با", "برای", "از", "به", "و", "در", "که", "که", "را", "نیست", "هست", "داره", "دارید", "میشه",
              "کنم", "چه", "کجا", "چطور", "چگونه", "پس", "هم", "یک", "ی", "تا", "رو", "های", "این", "اون",
              "حدود", "میشه", "میخواستم", "میخام", "میشه", "اند", "است", "تومان", "ریال", "دوست", "داری"}


def _toman_fa(r: int) -> str:
    t = f"{r // 10:,}".replace(",", "٬")
    return f"{to_fa_digits(t)} تومان"


def _assistant_products(db, tokens):
    """جستجوی محصول با نشانه‌های پرسش — خروجی: تا ۳ محصول با کمترین قیمت تنوع فعال"""
    tks = [fa_key(t) for t in tokens if len(t) > 1]
    out = []
    for p in db.query(Product).filter(Product.active == True).all():  # noqa: E712
        nk = fa_key(p.name)
        if tks and not any(t in nk or nk in t for t in tks):
            continue
        vs = [v for v in _variants(db, p.id) if v.active and v.stock_kg > 0] or _variants(db, p.id)
        if not vs:
            continue
        imgs = _images(db, p.id)
        out.append({"id": p.id, "name": p.name, "price_rial": min(v.price_rial for v in vs),
                    "img": imgs[0].url if imgs else "", "category": category_of(p)})
    out.sort(key=lambda x: x["price_rial"])
    return out[:3]


@router.post("/assistant")
def shop_assistant(body: AssistantIn, db: Session = Depends(get_db)):
    q = fa_norm(body.message)
    ql = q.lower()
    content = get_content(db)
    faqs = content.get("faq", [])
    contact = content.get("contact", {})
    chips = list(_ASSISTANT_CHIPS)
    extra = {}
    tokens = [t for t in q.split(" ") if t and t not in _STOPWORDS]
    code_m = re.search(r"[A-Z]{1,3}\d{1,3}-\d{1,4}", body.message.upper())
    phone_m = re.search(r"09\d{9}", q)
    has = lambda *ws: any(w in ql for w in ws)  # noqa: E731

    # ۱) سلام و آغاز گفت‌وگو
    if has("سلام", "درود", "وقت بخیر", "hello", "hi") and len(tokens) <= 2:
        return {"intent": "greet", "chips": chips,
                "reply": "سلام و خوش‌آمد! 🌾 من دستیار کشتیار هستم.\nدرباره قیمت‌ها، ارسال، مرجوعی، کد بچ یا پیگیری سفارش هرچه بپرسید پاسخ می‌گیرید؛ یا یکی از پیشنهادها را بزنید."}
    if has("ممنون", "مرسی", "سپاس", "خداحافظ", "بدرود"):
        return {"intent": "bye", "chips": chips, "reply": "خواهش می‌کنم! خرید خوبی داشته باشید 🌾\nهر وقت سوالی شد همین‌جا هستم."}

    # ۲) پیگیری سفارش — کد (+ تلفن برای احراز مالکیت، مثل صفحه پیگیری)
    if code_m:
        intent = "track"
        o = db.query(StoreOrder).filter(StoreOrder.code == code_m.group(0)).first()
        if not o:
            reply = f"سفارشی با کد {code_m.group(0)} پیدا نشد؛ کد را از پیامک تأیید سفارش ببینید (مثل SO2-201)."
        elif not phone_m:
            reply = "کد سفارش را دیدم. برای حفظ حریم خصوصی و احراز مالکیت، شماره تلفن ثبت‌شده در همان سفارش را هم بفرستید (مثال: 09120000000)."
            chips = ["ساعت کاری و تماس"] + chips[:2]
        elif fa_key(_norm_phone(phone_m.group(0))) != fa_key(o.guest_phone):
            reply = "این شماره با تلفن ثبت‌شده در سفارش مطابقت ندارد. مالک سفارش فقط با همان شماره می‌تواند وضعیت را ببیند."
        else:
            items_n = len(db.query(StoreOrderItem).filter(StoreOrderItem.order_id == o.id).all())
            reply = (f"سفارش {o.code} — وضعیت فعلی: {STATUS_FA.get(o.status, o.status)}\n"
                     f"مبلغ کل: {_toman_fa(o.total_rial)} | اقلام: {to_fa_digits(items_n)} مورد\n"
                     + (f"کد رهگیری مرسوله: {to_fa_digits(o.tracking_code)}" if o.tracking_code else "هنوز کد رهگیری مرسوله صادر نشده است.")
                     + "\nجزئیات کامل و تاریخچه مراحل در صفحه «پیگیری سفارش» همین کد.")
            extra["order"] = {"code": o.code, "status": o.status, "status_fa": STATUS_FA.get(o.status, o.status),
                              "tracking_code": o.tracking_code or "", "total_rial": o.total_rial}
        return {"intent": intent, "chips": chips, "reply": reply, **extra}

    # ۳) قیمت و محصولات — جستجو روی نام واقعی کالاها؛ «چقدر/قیمت» بی‌هدف، پیش از شاخه ارسال نمی‌گیرد
    prods = _assistant_products(db, tokens)
    if prods:
        lines = [f"• {p['name']} — از {_toman_fa(p['price_rial'])}" for p in prods]
        return {"intent": "price", "chips": chips,
                "reply": ("قیمت‌های به‌روز فروشگاه (تومان):\n" + "\n".join(lines)
                          + "\nبرای دیدن تنوع‌های بسته‌بندی و عکس‌ها، کارت محصول را باز کنید."),
                "products": prods}

    # ۳٫۵) ارسال و هزینه و زمان آن — از روش‌های واقعی ثبت‌شده (پیش از شاخه عمومی قیمت تا «هزینه ارسال چقدره؟» خطا نگیرد)
    if has("ارسال", "پست", "پیک", "باربری", "تحویل", "چند روز", "لوجستیک", "مرسوله"):
        ms = db.query(ShippingMethod).filter(ShippingMethod.active == True).order_by(ShippingMethod.sort).all()  # noqa: E712
        lines = [f"• {m.name}: {_toman_fa(m.cost_rial)} | {m.eta_fa}"
                 + (f" | رایگان بالای {_toman_fa(m.free_over_rial)}" if m.free_over_rial else "")
                 for m in ms]
        return {"intent": "shipping", "chips": chips,
                "reply": "روش‌های ارسال و هزینه دقیق هر کدام (پیش از پرداخت هم نمایش داده می‌شود):\n" + "\n".join(lines)
                         + "\nبسته‌های میوه با بسته‌بندی هوادار و کارتن سورت ارسال می‌شوند."}

    # ۳٫۶) قیمت عمومی — وقتی نام محصول ذکر نشده
    if has("قیمت", "چند", "چقدر", "بها", "ارزان", "گران", "خرید"):
        allp = _assistant_products(db, [])[:4]
        lines = [f"• {p['name']} — از {_toman_fa(p['price_rial'])}" for p in allp]
        return {"intent": "price", "chips": chips, "products": allp,
                "reply": ("همه قیمت‌ها به تومان است. لیست کالاها:\n" + "\n".join(lines)
                          + "\nنام محصول را بگویید تا دقیق‌تر راهنمایی کنم (مثلاً «قیمت زعفران»).")}

    # ۵) مرجوعی و بازپرداخت
    if has("مرجوع", "برگشت", "بازگشت", "بازپرداخت", "گارانتی", "ضمانت", "پس دادن"):
        return {"intent": "return", "chips": chips,
                "reply": "تا ۷ روز پس از تحویل، در صورت مغایرت کیفیت، از صفحه «پیگیری سفارش» یا «پشتیبانی» درخواست مرجوعی ثبت کنید؛ "
                         "پس از تأیید کیفیت، وجه بازپرداخت می‌شود و کالا به انبار برمی‌گردد."}

    # ۶) کد بچ و رهگیری اصالت
    if has("بچ", "رهگیری", "اصالت", "قطعه", "برداشت"):
        return {"intent": "batch", "chips": chips,
                "reply": "کد بچ، شناسه یکتای هر محموله برداشت است که روی بسته و صفحه محصول درج می‌شود؛ "
                         "با آن می‌دانید محصول از کدام قطعه باغ و در چه تاریخی برداشت شده. در صفحه محصول، بخش «کد بچ» آن را ببینید."}

    # ۷) کوپن و تخفیف — از کدهای واقعی فعال
    if has("تخفیف", "کوپن", "حراج", "کد تخفیف"):
        c = db.query(Coupon).filter(Coupon.active == True).first()  # noqa: E712
        if c:
            val = f"{to_fa_digits(c.value)}٪" if c.kind == "percent" else _toman_fa(c.value)
            return {"intent": "coupon", "chips": chips,
                    "reply": f"کد تخفیف فعال: «{c.code}» — {val} تخفیف برای سفارش بالای {_toman_fa(c.min_purchase_rial)}؛ "
                             f"در مرحله پرداخت در قسمت «کد تخفیف» وارد کنید."}
        return {"intent": "coupon", "chips": chips, "reply": "فعلاً کد تخفیف فعالی نداریم؛ تخفیف‌های بعدی را در همین چت و صفحه اصلی اعلام می‌کنیم."}

    # ۸) تماس و ساعت کاری
    if has("تماس", "تلفن", "شماره", "ساعت", "نشانی", "آدرس", "نشانی", "اینستاگرام", "پشتیبانی", "کارشناس", "انسانی"):
        return {"intent": "contact", "chips": chips,
                "reply": f"تلفن پشتیبانی: {contact.get('phone', '')} ({contact.get('hours', '')})\n"
                         f"نشانی: {contact.get('address', '')}\nاینستاگرام: {contact.get('instagram', '')}"}

    # ۹) خرید مهمان و حساب کاربری
    if has("ثبت‌نام", "ثبت نام", "حساب", "عضویت", "لاگین", "ورود"):
        return {"intent": "guest", "chips": chips,
                "reply": "خرید بدون ثبت‌نام ممکن است — تکمیل خرید مهمان فقط با نام، تلفن و نشانی. "
                         "با کد سفارش و شماره تلفن، وضعیت سفارش را هر لحظه در صفحه «پیگیری سفارش» ببینید."}

    # ۱۰) واحد پول
    if has("تومان", "ریال"):
        return {"intent": "currency", "chips": chips,
                "reply": "همه قیمت‌های سایت و پنل به تومان و یکدست است؛ مبلغ نهایی پیش از پرداخت شفاف نمایش داده می‌شود."}

    # ۱۱) جای‌گذاری هوشمند روی سوالات متداول — بیشترین اشتراک واژه
    qks = {fa_key(t) for t in tokens if len(t) > 1}
    best, bs = None, 0
    for f in faqs:
        s = len(qks & {fa_key(w) for w in fa_norm(f["q"] + " " + f["a"]).split(" ") if len(w) > 1})
        if s > bs:
            best, bs = f, s
    if best and bs >= 1:
        return {"intent": "faq", "chips": chips, "reply": f"{best['a']}"}

    # ۱۲) پاسخ عمومی
    return {"intent": "other", "chips": chips,
            "reply": "برای این پرسش پاسخ آماده‌ای ندارم؛ ولی همکاران ما در پشتیبانی راهنمایتان هستند:\n"
                     f"تلفن {contact.get('phone', '')} ({contact.get('hours', '')}) — یا از صفحه «تماس با ما» پیام بگذارید."}
