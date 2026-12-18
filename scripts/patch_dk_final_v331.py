# -*- coding: utf-8 -*-
"""patch_dk_final_v331.py — مسیر /shop prefix + پورت 8076/0.0.0.0 در بسته + فرم مدیر دیجی‌کالایی"""
import io, os, ast

F = os.path.join(os.path.dirname(__file__), "..", "frontend", "src")

# ۱) main.jsx — همه مسیرهای /shop و زیرمسیرها
p = os.path.join(F, "main.jsx"); s = io.open(p, encoding="utf-8").read()
old = "  if (path === '/shop') return <Shop />"
new = "  if (path.startsWith('/shop')) return <Shop />"
assert old in s; s = s.replace(old, new); io.open(p, "w", encoding="utf-8").write(s)

# ۲) بسته پرتیبل — میزبان و پورت قابل دسترسی از شبکه
p = os.path.join(os.path.dirname(__file__), "build_portable_system.py"); s = io.open(p, encoding="utf-8").read()
s = s.replace('--host 127.0.0.1 --port 8000', '--host 0.0.0.0 --port 8076')
s = s.replace('http://127.0.0.1:8000', 'http://127.0.0.1:8076')
io.open(p, "w", encoding="utf-8").write(s)

# ۳) AdminDash — فرم محتوا با تیکر، هیرو و شگفت‌انگیز
p = os.path.join(F, "dashboards", "AdminDash.jsx"); s = io.open(p, encoding="utf-8").read()
old = '''const DEF_CONTENT = {
  hero_badge: "فروش آنلاین مستقیم از باغ — بدون واسطه",
  banners: [
    { title: "انار و انگور تازه برداشت", sub: "امروز از باغ، فردا روی میز شما", cta: "خرید میوه تازه" },
    { title: "زعفران و خشکبار ممتاز", sub: "بسته‌بندی هدیه", cta: "مشاهده" },
    { title: "آب‌انار طبیعی ۱۰۰٪", sub: "بدون شکر افزوده", cta: "سفارش دهید" },
  ],
  about_title: "مجموعه کشت و صنعت کشتیار",
  about_body: "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم...",
  stats: [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
  contact: { phone: "۰۲۱-۹۱۰۰۰۰۰۰", address: "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار", hours: "شنبه تا پنجشنبه ۸ تا ۱۸", instagram: "@keshtyar360" },
}'''
new = '''const DEF_CONTENT = {
  ticker: "🍓 ویژه برداشت پاییز: ارسال رایگان برای سفارش‌های بالای ۵۰۰ هزار تومان — مستقیم از باغ تا سفره",
  hero: { title: "با کشتیار، تازه‌ترین برداشت روز را بخرید!", sub: "بدون واسطه، با رهگیری کامل کد بچ", cta: "شروع خرید", sub2: "تا ۲۵٪ تخفیف شگفت‌انگیز امروز" },
  hero_badge: "فروش آنلاین مستقیم از باغ — بدون واسطه",
  services: [["🛒", "سفارش آسان"], ["🚚", "ارسال سریع"], ["🔍", "رهگیری بچ"], ["🏅", "تضمین کیفیت"], ["💳", "پرداخت امن"], ["🎧", "پشتیبانی"], ["↩️", "مرجوعی آسان"], ["🎁", "بسته‌بندی هدیه"]],
  banners: [
    { title: "انار درجه یک تازه برداشت", sub: "سورت‌شده و بسته‌بندی بهداشتی", cta: "مشاهده" },
    { title: "زعفران دسته اول", sub: "۴٫۶ گرمی با بسته‌بندی هدیه", cta: "خرید کنید" },
    { title: "آب‌انار طبیعی ۱۰۰٪", sub: "بدون شکر افزوده از میوه خود باغ", cta: "سفارش دهید" },
    { title: "انگور عسکری رسید", sub: "برداشت امروز از قطعه‌های خودمان", cta: "مشاهده" },
  ],
  amazing: [{ id: 1, pct: 15 }, { id: 2, pct: 10 }, { id: 4, pct: 12 }],
  about_title: "مجموعه کشت و صنعت کشتیار",
  about_body: "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم...",
  stats: [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
  contact: { phone: "۰۲۱-۹۱۰۰۰۰۰۰", address: "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار", hours: "شنبه تا پنجشنبه ۸ تا ۱۸", instagram: "@keshtyar360" },
}'''
assert old in s; s = s.replace(old, new)

