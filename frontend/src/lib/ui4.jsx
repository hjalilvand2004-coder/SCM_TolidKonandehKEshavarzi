/* اجزای مشترک نسخه ۴ — سربرگ با جستجوی در دسترس، فوتر کامل با صفحات اعتماد، کارت محصول، حالت‌های خالی/بارگذاری/خطا */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import ChatWidget from '../components/ChatWidget.jsx'
import AppDownloadModal from '../components/AppDownloadModal.jsx'
import { addToCart, cartCount, toman, fa, session } from './cart4.js'

export function event(name, productId) {
  api.post('/api/shop/events', { event: name, product_id: productId || null, session: session() }).catch(() => {})
}

/* کارت محصول — عکس ۱:۱ با ابعاد مشخص، نام، قیمت، وضعیت؛ بدون برچسب تبلیغاتی اضافه */
export function ProductCard({ p, onOpen, onQuickAdd }) {
  const inStock = p.stock_kg > 0
  const v0 = (p.variants || []).find((v) => v.in_stock) || (p.variants || [])[0]
  const disc = v0 && v0.compare_at_rial > v0.price_rial
  return (
    <div className="b4-card" onClick={() => onOpen(p)} role="link" tabIndex={0} aria-label={p.name}
      onKeyDown={(e) => { if (e.key === 'Enter') onOpen(p) }}>
      <div className="b4-cardimg">
        <img src={(p.images && p.images[0]?.url) || '/img/pomegranate-box.jpg'} alt={(p.images && p.images[0]?.alt) || p.name} width="400" height="400" loading="lazy" />
      </div>
      <div className="b4-cardbody">
        <span className="b4-cardbrand">{p.brand}</span>
        <h3 className="b4-cardname">{p.name}</h3>
        {inStock
          ? <span className="b4-badge ok">✓ موجود</span>
          : <span className="b4-badge off">✖ ناموجود</span>}
        {v0 && (
          <div className="b4-pricebox">
            {disc && <div className="b4-price-old">{toman(v0.compare_at_rial)}</div>}
            <div className={`b4-price-new ${disc ? 'disc' : ''}`}>{toman(v0.price_rial)}</div>
            <div className="b4-price-unit">شروع قیمت از</div>
          </div>
        )}
        {inStock && onQuickAdd && (
          <button className="b4-btn b4-btn-ghost" style={{ minHeight: 38, fontSize: '.8rem' }}
            onClick={(e) => { e.stopPropagation(); onQuickAdd(p, v0) }} aria-label={`افزودن سریع ${p.name} به سبد`}>افزودن سریع +</button>
        )}
      </div>
    </div>
  )
}

/* سربرگ ساده — لوگو، جستجو، دسته‌ها، سبد؛ در تسویه بدون تبلیغات */
export function Header({ cats = [], q = '', setQ, onSearch, simple = false }) {
  const [cc, setCc] = useState(cartCount())
  useEffect(() => {
    const on = () => setCc(cartCount())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])
  return (
    <>
      <ChatWidget />
      <AppDownloadModal />
      <header className="b4-head">
      <div className="sf-wrap">
        <div className="b4-headin">
          <button className="b4-logo" onClick={() => navigate('/')} aria-label="کشتیار — صفحه اصلی">
            <span className="b4-logomark" aria-hidden="true">ک</span>
            <span className="b4-logotx"><b>کشتیار</b><span>فروشگاه باغ کشت و صنعت</span></span>
          </button>
          <form className="b4-search" onSubmit={(e) => { e.preventDefault(); onSearch?.() }} role="search">
            <div className="b4-searchbox">
              <span aria-hidden="true">🔍</span>
              <input value={q} onChange={(e) => setQ?.(e.target.value)} placeholder="جستجوی محصول، برند یا کد کالا…" aria-label="جستجوی محصولات" />
              <button type="submit">جستجو</button>
            </div>
          </form>
          <div className="b4-headacts">
            <button className="b4-ibtn app" onClick={() => window.dispatchEvent(new Event('open-app-download'))} aria-label="دانلود اپلیکیشن اندروید">
              📱<span className="v-hide">اپلیکیشن</span>
            </button>
            <button className="b4-ibtn staff" onClick={() => navigate('/login')} aria-label="ورود کارکنان">🛡️<span className="v-hide">ورود کارکنان</span></button>
            <button className="b4-ibtn" onClick={() => navigate('/track')} aria-label="پیگیری سفارش">📦<span className="v-hide">پیگیری</span></button>
            <button className="b4-ibtn" onClick={() => navigate('/account')} aria-label="حساب کاربری">👤<span className="v-hide">حساب</span></button>
            <button className="b4-ibtn" onClick={() => navigate('/cart')} aria-label={`سبد خرید، ${fa(cc)} کالا`}>
              🛒<span className="v-hide">سبد</span>{cc > 0 && <span className="bn" aria-hidden="true">{fa(cc)}</span>}
            </button>
          </div>
        </div>
        {!simple && (
          <nav className="b4-nav" aria-label="دسته‌های اصلی">
            <button className="b4-navlink" onClick={() => navigate('/shop')}>همه محصولات</button>
            {cats.slice(0, 6).map((c) => (
              <button className="b4-navlink" key={c} onClick={() => navigate(`/shop?cat=${encodeURIComponent(c)}`)}>{c}</button>
            ))}
            <button className="b4-navlink" onClick={() => navigate('/pages/faq')}>سوالات متداول</button>
            <button className="b4-navlink" onClick={() => navigate('/pages/contact')}>تماس با ما</button>
          </nav>
        )}
      </div>
    </header>
    </>
  )
}

