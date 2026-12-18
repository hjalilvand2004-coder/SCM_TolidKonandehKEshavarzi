/* صفحه اصلی فروشگاه — بازسازی دقیق ساختار دیجی‌کالا: تیکر، هدر، ناوبری، هیرو کمپین، سرویس‌ها،
   شگفت‌انگیز با تایمر، بنرها، کاروسل‌های دسته، دایره‌ها، معرفی شرکت، فوتر، پشتیبانی شناور */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { useToast } from '../components/ui.jsx'
import { addToCart, cartCount, toman } from '../shopcart.js'
import { DkCard, DkLogo, fa, useCountdown, CATG, GEMOJI } from '../dkui.jsx'

export default function Storefront() {
  const toast = useToast()
  const [content, setContent] = useState(null)
  const [prods, setProds] = useState([])
  const [q, setQ] = useState('')
  const [cc, setCc] = useState(cartCount())
  const [chat, setChat] = useState(false)
  const timer = useCountdown()

  useEffect(() => {
    api.get('/api/shop/content').then(setContent).catch(() => setContent(null))
    api.get('/api/shop/products').then((d) => setProds(d.products)).catch(() => {})
    const on = () => setCc(cartCount())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])

  if (!content) return null
  const cats = [...new Set(prods.map((p) => p.category))]
  const amazing = (content.amazing || [])
    .map((a) => ({ ...prods.find((p) => p.id === a.id), pct: a.pct }))
    .filter((p) => p.id)
  const shop = (params = '') => navigate('/shop' + params)
  const search = (e) => { e.preventDefault(); shop(q ? `?q=${encodeURIComponent(q)}` : '') }
  const quickAdd = (p) => { addToCart(p.id); toast(`«${p.name}» به سبد اضافه شد`, 'ok') }

  return (
    <div className="sf-root">
      {/* ۱ — نوار کمپین بالای سایت */}
      <div className="dk-ticker">{content.ticker}</div>

      {/* ۲ — هدر سفید */}
      <header className="dk-header">
        <div className="sf-wrap dk-headin">
          <DkLogo onClick={() => navigate('/')} />
          <form className="dk-search" onSubmit={search}>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="جستجوی محصولات…" />
            <span className="mg">🔍</span>
          </form>
          <div className="dk-headacts">
            <button className="dk-bell" aria-label="اطلاع‌رسانی" onClick={() => toast('تخفیف‌های جدید را در «شگفت‌انگیز» دنبال کنید 🎉', 'ok')}>🔔</button>
            <button className="dk-loginbtn" onClick={() => shop()}><span>👤</span> ورود | ثبت‌نام</button>
            <button className="dk-cartbtn" aria-label="سبد خرید" onClick={() => navigate('/shop/cart')}>
              🛒{cc > 0 && <i className="dk-bn">{fa(cc)}</i>}
            </button>
          </div>
        </div>
        {/* ۳ — ناوبری دسته‌ها */}
        <div className="sf-wrap dk-nav">
          <button className="dk-navcat" onClick={() => shop()}>☰ دسته‌بندی کالاها</button>
          <button className="dk-navlink hot" onClick={() => document.getElementById('amazing')?.scrollIntoView({ behavior: 'smooth' })}>🔥 شگفت‌انگیزها</button>
          <button className="dk-navlink" onClick={() => shop('?sort=cheap')}>🏆 پرفروش‌ترین‌ها</button>
          {cats.slice(0, 4).map((c) => (
            <button className="dk-navlink" key={c} onClick={() => shop(`?cat=${encodeURIComponent(c)}`)}>{GEMOJI[c]} {c}</button>
          ))}
          <button className="dk-navlink" onClick={() => document.getElementById('dk-about')?.scrollIntoView({ behavior: 'smooth' })}>🌾 درباره کشتیار</button>
          <button className="dk-navlink" onClick={() => navigate('/login')}>🔐 ورود پرسنل</button>
          <button className="dk-city">📍 ارسال به: {content.contact?.address?.split('،')[0] || 'زرین‌دشت'}</button>
        </div>
      </header>

      {/* ۴ — هیرو کمپین تمام‌عرض */}
      <div className="sf-wrap">
        <section className="dk-hero">
          <div className="dk-glow" />
          <div className="dk-heroin">
            <div className="dk-herotxt">
              <h2>{content.hero?.title}</h2>
              <p>{content.hero?.sub}</p>
              <p className="dk-sub2">✦ {content.hero?.sub2}</p>
              <button className="dk-herobtn" onClick={() => shop()}>{content.hero?.cta || 'شروع خرید'} ←</button>
            </div>
            <div className="dk-heroart">
              {[['🍎', '10%', '55%'], ['🍇', '22%', '30%'], ['🧺', '45%', '60%'], ['🌸', '58%', '25%'], ['🧃', '30%', '12%'], ['🌴', '62%', '48%']].map(([em, top, right], i) => (
                <div className="dk-hcube" key={i} style={{ top, right, animationDelay: `${i * .5}s` }}>{em}</div>
              ))}
            </div>
          </div>
        </section>
      </div>

      {/* ۵ — سرویس‌های دایره‌ای */}
      <div className="sf-wrap dk-services">
        {(content.services || []).map(([em, label], i) => (
          <button className="dk-serv" key={label} onClick={() => shop()}>
            <span className="dk-servic" style={{ background: ['#ffe9e2', '#e2f3ff', '#fff6d9', '#e6f7ec', '#f1e8ff', '#e0f7f9', '#ffeef0', '#f3f0e4'][i % 8] }}>{em}</span>
            <span>{label}</span>
          </button>
        ))}
      </div>

      {/* ۶ — شگفت‌انگیز با تایمر */}
      {amazing.length > 0 && (
        <div className="sf-wrap" id="amazing">
          <section className="dk-amazing">
            <div className="dk-ampanel" onClick={() => shop()}>
              <span className="dk-ampct">٪</span>
              <span className="dk-amttl">شگفت‌انگیز</span>
              <span className="dk-amtimer">{timer}</span>
              <span className="dk-amall">مشاهده همه ‹</span>
            </div>
            <div className="dk-amscroll">
              {amazing.map((p) => (
                <div className="dk-amcard" key={p.id} onClick={() => navigate(`/shop/product/${p.id}`)}>
                  <span className="dk-badge">{fa(p.pct)}٪</span>
                  <div className="dk-amtile" style={{ background: CATG[p.category] || CATG['سایر'] }}>{p.emoji}</div>
                  <h4>{p.name}</h4>
                  <div className="dk-amprices">
                    <div className="dk-old">{toman(p.price_rial)}</div>
                    <div className="dk-new">{toman(p.final_rial)}</div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      {/* ۷ — چهار بنر کمپین */}
      <div className="sf-wrap dk-banners">
        {(content.banners || []).map((b, i) => (
          <button className="dk-banner" key={i} onClick={() => shop()}>
            <b>{b.title}</b><span>{b.sub}</span><span className="dk-bcta">{b.cta} ‹</span>
          </button>
        ))}
      </div>

      {/* ۸ — کاروسل‌های محصول به تفکیک دسته */}
      {cats.map((c) => (
        <div className="sf-wrap dk-section" key={c}>
          <div className="dk-sechead">
            <div>
              <h3>{GEMOJI[c]} {c}</h3>
              <span className="dk-sub">بر اساس موجودی امروز باغ</span>
            </div>
            <button className="dk-seeall" onClick={() => shop(`?cat=${encodeURIComponent(c)}`)}>مشاهده همه ‹</button>
          </div>
          <div className="dk-row">
            {prods.filter((p) => p.category === c).map((p) => (
              <DkCard key={p.id} p={p} onOpen={(x) => navigate(`/shop/product/${x.id}`)} onAdd={quickAdd} />
            ))}
          </div>
        </div>
      ))}

      {/* ۹ — دایره دسته‌ها */}
      <div className="sf-wrap dk-circles">
        {cats.map((c) => (
          <button className="dk-circle" key={c} onClick={() => shop(`?cat=${encodeURIComponent(c)}`)}>
            <span className="dk-circleic" style={{ background: CATG[c] || CATG['سایر'] }}>{GEMOJI[c]}</span>
            <span>{c}</span>
          </button>
        ))}
      </div>

      {/* ۱۰ — معرفی شرکت */}
      <div className="sf-wrap dk-about" id="dk-about">
        <h3 style={{ margin: '0 0 12px' }}>🌾 {content.about_title}</h3>
        <p className="dk-aboutp">{content.about_body}</p>
        <div className="dk-stats">
          {(content.stats || []).map(([v, l]) => <div className="dk-stat" key={l}><b>{v}</b><span>{l}</span></div>)}
        </div>
        <div className="dk-why">
          {[['🌱', 'برداشت روزانه از قطعه‌های خودمان', 'هیچ میوه انباری یا وارداتی نمی‌فروشیم — هر سفارش از برداشت همان روز است.'],
            ['🔍', 'رهگیری با کد بچ', 'روی هر بسته کد بچ است؛ می‌توانید ببینید از کدام قطعه و چه روزی برداشت شده.'],
            ['📦', 'بسته‌بندی بهداشتی سورت‌شده', 'درجه‌بندی ماشینی و بسته‌بندی سالم — درجه محصول روی کارت درج می‌شود.'],
            ['🚚', 'ارسال سریع و مرجوعی آسان', 'تحویل سریع شهری؛ اگر راضی نبودید، درخواست مرجوعی از حساب شما دو کلیک است.']].map(([em, t, d]) => (
            <div className="dk-whyi" key={t}><span className="dk-whyic">{em}</span><div><h4>{t}</h4><p>{d}</p></div></div>
          ))}
        </div>
      </div>

      {/* ۱۱ — فوتر */}
      <div className="sf-wrap dk-footer">
        <div className="dk-footin">
          <div>
            <h4>با کشتیارکالا</h4>
            <ul><li><a href="/shop" onClick={(e) => { e.preventDefault(); shop() }}>فروشگاه آنلاین</a></li>
              <li><a href="/shop" onClick={(e) => { e.preventDefault(); shop() }}>پیگیری سفارش</a></li>
              <li><a href="/shop" onClick={(e) => { e.preventDefault(); shop() }}>فروش در کشتیارکالا</a></li></ul>
          </div>
          <div>
            <h4>خدمات مشتریان</h4>
            <ul><li>☎️ {content.contact?.phone}</li><li>🕘 {content.contact?.hours}</li><li>📷 {content.contact?.instagram}</li></ul>
          </div>
          <div>
            <h4>با کشتیار</h4>
            <ul><li>📍 {content.contact?.address}</li>
              <li><a href="/login" onClick={(e) => { e.preventDefault(); navigate('/login') }}>ورود پرسنل بک‌آفیس</a></li>
              <li><a href="/docs" onClick={(e) => e.preventDefault()}>مستندات API</a></li></ul>
          </div>
        </div>
        <div className="dk-trust">
          <span>✅ رهگیری بچ</span><span>🚚 ارسال سریع</span><span>↩️ ۷ روز ضمانت مرجوعی</span><span>💳 پرداخت امن</span><span>🎧 پشتیبانی ۷ روز هفته</span>
        </div>
        <div className="dk-copy">استفاده از مطالب فروشگاه کشتیارکالا فقط برای مقاصد غیرتجاری و با ذکر منبع بلامانع است — © ۱۴۰۵</div>
      </div>

      {/* ۱۲ — پشتیبانی شناور */}
      <div className="dk-chat">
        {chat && (
          <div className="dk-chatpop">
            <h4>🎧 پشتیبانی کشتیارکالا</h4>
            <p>☎️ {content.contact?.phone}</p>
            <p>🕘 {content.contact?.hours}</p>
            <p>برای سفارش بدون حساب، در صفحه محصول «سفارش بدون حساب» را انتخاب کنید — کارشناس فروش تماس می‌گیرد.</p>
            <button className="dk-pghost" onClick={() => setChat(false)}>بستن</button>
          </div>
        )}
        <button className="dk-chatbtn" onClick={() => setChat(!chat)} aria-label="پشتیبانی">🎧</button>
      </div>
    </div>
  )
}
