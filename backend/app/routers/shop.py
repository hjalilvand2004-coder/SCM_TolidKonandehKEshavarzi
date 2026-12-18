"""فروشگاه عمومی دیجیتال — ویترین بازدیدکننده بدون احراز هویت (نسخه ۳٫۳).
محتوای وب‌سایت (بنرها، معرفی شرکت، تماس) را مدیر از پنل بارگذاری می‌کند؛
محصولات واقعی از مرجع واحد موجودی می‌آیند و درخواست خرید بدون حساب ثبت می‌شود."""
import json
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Order, OrderItem, Product, ShopInquiry

router = APIRouter(prefix="/api/shop", tags=["shop"])

DEFAULT_CONTENT = {
    "ticker": "🍓 ویژه برداشت پاییز: ارسال رایگان برای سفارش‌های بالای ۵۰۰ هزار تومان — مستقیم از باغ تا سفره",
    "hero": {"title": "با کشتیار، تازه‌ترین برداشت روز را بخرید!", "sub": "بدون واسطه، با رهگیری کامل کد بچ",
             "cta": "شروع خرید", "sub2": "تا ۲۵٪ تخفیف شگفت‌انگیز امروز"},
    "hero_badge": "فروش آنلاین مستقیم از باغ — بدون واسطه",
    "services": [["🛒", "سفارش آسان"], ["🚚", "ارسال سریع"], ["🔍", "رهگیری بچ"], ["🏅", "تضمین کیفیت"],
                 ["💳", "پرداخت امن"], ["🎧", "پشتیبانی"], ["↩️", "مرجوعی آسان"], ["🎁", "بسته‌بندی هدیه"]],
    "banners": [
        {"title": "انار درجه یک تازه برداشت", "sub": "سورت‌شده و بسته‌بندی بهداشتی", "cta": "مشاهده"},
        {"title": "زعفران دسته اول", "sub": "۴٫۶ گرمی با بسته‌بندی هدیه", "cta": "خرید کنید"},
        {"title": "آب‌انار طبیعی ۱۰۰٪", "sub": "بدون شکر افزوده از میوه خود باغ", "cta": "سفارش دهید"},
        {"title": "انگور عسکری رسید", "sub": "برداشت امروز از قطعه‌های خودمان", "cta": "مشاهده"},
    ],
    "amazing": [{"id": 1, "pct": 15}, {"id": 2, "pct": 10}, {"id": 4, "pct": 12}],
    "about_title": "مجموعه کشت و صنعت کشتیار",
    "about_body": "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم: برداشت روزانه از قطعه‌های خودمان، درجه‌بندی و سورت در بسته‌بندی بهداشتی، بچ‌دار کردن محصول و رهگیری هر بسته با کد بچ. هر سفارش شما مستقیم از باغ ارسال می‌شود — همان چیزی که می‌بینید همان چیزی است که می‌رسد.",
    "stats": [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
    "contact": {"phone": "۰۲۱-۹۱۰۰۰۰۰۰", "address": "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار", "hours": "شنبه تا پنجشنبه ۸ تا ۱۸", "instagram": "@keshtyar360"},
}

AMAZING_DISCOUNTS = {}  # شناسه محصول → درصد تخفیف فعال (از محتوای مدیر)


def get_content(db: Session) -> dict:
    from ..models import SystemSetting
    row = db.get(SystemSetting, "shop_content")
    if not row or not row.value:
        return DEFAULT_CONTENT
    try:
        return {**DEFAULT_CONTENT, **json.loads(row.value)}
    except Exception:
        return DEFAULT_CONTENT


def category_of(p: Product) -> str:
    n = (p.name or "") + (p.emoji or "")
    for kw, cat in [("انار", "انار"), ("انگور", "انگور"), ("زعفران", "زعفران"), ("خرما", "خرما"),
                    ("کشمش", "کشمش"), ("آب‌انار", "آبمیوه"), ("آب انار", "آبمیوه"), ("بادام", "خشکبار"),
                    ("پسته", "خشکبار"), ("گردو", "خشکبار")]:
        if kw in n or kw in (p.emoji or ""):
            return cat
    return "سایر"


class InquiryIn(BaseModel):
    name: str
    phone: str = ""
    product_id: int = 0
    qty: int = 1
    note: str = ""


@router.get("/content")
def shop_content(db: Session = Depends(get_db)):
    """محتوای ویترین — بنرها، معرفی شرکت، آمار و تماس؛ همه از پنل مدیر قابل ویرایش."""
    return get_content(db)


@router.get("/products")
def shop_products(q: str = "", cat: str = "", db: Session = Depends(get_db)):
    """محصولات قابل فروش برای بازدیدکننده — بدون ورود؛ از موجودی واقعی."""
    global AMAZING_DISCOUNTS
    c = get_content(db)
    AMAZING_DISCOUNTS = {a["id"]: min(90, max(0, a["pct"])) for a in c.get("amazing", []) if a.get("id")}
    rows = db.query(Product).filter(Product.active == True).all()  # noqa: E712
    out = []
    for p in rows:
        cat_name = category_of(p)
        if cat and cat_name != cat:
            continue
        if q and q not in p.name:
            continue
        pct = AMAZING_DISCOUNTS.get(p.id, 0)
        out.append({"id": p.id, "name": p.name, "emoji": p.emoji, "price_rial": p.price_rial,
                    "stock_kg": p.stock_kg, "batch_code": p.batch.code if p.batch else None,
                    "grade": p.batch.grade if p.batch else "—", "category": cat_name, "low_stock": p.stock_kg <= 5,
                    "discount_pct": pct, "final_rial": round(p.price_rial * (100 - pct) / 100 / 1000) * 1000 if pct else p.price_rial})
    return {"products": out, "categories": sorted({category_of(p) for p in rows})}


@router.post("/inquiries", status_code=201)
def shop_inquiry(body: InquiryIn, db: Session = Depends(get_db)):
    """درخواست خرید بدون حساب — بازدیدکننده فقط نام و تلفن می‌دهد؛ تیم فروش پیگیری می‌کند."""
    if not body.name.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "نام را وارد کنید")
    p = db.get(Product, body.product_id) if body.product_id else None
    seq = 100 + db.query(ShopInquiry).count() + 1
    from datetime import datetime
    iq = ShopInquiry(code=f"INQ-{seq}", name=body.name.strip(), phone=body.phone.strip(),
                     product_id=p.id if p else None, qty=max(1, body.qty),
                     note=body.note.strip()[:240], ts=datetime.now().strftime("%Y-%m-%d %H:%M"))
    db.add(iq)
    db.commit()
    pname = p.name if p else "مشاوره خرید"
    return {"ok": True, "code": iq.code,
            "message": f"درخواست شما برای «{pname}» با کد {iq.code} ثبت شد — کارشناس فروش تا چند ساعت آینده تماس می‌گیرد"}


@router.get("/track/{order_code}")
def track_order(order_code: str, db: Session = Depends(get_db)):
    """پیگیری عمومی سفارش با کد — فقط وضعیت و اقلام، بدون داده شخصی خریدار."""
    o = db.query(Order).filter(Order.code == order_code.upper()).first()
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "سفارشی با این کد یافت نشد")
    status_fa = {"pending_payment": "در انتظار پرداخت", "processing": "آماده‌سازی", "shipping": "در حمل",
                 "delivered": "تحویل‌شده", "return_requested": "درخواست مرجوعی"}
    return {"code": o.code, "status": o.status, "status_fa": status_fa.get(o.status, o.status),
            "items": [{"name": i.product.name, "qty": i.qty, "price_rial": i.price_rial} for i in o.items],
            "total_rial": o.total_rial}
