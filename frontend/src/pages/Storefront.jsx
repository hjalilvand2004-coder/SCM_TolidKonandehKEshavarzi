/* ویترین عمومی — وب‌سایت مشتری‌محور مثل فروشگاه‌های دیجیتال؛ مسیر اصلی به فروشگاه، معرفی شرکت با محتوای مدیر */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { addToCart, cartCount, toman } from '../shopcart.js'

export default function Storefront() {
  const CATG = { انار: '#fde3e3', انگور: '#efe3fa', زعفران: '#fff2d9', خرما: '#f9e7d2', کشمش: '#e9e2f7', آبمیوه: '#fdeaea', خشکبار: '#f5ead9', سایر: '#eef1f4' }
  const [content, setContent] = useState(null)
  const [prods, setProds] = useState([])
  const [q, setQ] = useState('')
  const [cc, setCc] = useState(cartCount())

  useEffect(() => {
    api.get('/api/shop/content').then(setContent).catch(() => setContent(null))
    api.get('/api/shop/products').then((d) => setProds(d.products.slice(0, 8))).catch(() => {})
    const on = () => setCc(cartCount())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])

  const goShop = (params = '') => navigate('/shop' + params)
  const search = (e) => { e.preventDefault(); goShop(q ? `?q=${encodeURIComponent(q)}` : '') }
  const quickAdd = (p) => { addToCart(p.id); goShop('?add=' + p.id) }

  if (!content) return null
  const cats = [...new Set(prods.map((p) => p.category))]
  const banners = content.banners || []

  return (
    <div className="sf-root">
      <header className="sf-head">
        <div className="sf-wrap sf-headin">
          <a className="sf-logo" href="/" onClick={(e) => { e.preventDefault(); navigate('/') }}>
            <span className="sf-lg">🌾</span>
            <span><b>کشتیار۳۶۰</b><small>فروشگاه کشاورزی — مستقیم از باغ</small></span>
          </a>
          <form className="sf-search" onSubmit={search}>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="جستجوی محصول: انار، زعفران، آب‌انار…" />
            <button aria-label="جستجو">🔍</button>
          </form>
          <div className="sf-acts">
            <button className="sf-cartbtn" onClick={() => goShop()}>
              <span className="sf-ic">🛒</span><span className="sf-lbl">سبد خرید</span>
              {cc > 0 && <i className="sf-bn">{cc.toLocaleString('fa-IR')}</i>}
            </button>
            <button className="sf-shopbtn" onClick={() => goShop()}>ورود به فروشگاه ←</button>
            <a className="sf-staff" href="/login" onClick={(e) => { e.preventDefault(); navigate('/login') }}>ورود پرسنل بک‌آفیس</a>
          </div>
        </div>
      </header>

      <section className="sf-hero">
        <div className="sf-wrap sf-heroin">
          <div className="sf-herotxt">
            <span className="sf-badge">✨ {content.hero_badge}</span>
            <h1>{banners[0]?.title || 'انار و انگور تازه برداشت'}</h1>
            <p>{banners[0]?.sub || 'امروز از باغ، فردا روی میز شما'}</p>
            <div className="sf-heroc">
              <button className="sf-cta" onClick={() => goShop()}>🛒 {banners[0]?.cta || 'خرید میوه تازه'}</button>
              <button className="sf-cta ghost" onClick={() => goShop()}>مشاهده همه محصولات</button>
            </div>
            <div className="sf-trust">
              <span>✅ رهگیری بچ</span><span>🚚 ارسال سریع</span><span>🍇 برداشت روز</span><span>↩️ مرجوعی آسان</span>
            </div>
          </div>
          <div className="sf-heroart">
            {['🍎', '🍇', '🍉', '🥬', '🧺', '🍓'].map((em, i) => (
              <div className={`sf-tile t${i + 1}`} key={i}>{em}</div>
            ))}
            <div className="sf-pricetag">از <b>۸۹٬۰۰۰</b> تومان</div>
          </div>
        </div>
      </section>

      <div className="sf-wrap sf-banners">
        {banners.slice(1).map((b, i) => (
          <button className={`sf-banner b${i + 1}`} key={i} onClick={() => goShop()}>
            <span className="sf-bt">{b.title}</span>
            <span className="sf-bs">{b.sub}</span>
            <span className="sf-bc">{b.cta} ←</span>
          </button>
        ))}
      </div>

      {cats.length > 0 && (
        <div className="sf-wrap sf-cats">
          {cats.map((c) => (
            <button className="sf-cat" key={c} onClick={() => goShop(`?cat=${encodeURIComponent(c)}`)}>
              {{ انار: '🍎', انگور: '🍇', زعفران: '🌸', خرما: '🌴', کشمش: '🫐', آبمیوه: '🧃', خشکبار: '🥜', سایر: '🧺' }[c] || '🧺'} {c}
            </button>
          ))}
        </div>
      )}

      <section className="sf-wrap sf-sec">
        <div className="sf-sechead">
          <h2>🔥 پرفروش‌های این هفته</h2>
          <button className="sf-more" onClick={() => goShop()}>مشاهده همه محصولات ←</button>
        </div>
        <div className="sf-grid">
          {prods.map((p) => (
            <div className="sf-card" key={p.id}>
              <div className="sf-img" style={{ background: CATG[p.category] || CATG['سایر'] }}>
                <span className="sf-em">{p.emoji}</span>
                {p.low_stock && <span className="sf-lblw">آخرین موجودی</span>}
              </div>
              <div className="sf-cbody">
                <h3>{p.name}</h3>
                <div className="sf-cmeta"><span className="sf-grade">درجه {p.grade}</span>{p.batch_code && <code>{p.batch_code}</code>}</div>
                <div className="sf-crow">
                  <b>{toman(p.price_rial)}</b>
                  <button className="sf-add" onClick={() => quickAdd(p)} disabled={p.stock_kg <= 0}>
                    {p.stock_kg <= 0 ? 'ناموجود' : '+ سبد'}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="sf-wrap sf-about" id="about">
        <div className="sf-sechead"><h2>🌾 {content.about_title}</h2></div>
        <p className="sf-aboutp">{content.about_body}</p>
        <div className="sf-stats">
          {(content.stats || []).map(([v, l]) => (
            <div className="sf-stat" key={l}><b>{v}</b><span>{l}</span></div>
          ))}
        </div>
        <div className="sf-why">
          {[['🌱', 'برداشت روزانه از قطعه‌های خودمان', 'هیچ میوه انباری یا وارداتی نمی‌فروشیم — هر سفارش از برداشت همان روز است.'],
            ['🔍', 'رهگیری با کد بچ', 'روی هر بسته کد بچ است؛ می‌توانید ببینید از کدام قطعه و چه روزی برداشت شده.'],
            ['📦', 'بسته‌بندی بهداشتی سورت‌شده', 'درجه‌بندی ماشینی و بسته‌بندی سالم — درجه محصول روی کارت درج می‌شود.'],
            ['🚚', 'ارسال سریع و مرجوعی آسان', 'تحویل سریع شهری؛ اگر راضی نبودید، درخواست مرجوعی از حساب شما دو کلیک است.']].map(([em, t, d]) => (
            <div className="sf-whyi" key={t}><span className="sf-whyic">{em}</span><div><h4>{t}</h4><p>{d}</p></div></div>
          ))}
        </div>
      </section>

      <section className="sf-wrap">
        <div className="sf-ctaband">
          <div><h2>امروز سفارش دهید — فردا از باغ تحویل بگیرید</h2><p>خرید آنلاین با رزرو ۴۸ ساعته، یا درخواست مشاوره بدون نیاز به حساب.</p></div>
          <button className="sf-cta big" onClick={() => goShop()}>🛒 ورود به فروشگاه</button>
        </div>
      </section>

      <footer className="sf-foot" id="contact">
        <div className="sf-wrap sf-footin">
          <div>
            <h4>تماس با {content.about_title}</h4>
            <ul>
              <li>☎️ {content.contact?.phone}</li>
              <li>📍 {content.contact?.address}</li>
              <li>🕘 {content.contact?.hours}</li>
              <li>📷 {content.contact?.instagram}</li>
            </ul>
          </div>
          <div>
            <h4>خرید</h4>
            <ul>
              <li><a href="/shop" onClick={(e) => { e.preventDefault(); goShop() }}>فروشگاه آنلاین</a></li>
              <li><a href="/shop" onClick={(e) => { e.preventDefault(); goShop() }}>پیگیری سفارش</a></li>
              <li><a href="/shop" onClick={(e) => { e.preventDefault(); goShop() }}>درخواست خرید بدون حساب</a></li>
            </ul>
          </div>
          <div>
            <h4>پرسنل و بک‌آفیس</h4>
            <ul>
              <li><a href="/login" onClick={(e) => { e.preventDefault(); navigate('/login') }}>ورود پرسنل (مدیر، تولیدکننده، سرپرست، حسابدار، کارگر)</a></li>
              <li><a href="/docs" onClick={(e) => e.preventDefault()}>مستندات API برای توسعه‌دهندگان</a></li>
            </ul>
          </div>
        </div>
        <div className="sf-wrap sf-copy">© ۱۴۰۵ کشتیار۳۶۰ — فروش مستقیم و بدون واسطه از باغ تا سفره</div>
      </footer>
    </div>
  )
}