/* فوتر کامل — صفحات اعتماد، تماس، شرایط ارسال و مرجوعی در دسترس + نمایش نسخه سامانه */
export function Footer({ content }) {
  const c = content || {}
  const [ver, setVer] = useState('')
  useEffect(() => {
    api.get('/api/health').then((d) => setVer(String(d.version || '').replace(/\./g, '٫'))).catch(() => {})
  }, [])
  const page = (slug, label) => (
    <li><a href={`/pages/${slug}`} onClick={(e) => { e.preventDefault(); navigate(`/pages/${slug}`) }}>{label}</a></li>
  )
  return (
    <footer className="b4-footer">
      <div className="sf-wrap">
        <div className="b4-footgrid">
          <div>
            <h3>خرید</h3>
            <ul>
              <li><a href="/shop" onClick={(e) => { e.preventDefault(); navigate('/shop') }}>همه محصولات</a></li>
              <li><a href="/cart" onClick={(e) => { e.preventDefault(); navigate('/cart') }}>سبد خرید</a></li>
              <li><a href="/track" onClick={(e) => { e.preventDefault(); navigate('/track') }}>پیگیری سفارش</a></li>
              <li><a href="/account" onClick={(e) => { e.preventDefault(); navigate('/account') }}>حساب کاربری</a></li>
            </ul>
          </div>
          <div>
            <h3>خدمات مشتریان</h3>
            <ul>
              {page('faq', 'سوالات متداول')}
              {page('shipping', 'شرایط ارسال')}
              {page('terms', 'شرایط خرید و مرجوعی')}
              {page('privacy', 'حریم خصوصی')}
              {page('contact', 'تماس با ما')}
            </ul>
          </div>
          <div>
            <h3>درباره کشتیار</h3>
            <ul>
              {page('about', 'معرفی مجموعه')}
              <li>📞 {c.contact?.phone}</li>
              <li>🕘 {c.contact?.hours}</li>
              <li>📍 {c.contact?.address}</li>
            </ul>
          </div>
          <div>
            <h3>تضمین خرید</h3>
            <ul>
              <li>↩️ ۷ روز ضمانت مرجوعی</li>
              <li>🚚 ارسال رایگان بالای ۵۰۰ هزار تومان</li>
              <li>🔍 رهگیری کد بچ هر بسته</li>
              <li>💳 پرداخت امن — بدون ذخیره اطلاعات کارت</li>
            </ul>
          </div>
        </div>
        <div className="b4-copy">
          فروشگاه کشتیار — مجموعه کشت و صنعت کشتیار © ۱۴۰۵ | تمام قیمت‌ها به تومان
          {ver && <span className="b4-ver" title="نسخه در حال اجرای سامانه">نسخه {ver}</span>}
        </div>
      </div>
    </footer>
  )
}

/* حالت‌های طراحی‌شده جدا: بارگذاری، خالی، خطا */
export const Loading = ({ label = 'در حال بارگذاری…' }) => <div className="b4-loading" role="status" aria-live="polite"><div className="spin" /><p style={{ color: 'var(--b-ink2)', fontSize: '.85rem' }}>{label}</p></div>

export function Empty({ em = '🧺', title, sub, ctaLabel, onCta, suggest }) {
  return (
    <div>
      <div className="b4-state">
        <span className="em" aria-hidden="true">{em}</span>
        <h3>{title}</h3>
        {sub && <p>{sub}</p>}
        {ctaLabel && <button className="b4-btn b4-btn-primary" onClick={onCta}>{ctaLabel}</button>}
      </div>
      {suggest}
    </div>
  )
}

export function ErrorBox({ message }) {
  return <div className="b4-errbox" role="alert"><span aria-hidden="true">⚠️</span><div>{message}</div></div>
}

export function SkelGrid() {
  return <div className="b4-grid">{[0, 1, 2, 3, 4, 5, 6, 7].map((i) => <div key={i} className="b4-skel" style={{ height: 280 }} />)}</div>
}
