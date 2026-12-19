/* صفحه اصلی نسخه ۴ — بنر اصلی چرخان (اسلایدر کشویی با تعویض خودکار هر ۴ ثانیه)، بخش‌های وسط‌چین،
   محصولات منتخب و خلاصه خدمات؛ پیام روشن درباره نوع فروشگاه و دعوت به اقدام مشخص */
import { useEffect, useRef, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { useToast } from '../components/ui.jsx'
import { addToCart } from '../lib/cart4.js'
import { Header, Footer, ProductCard, Loading, Empty, event } from '../lib/ui4.jsx'
import { setSEO } from '../lib/cart4.js'

/* اسلایدهای بنر اصلی — اسلاید نخست از محتوای مدیریت (hero) می‌آید */
const heroSlides = (hero) => [
  {
    title: hero?.title || 'میوه و زعفران، مستقیم از باغ کشتیار',
    sub: hero?.sub || 'برداشت روز از قطعه‌های خودمان؛ هر بسته کد بچ دارد و تا لحظه تحویل قابل رهگیری است.',
    sub2: hero?.sub2 || 'ارسال رایگان برای سفارش بالای ۵۰۰ هزار تومان',
    cta: hero?.cta || 'مشاهده محصولات',
    img: '/img/pomegranate.jpg', alt: 'انار تازه برداشت باغ کشتیار',
  },
  {
    title: 'انار درجه یک، برداشت روزانه از قطعه‌های خودمان',
    sub: 'هر صبح از باغ به بسته‌بندی بهداشتی؛ درجه‌بندی، وزن دقیق و ضمانت ۷ روزه مرجوعی.',
    sub2: '✦ بچ‌دار و رهگیری‌شده با کد روی هر بسته',
    cta: 'مشاهده محصولات',
    img: '/img/pomegranate-box.jpg', alt: 'جعبه انار درجه یک کشتیار',
  },
  {
    title: 'زعفران سرخ، دسته اول با شیشه و جعبه هدیه',
    sub: 'زعفران شاخه‌های درجه یک با رهگیری کد بچ؛ ارسال سراسری با بسته‌بندی بهداشتی.',
    sub2: '✦ مناسب مصرف روزانه و هدیه سازمانی',
    cta: 'مشاهده محصولات',
    img: '/img/saffron-gift.jpg', alt: 'زعفران و جعبه هدیه کشتیار',
  },
  {
    title: 'انگور عسکری و کشمش، طعم واقعی باغ',
    sub: 'انگور تازه خوشه‌ای و کشمش مرغوب از همین قطعه‌ها؛ بسته‌بندی بهداشتی و وزن دقیق.',
    sub2: '✦ برداشت فصل، مستقیم از باغ به سفره شما',
    cta: 'مشاهده محصولات',
    img: '/img/grape.jpg', alt: 'انگور عسکری تازه کشتیار',
  },
]

/* اسلایدر بنر اصلی — تعویض خودکار هر ۴ ثانیه با حرکت کشویی؛ توقف با هاور، سوایپ لمسی، نقطه و فلش */
function HeroSlider({ hero }) {
  const slides = heroSlides(hero)
  const n = slides.length
  const [idx, setIdx] = useState(0)
  const [paused, setPaused] = useState(false)
  const touchX = useRef(null)
  useEffect(() => {
    if (paused) return
    const t = setInterval(() => setIdx((i) => (i + 1) % n), 4000)
    return () => clearInterval(t)
  }, [paused, n])
  const go = (i) => setIdx(((i % n) + n) % n)
  const onTouchStart = (e) => { touchX.current = e.touches[0].clientX }
  const onTouchEnd = (e) => {
    if (touchX.current == null) return
    const dx = e.changedTouches[0].clientX - touchX.current
    if (Math.abs(dx) > 40) go(idx + (dx < 0 ? 1 : -1))
    touchX.current = null
  }
  return (
    <div className="b4-slider" role="region" aria-roledescription="اسلایدر" aria-label="معرفی محصولات کشتیار"
      onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}
      onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}>
      <div className="b4-slidetrack" style={{ transform: `translateX(${idx * 100}%)` }}>
        {slides.map((s, i) => (
          <div className="b4-slide" key={i} aria-hidden={i !== idx}>
            <section className="b4-hero" aria-label={s.title}>
              <h1>{s.title}</h1>
              <p>{s.sub}</p>
              <p className="b4-hgold">✦ {s.sub2.replace(/^✦\s*/, '')}</p>
              <div className="b4-cta">
                <button className="b4-btn" style={{ background: '#fff', color: '#134E4A', padding: '12px 34px', fontSize: '1rem' }}
                  onClick={() => navigate('/shop')}>{s.cta} ←</button>
              </div>
              <div className="b4-heroimg">
                <img src={s.img} alt={s.alt} width="420" height="420" loading={i === 0 ? 'eager' : 'lazy'} />
              </div>
            </section>
          </div>
        ))}
      </div>
      <button className="b4-sarr prev" onClick={() => go(idx - 1)} aria-label="اسلاید قبلی">→</button>
      <button className="b4-sarr next" onClick={() => go(idx + 1)} aria-label="اسلاید بعدی">←</button>
      <div className="b4-sdots">
        {slides.map((_, i) => (
          <button key={i} className={i === idx ? 'b4-sdot on' : 'b4-sdot'} onClick={() => go(i)}
            aria-label={`اسلاید ${(i + 1).toLocaleString('fa-IR')}`} aria-current={i === idx} />
        ))}
      </div>
    </div>
  )
}

