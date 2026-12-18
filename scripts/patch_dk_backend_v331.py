# -*- coding: utf-8 -*-
"""patch_dk_backend_v331.py — محتوای ویترین به سبک دیجی‌کالا: تیکر، هیرو، سرویس‌ها، ۴ بنر، شگفت‌انگیز با درصد تخفیف واقعی"""
import io, os, ast

R = os.path.join(os.path.dirname(__file__), "..", "backend", "app")
p = os.path.join(R, "routers", "shop.py")
s = io.open(p, encoding="utf-8").read()

old = '''DEFAULT_CONTENT = {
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
}'''

new = '''DEFAULT_CONTENT = {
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

AMAZING_DISCOUNTS = {}  # شناسه محصول → درصد تخفیف فعال (از محتوای مدیر)'''
assert old in s; s = s.replace(old, new)

# درج درصدها هنگام خواندن محصولات
old2 = '''    rows = db.query(Product).filter(Product.active == True).all()  # noqa: E712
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
    return {"products": out, "categories": sorted({category_of(p) for p in rows})}'''
new2 = '''    global AMAZING_DISCOUNTS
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
    return {"products": out, "categories": sorted({category_of(p) for p in rows})}'''
assert old2 in s; s = s.replace(old2, new2)
io.open(p, "w", encoding="utf-8").write(s)

# اعتبارسنجی PUT مدیر — بنر ۱ تا ۶ + شگفت‌انگیز اختیاری
p = os.path.join(R, "routers", "admin.py")
s = io.open(p, encoding="utf-8").read()
old3 = '''    if not isinstance(c.get("banners"), list) or len(c["banners"]) != 3:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "سه بنر لازم است")'''
new3 = '''    if not isinstance(c.get("banners"), list) or not (1 <= len(c["banners"]) <= 6):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "بین ۱ تا ۶ بنر لازم است")
    for a in c.get("amazing", []):
        if not isinstance(a.get("id"), int) or not isinstance(a.get("pct"), int) or not (0 <= a["pct"] <= 90):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "پیشنهاد شگفت‌انگیز باید شناسه محصول و درصد ۰ تا ۹۰ داشته باشد")'''
assert old3 in s; s = s.replace(old3, new3)
io.open(p, "w", encoding="utf-8").write(s)

for f in [os.path.join(R, "routers", "shop.py"), os.path.join(R, "routers", "admin.py")]:
    ast.parse(io.open(f, encoding="utf-8").read())
print("✅ backend دیجی‌کالایی ۳٫۳٫۱ (تیکر/هیرو/سرویس/۴بنر/شگفت‌انگیز + اعتبارسنجی)")
