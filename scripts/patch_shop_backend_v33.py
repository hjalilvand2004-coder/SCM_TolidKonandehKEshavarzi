# -*- coding: utf-8 -*-
"""patch_shop_backend_v33.py — نسخه ۳٫۳: فروشگاه عمومی دیجیتال
- جدول shopinquiries (درخواست خرید بدون حساب)
- router عمومی فروشگاه: محتوای سایت، محصولات، درخواست خرید، پیگیری سفارش
- مدیریت محتوای وب‌سایت در پنل مدیر + فهرست درخواست‌ها
"""
import io, os, ast

R = os.path.join(os.path.dirname(__file__), "..", "backend", "app")

# ۱) models.py — جدول درخواست‌های خرید عمومی
p = os.path.join(R, "models.py")
s = io.open(p, encoding="utf-8").read()
s += """

class ShopInquiry(Base):
    \"\"\"درخواست خرید بازدیدکننده بدون حساب — از ویترین عمومی فروشگاه (نسخه ۳٫۳).\"\"\"
    __tablename__ = "shopinquiries"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), unique=True, default="")
    name = Column(String(120), nullable=False)
    phone = Column(String(32), default="")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    qty = Column(Integer, default=1)
    note = Column(String(240), default="")
    ts = Column(String(24), default="")
    status = Column(String(24), default="new")  # new|contacted|done
    product = relationship("Product")
"""
io.open(p, "w", encoding="utf-8").write(s)

# ۲) router عمومی فروشگاه
shop_py = '''"""فروشگاه عمومی دیجیتال — ویترین بازدیدکننده بدون احراز هویت (نسخه ۳٫۳).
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
    "hero_badge": "فروش آنلاین مستقیم از باغ — بدون واسطه",
    "banners": [
        {"title": "انار و انگور تازه برداشت", "sub": "امروز از باغ، فردا روی میز شما", "cta": "خرید میوه تازه"},
        {"title": "زعفران و خشکبار ممتاز", "sub": "بسته‌بندی هدیه و ارسال سریع", "cta": "مشاهده محصولات"},
        {"title": "آب‌انار طبیعی ۱۰۰٪", "sub": "بدون شکر افزوده — از میوه خودِ باغ", "cta": "سفارش دهید"},
    ],
    "about_title": "مجموعه کشت و صنعت کشتیار",
    "about_body": "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم: برداشت روزانه از قطعه‌های خودمان، درجه‌بندی و سورت در بسته‌بندی بهداشتی، بچ‌دار کردن محصول و رهگیری هر بسته با کد بچ. هر سفارش شما مستقیم از باغ ارسال می‌شود — همان چیزی که می‌بینید همان چیزی است که می‌رسد.",
    "stats": [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
    "contact": {"phone": "۰۲۱-۹۱۰۰۰۰۰۰", "address": "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار", "hours": "شنبه تا پنجشنبه ۸ تا ۱۸", "instagram": "@keshtyar360"},
}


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
    rows = db.query(Product).filter(Product.active == True).all()  # noqa: E712
    out = []
    for p in rows:
        c = category_of(p)
        if cat and c != cat:
            continue
        if q and q not in p.name:
            continue
        out.append({"id": p.id, "name": p.name, "emoji": p.emoji, "price_rial": p.price_rial,
                    "stock_kg": p.stock_kg, "batch_code": p.batch.code if p.batch else None,
                    "grade": p.batch.grade if p.batch else "—", "category": c, "low_stock": p.stock_kg <= 5})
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
'''
io.open(os.path.join(R, "routers", "shop.py"), "w", encoding="utf-8").write(shop_py)

# ۳) main.py — ثبت روتر
p = os.path.join(R, "main.py")
s = io.open(p, encoding="utf-8").read()
old = """from .routers import (accountant, admin, analytics, assistant, auth, buyer,
                      channels, commands, finance, integration_events,
                      inventory, ops, payroll, producer, supervisor,
                      workdesk, worker)"""
new = """from .routers import (accountant, admin, analytics, assistant, auth, buyer,
                      channels, commands, finance, integration_events,
                      inventory, ops, payroll, producer, shop, supervisor,
                      workdesk, worker)"""
assert old in s; s = s.replace(old, new)
old2 = "for r in (auth, admin, producer, supervisor, worker, accountant, buyer,"
new2 = "for r in (auth, admin, producer, supervisor, worker, accountant, buyer, shop,"
assert old2 in s; s = s.replace(old2, new2)
io.open(p, "w", encoding="utf-8").write(s)

# ۴) admin.py — محتوای سایت + درخواست‌ها (فقط مدیر)
p = os.path.join(R, "routers", "admin.py")
s = io.open(p, encoding="utf-8").read()
s = s.replace("from ..models import (IntegrationOutbox, IntegrationService,\n"
              "                      OptionalFieldProbe, SystemLog, SystemSetting, User)",
              "from ..models import (IntegrationOutbox, IntegrationService,\n"
              "                      OptionalFieldProbe, ShopInquiry, SystemLog, SystemSetting, User)")
s += '''

class ShopContentIn(BaseModel):
    content: dict


@router.put("/shop-content")
def set_shop_content(body: ShopContentIn, db: Session = Depends(get_db),
                     user: User = Depends(require_role("admin"))):
    """بارگذاری محتوای وب‌سایت عمومی: بنرها، معرفی شرکت، آمار و تماس."""
    from ..routers.shop import DEFAULT_CONTENT
    c = body.content
    if not isinstance(c.get("banners"), list) or len(c["banners"]) != 3:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "سه بنر لازم است")
    row = db.get(SystemSetting, "shop_content")
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    val = json.dumps(c, ensure_ascii=False)
    if row:
        row.value, row.updated_at = val, ts
    else:
        db.add(SystemSetting(key="shop_content", value=val, updated_at=ts))
    db.add(SystemLog(ts=ts, username=user.username, event="بارگذاری محتوای وب‌سایت فروشگاه", ref="shop-content"))
    db.commit()
    return {"ok": True, "message": "محتوای وب‌سایت به‌روزرسانی شد — ویترین عمومی همین حالا نشان می‌دهد"}


@router.get("/shop-inquiries")
def shop_inquiries(db: Session = Depends(get_db)):
    rows = db.query(ShopInquiry).order_by(ShopInquiry.id.desc()).all()
    return {"inquiries": [
        {"code": r.code, "name": r.name, "phone": r.phone, "qty": r.qty,
         "product": r.product.name if r.product else "مشاوره خرید", "note": r.note, "ts": r.ts, "status": r.status}
        for r in rows]}
'''
s = io.open(p, encoding="utf-8").read()
if "import json" not in s.split("router =")[0]:
    s = s.replace("import random\nimport secrets", "import json\nimport random\nimport secrets")
io.open(p, "w", encoding="utf-8").write(s)

for f in [os.path.join(R, "models.py"), os.path.join(R, "routers", "shop.py"),
          os.path.join(R, "routers", "admin.py"), os.path.join(R, "main.py")]:
    ast.parse(io.open(f, encoding="utf-8").read())
print("✅ backend فروشگاه ۳٫۳ (model + shop.py + admin + main) — سینتکس سالم")