export default function Storefront() {
  const toast = useToast()
  const [content, setContent] = useState(null)
  const [prods, setProds] = useState([])
  const [q, setQ] = useState('')
  const [err, setErr] = useState('')

  useEffect(() => {
    setSEO('فروشگاه کشتیار | میوه و زعفران مستقیم از باغ — با کد بچ و رهگیری',
      'خرید آنلاین میوه تازه برداشت، زعفران و آب‌انار طبیعی از مجموعه کشت و صنعت کشتیار؛ ارسال سراسری، ۷ روز ضمانت مرجوعی، پرداخت امن.')
    api.get('/api/shop/content').then(setContent).catch(() => setErr('اتصال به سرور برقرار نشد — صفحه را دوباره بارگذاری کنید'))
    api.get('/api/shop/products').then((d) => setProds(d.products)).catch(() => {})
  }, [])

  if (err) return <div className="sf-root"><div className="sf-wrap"><div className="b4-state" style={{ paddingTop: 120 }}><span className="em">⚠️</span><h3>خطا در بارگذاری</h3><p>{err}</p></div></div></div>
  if (!content) return <div className="sf-root"><Loading /></div>

  const quickAdd = (p, v0) => {
    addToCart({ ...v0, name: p.name }, 1)
    toast(`«${p.name}» به سبد اضافه شد`, 'ok')
    event('add_to_cart', p.id)
  }
  const search = () => navigate(q.trim() ? `/shop?q=${encodeURIComponent(q.trim())}` : '/shop')

  return (
    <div className="sf-root">
      <Header cats={content.categories || []} q={q} setQ={setQ} onSearch={search} />

      {/* بنر اصلی چرخان — اسلایدر کشویی با تعویض خودکار هر ۴ ثانیه */}
      <div className="sf-wrap">
        <section className="b4-apptop" aria-label="دانلود اپلیکیشن اندروید">
          <span className="ic" aria-hidden="true">📱</span>
          <div className="tx">
            <b>اپلیکیشن نیتیو کشتیار۳۶۰ برای اندروید</b>
            <span>بنر چرخان، فروشگاه و سبد، پیگیری سفارش — نسخه ۱٫۰٫۰</span>
          </div>
          <button className="dl" onClick={() => window.dispatchEvent(new Event('open-app-download'))}>دانلود اپلیکیشن</button>
        </section>
        <HeroSlider hero={content.hero} />
      </div>

      {/* دسته‌های اصلی */}
      <div className="sf-wrap b4-sec">
        <div className="b4-sechead">
          <h2>دسته‌های فروشگاه</h2>
          <span className="sub">{content.count_products} کالا از برداشت خود باغ</span>
        </div>
        <div className="b4-cats">
          {(content.categories || []).map((c) => (
            <button className="b4-cat" key={c} onClick={() => navigate(`/shop?cat=${encodeURIComponent(c)}`)}>
              <span aria-hidden="true">🧺</span> {c}
            </button>
          ))}
        </div>
      </div>

      {/* محصولات منتخب */}
      <div className="sf-wrap b4-sec">
        <div className="b4-sechead">
          <h2>محصولات منتخب</h2>
          <button className="b4-seeall" onClick={() => navigate('/shop')}>مشاهده همه ←</button>
        </div>
        {prods.length === 0 ? <Loading /> : (
          <div className="b4-grid">
            {(content.featured || prods.slice(0, 4)).map((p) => (
              <ProductCard key={p.id} p={p} onOpen={(x) => { event('view_product', x.id); navigate(`/shop/product/${x.id}`) }} onQuickAdd={quickAdd} />
            ))}
          </div>
        )}
      </div>

      {/* خلاصه خدمات، ارسال و مرجوعی */}
      <div className="sf-wrap b4-sec">
        <div className="b4-sechead"><h2>خرید مطمئن</h2></div>
        <div className="b4-services">
          {(content.services || []).map(([em, label]) => (
            <div className="b4-serv" key={label}><span className="ic" aria-hidden="true">{em}</span>{label}</div>
          ))}
        </div>
      </div>

      {/* معرفی مجموعه */}
      <div className="sf-wrap b4-sec">
        <div className="b4-about">
          <h2 style={{ margin: '0 0 12px' }}>🌾 {content.about_title}</h2>
          <p>{content.about_body}</p>
          <div className="b4-stats">
            {(content.stats || []).map(([v, l]) => <div className="b4-stat" key={l}><b>{v}</b><span>{l}</span></div>)}
          </div>
        </div>
      </div>

      <Footer content={content} />
    </div>
  )
}
