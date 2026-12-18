/* صفحه اصلی نسخه ۴ — پیام روشن درباره نوع فروشگاه و مزیت آن، جست‌وجوی در دسترس، دسته‌های اصلی،
   محصولات منتخب، خلاصه شرایط ارسال و مرجوعی؛ بنر اصلی با دعوت به اقدام مشخص (بدون بنر چرخان) */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { useToast } from '../components/ui.jsx'
import { addToCart } from '../lib/cart4.js'
import { Header, Footer, ProductCard, Loading, Empty, event } from '../lib/ui4.jsx'
import { setSEO } from '../lib/cart4.js'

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

      {/* هیرو — پیام روشن + مزیت + دعوت به اقدام مشخص */}
      <div className="sf-wrap">
        <section className="b4-hero" aria-label="معرفی فروشگاه">
          <h1>{content.hero?.title}</h1>
          <p>{content.hero?.sub}</p>
          <p className="b4-hgold">✦ {content.hero?.sub2}</p>
          <div className="b4-cta">
            <button className="b4-btn" style={{ background: '#fff', color: '#134E4A', padding: '12px 34px', fontSize: '1rem' }}
              onClick={() => navigate('/shop')}>{content.hero?.cta} ←</button>
          </div>
          <div className="b4-heroimg">
            <img src="/img/pomegranate.jpg" alt="انار تازه برداشت باغ کشتیار" width="420" height="420" />
          </div>
        </section>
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