old2 = '''      <Panel title="محتوای وب‌سایت عمومی و فروشگاه" sub={<Chip tone="vio">نسخه ۳٫۳</Chip>}>
        <div className="webcard">
          <span className="wlbl">برچسب بالای هیرو (بخش برجسته فروشگاه)</span>
          <input value={c.hero_badge || ''} onChange={(e) => setC({ ...c, hero_badge: e.target.value })} />
          {c.banners.map((b, i) => (
            <div key={i} style={{ borderTop: '1px dashed var(--line)', paddingTop: 10, marginTop: 10 }}>
              <span className="wlbl">بنر {i === 0 ? 'اصلی هیرو (نمایش بزرگ)' : `${i + 1} (نوار بنرها)`}</span>
              <div className="wrow">
                <input value={b.title} onChange={(e) => setB(i, 'title', e.target.value)} placeholder="عنوان بنر" />
                <input value={b.sub} onChange={(e) => setB(i, 'sub', e.target.value)} placeholder="زیرعنوان" />
                <input value={b.cta} onChange={(e) => setB(i, 'cta', e.target.value)} placeholder="متن دکمه" />
              </div>
            </div>
          ))}'''
new2 = '''      <Panel title="محتوای وب‌سایت عمومی و فروشگاه (طرح دیجی‌کالا)" sub={<Chip tone="vio">نسخه ۳٫۳٫۱</Chip>}>
        <div className="webcard">
          <span className="wlbl">نوار کمپین بالای سایت (تیکر)</span>
          <input value={c.ticker || ''} onChange={(e) => setC({ ...c, ticker: e.target.value })} />
          <span className="wlbl">هیرو کمپین تمام‌عرض</span>
          <div className="wrow">
            <input value={c.hero?.title || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, title: e.target.value } })} placeholder="عنوان بزرگ" />
            <input value={c.hero?.sub || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, sub: e.target.value } })} placeholder="زیرعنوان" />
          </div>
          <div className="wrow">
            <input value={c.hero?.sub2 || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, sub2: e.target.value } })} placeholder="خط طلایی (مثلاً تا ۲۵٪ تخفیف)" />
            <input value={c.hero?.cta || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, cta: e.target.value } })} placeholder="متن دکمه" />
          </div>
          <span className="wlbl">پیشنهاد شگفت‌انگیز — محصول و درصد تخفیف واقعی</span>
          {(c.amazing || []).map((a, i) => (
            <div className="wrow" key={i}>
              <input type="number" value={a.id} onChange={(e) => { const arr = [...c.amazing]; arr[i] = { ...a, id: Number(e.target.value) }; setC({ ...c, amazing: arr }) }} placeholder="شناسه محصول" />
              <input type="number" value={a.pct} onChange={(e) => { const arr = [...c.amazing]; arr[i] = { ...a, pct: Number(e.target.value) }; setC({ ...c, amazing: arr }) }} placeholder="درصد تخفیف" />
              <button className="okbtn" onClick={() => setC({ ...c, amazing: c.amazing.filter((_, k) => k !== i) })}>حذف</button>
            </div>
          ))}
          <button className="okbtn" style={{ marginTop: 6 }} onClick={() => setC({ ...c, amazing: [...(c.amazing || []), { id: 1, pct: 10 }] })}>+ افزودن پیشنهاد شگفت‌انگیز</button>
          <span className="wlbl">بنرهای کمپین (۴ کارت رنگی زیر شگفت‌انگیز)</span>
          {c.banners.map((b, i) => (
            <div className="wrow" key={i}>
              <input value={b.title} onChange={(e) => setB(i, 'title', e.target.value)} placeholder="عنوان بنر" />
              <input value={b.sub} onChange={(e) => setB(i, 'sub', e.target.value)} placeholder="زیرعنوان" />
              <input value={b.cta} onChange={(e) => setB(i, 'cta', e.target.value)} placeholder="متن دکمه" />
            </div>
          ))}'''
assert old2 in s; s = s.replace(old2, new2)
io.open(p, "w", encoding="utf-8").write(s)

# بررسی سینتکس با بیلد
print("✅ مسیر /shop prefix + پورت ۸۰۷۶ + فرم مدیر دیجی‌کالایی")
