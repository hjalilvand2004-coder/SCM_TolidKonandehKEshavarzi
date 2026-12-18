/* فهرست و صفحه محصول نسخه ۴ — فیلتر متناسب، مرتب‌سازی، فیلترهای فعال قابل حذف، تعداد نتایج،
   پیشنهاد جایگزین در بدون‌نتیجه؛ صفحه محصول: گالری، تنوع (به‌روزرسانی قیمت/موجودی/کد)،
   هزینه ارسال شفاف، شرایط مرجوعی، دکمه خرید مشخص + نوار خرید ثابت موبایل */
import { useEffect, useMemo, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { useToast } from '../components/ui.jsx'
import { addToCart, toman, fa, setSEO, setJSONLD, session } from '../lib/cart4.js'
import { Header, Footer, ProductCard, Loading, Empty, ErrorBox, SkelGrid, event } from '../lib/ui4.jsx'

const useShopPath = () => {
  const [path, setPath] = useState(window.location.pathname)
  useEffect(() => {
    const on = () => setPath(window.location.pathname)
    window.addEventListener('popstate', on)
    return () => window.removeEventListener('popstate', on)
  }, [])
  return path
}

export default function Shop() {
  const path = useShopPath()
  const m = path.match(/^\/shop\/product\/(\d+)/)
  if (m) return <ProductPage id={Number(m[1])} />
  return <Listing />
}

/* ─────────── فهرست و نتایج جستجو ─────────── */
function Listing() {
  const toast = useToast()
  const params = useMemo(() => new URLSearchParams(window.location.search), [])
  const [data, setData] = useState(null)
  const [q, setQ] = useState(params.get('q') || '')
  const [cat, setCat] = useState(params.get('cat') || '')
  const [brand, setBrand] = useState('')
  const [sort, setSort] = useState('pop')
  const [minP, setMinP] = useState(''); const [maxP, setMaxP] = useState('')
  const [inStock, setInStock] = useState(false)
  const [filtersOpen, setFiltersOpen] = useState(false)

  useEffect(() => {
    setSEO(cat || q ? 'نتایج جستجو | فروشگاه کشتیار' : 'همه محصولات | فروشگاه کشتیار',
      'فهرست محصولات باغ کشتیار با فیلتر دسته، برند و قیمت', '/shop')
  }, [cat, q])

  const load = () => {
    const sp = new URLSearchParams()
    if (q) sp.set('q', q)
    if (cat) sp.set('cat', cat)
    if (brand) sp.set('brand', brand)
    if (sort !== 'pop') sp.set('sort', sort)
    if (minP) sp.set('min_price', String(Number(minP) * 10))  // تومان → ریال
    if (maxP) sp.set('max_price', String(Number(maxP) * 10))
    if (inStock) sp.set('in_stock', 'true')
    api.get('/api/shop/products?' + sp.toString()).then(setData).catch(() => setData({ error: true }))
  }
  useEffect(load, [q, cat, brand, sort, minP, maxP, inStock])

  const quickAdd = (p, v0) => { addToCart({ ...v0, name: p.name }, 1); toast(`«${p.name}» به سبد اضافه شد`, 'ok'); event('add_to_cart', p.id) }
  const activeChips = [
    ...(q ? [{ k: 'q', label: `جستجو: ${q}`, clear: () => { setQ(''); navigate('/shop') } }] : []),
    ...(cat ? [{ k: 'cat', label: `دسته: ${cat}`, clear: () => setCat('') }] : []),
    ...(brand ? [{ k: 'brand', label: `برند: ${brand}`, clear: () => setBrand('') }] : []),
    ...(minP ? [{ k: 'min', label: `از ${fa(minP)} تومان`, clear: () => setMinP('') }] : []),
    ...(maxP ? [{ k: 'max', label: `تا ${fa(maxP)} تومان`, clear: () => setMaxP('') }] : []),
    ...(inStock ? [{ k: 'st', label: 'فقط کالای موجود', clear: () => setInStock(false) }] : []),
  ]

  return (
    <div className="sf-root">
      <Header cats={data?.categories || []} q={q} setQ={setQ} onSearch={() => { }} />
      <div className="sf-wrap">
        <nav className="b4-crumb" aria-label="مسیر">
          <button onClick={() => navigate('/')}>خانه</button> /
          <span>فروشگاه</span>
          {cat && <> / <span>{cat}</span></>}
        </nav>
        <div className="b4-listing">
          <aside className="b4-filters" aria-label="فیلترها">
            <button className="b4-btn b4-btn-quiet" style={{ width: '100%', display: 'none' }} onClick={() => setFiltersOpen(!filtersOpen)}>فیلترها</button>
            <div className="b4-fgroup">
              <span className="flabel">دسته</span>
              <button className={`b4-fcat ${!cat ? 'on' : ''}`} onClick={() => setCat('')}>همه دسته‌ها</button>
              {(data?.categories || []).map((c) => (
                <button className={`b4-fcat ${cat === c ? 'on' : ''}`} key={c} onClick={() => setCat(c)} aria-pressed={cat === c}>{c}</button>
              ))}
            </div>
            {(data?.brands || []).length > 1 && (
              <div className="b4-fgroup">
                <span className="flabel">برند</span>
                {(data.brands || []).map((b) => (
                  <button className={`b4-fcat ${brand === b ? 'on' : ''}`} key={b} onClick={() => setBrand(brand === b ? '' : b)} aria-pressed={brand === b}>{b}</button>
                ))}
              </div>
            )}
            <div className="b4-fgroup">
              <span className="flabel">محدوده قیمت (تومان)</span>
              <div style={{ display: 'flex', gap: 8 }}>
                <input className="b4-finput" type="number" inputMode="numeric" placeholder="از" value={minP} onChange={(e) => setMinP(e.target.value)} aria-label="حداقل قیمت" />
                <input className="b4-finput" type="number" inputMode="numeric" placeholder="تا" value={maxP} onChange={(e) => setMaxP(e.target.value)} aria-label="حداکثر قیمت" />
              </div>
            </div>
            <div className="b4-fgroup">
              <label style={{ display: 'flex', gap: 8, alignItems: 'center', fontSize: '.85rem', cursor: 'pointer', minHeight: 40 }}>
                <input type="checkbox" checked={inStock} onChange={(e) => setInStock(e.target.checked)} style={{ width: 18, height: 18, accentColor: '#0F766E' }} />
                فقط کالای موجود
              </label>
            </div>
          </aside>

          <div>
            <div style={{ display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
              <div className="b4-count" aria-live="polite">{data ? `${fa(data.count)} کالا پیدا شد` : 'در حال جستجو…'}</div>
              <select className="b4-fsort" style={{ maxWidth: 220 }} value={sort} onChange={(e) => setSort(e.target.value)} aria-label="مرتب‌سازی">
                <option value="pop">مرتب‌سازی: پیشنهاد فروشگاه</option>
                <option value="cheap">ارزان‌ترین</option>
                <option value="expensive">گران‌ترین</option>
                <option value="stock">بیشترین موجودی</option>
              </select>
            </div>

            {activeChips.length > 0 && (
              <div className="b4-chips" aria-label="فیلترهای فعال">
                {activeChips.map((c) => (
                  <span className="b4-chip" key={c.k}>{c.label}<button onClick={c.clear} aria-label={`حذف فیلتر ${c.label}`}>✕</button></span>
                ))}
              </div>
            )}

            {!data ? <SkelGrid /> : data.error ? (
              <ErrorBox message="خطا در دریافت فهرست کالاها — اتصال اینترنت را بررسی و دوباره تلاش کنید." />
            ) : data.count === 0 ? (
              <div className="b4-panel">
                <Empty em="🔍" title="کالایی با این فیلترها پیدا نشد"
                  sub="می‌توانید فیلترها را حذف کنید یا از محصولات موجود ما ایده بگیرید."
                  ctaLabel="حذف همه فیلترها" onCta={() => { setQ(''); setCat(''); setBrand(''); setMinP(''); setMaxP(''); setInStock(false); navigate('/shop') }} />
                <div className="b4-suggest">
                  <h3 style={{ fontSize: '1rem' }}>پیشنهاد ما</h3>
                  <div className="b4-grid">
                    {(data.products || []).slice(0, 4).map((p) => (
                      <ProductCard key={p.id} p={p} onOpen={(x) => navigate(`/shop/product/${x.id}`)} />
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="b4-grid">
                {data.products.map((p) => (
                  <ProductCard key={p.id} p={p} onOpen={(x) => { event('view_product', x.id); navigate(`/shop/product/${x.id}`) }} onQuickAdd={quickAdd} />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
      <Footer content={data} />
    </div>
  )
}

/* ─────────── صفحه محصول ─────────── */
function ProductPage({ id }) {
  const toast = useToast()
  const [p, setP] = useState(null)
  const [err, setErr] = useState('')
  const [img, setImg] = useState(0)
  const [vid, setVid] = useState(null)
  const [qty, setQty] = useState(1)
  const [tab, setTab] = useState('مشخصات')

  useEffect(() => {
    api.get(`/api/shop/products/${id}`)
      .then((d) => {
        setP(d)
        const first = d.variants.find((v) => v.in_stock) || d.variants[0]
        setVid(first?.id ?? null)
        setSEO(`${d.name} | فروشگاه کشتیار`, `خرید ${d.name} از برند ${d.brand} — قیمت، تنوع بسته‌بندی، موجودی و شرایط ارسال و مرجوعی.`)
        setJSONLD({
          "@context": "https://schema.org", "@type": "Product",
          name: d.name, brand: { "@type": "Brand", name: d.brand },
          sku: first?.sku, image: d.images.map((i) => location.origin + i.url),
          description: `درجه ${d.grade} — کد بچ ${d.batch_code || '—'}`,
          offers: d.variants.filter((v) => v.in_stock).map((v) => ({
            "@type": "Offer", sku: v.sku, price: Math.round(v.price_rial / 10), priceCurrency: "IRT",
            availability: v.in_stock ? "https://schema.org/InStock" : "https://schema.org/OutOfStock",
          })),
          breadcrumb: { "@type": "BreadcrumbList", itemListElement: [
            { "@type": "ListItem", position: 1, name: "خانه", item: location.origin + '/' },
            { "@type": "ListItem", position: 2, name: d.category, item: location.origin + '/shop' },
            { "@type": "ListItem", position: 3, name: d.name }] },
        })
      })
      .catch((e) => setErr(e.message || 'این کالا یافت نشد'))
  }, [id])

  if (err) return (
    <div className="sf-root"><Header simple />
      <div className="sf-wrap"><div className="b4-state" style={{ paddingTop: 60 }}>
        <span className="em">🔍</span><h3>کالا پیدا نشد</h3><p>ممکن است این کالا حذف یا غیرفعال شده باشد.</p>
        <button className="b4-btn b4-btn-primary" onClick={() => navigate('/shop')}>بازگشت به فروشگاه</button>
      </div></div>
    </div>
  )
  if (!p) return <div className="sf-root"><Header simple /><div className="sf-wrap"><Loading /></div></div>

  const vs = p.variants.filter((v) => v.active)
  const cur = vs.find((v) => v.id === vid) || vs[0]
  const inStock = cur?.in_stock
  const disc = cur && cur.compare_at_rial > cur.price_rial
  const gallery = (p.images || []).length ? p.images : [{ url: '/img/pomegranate-box.jpg', alt: p.name }]
  const add = () => {
    addToCart({ id: cur.id, price_rial: cur.price_rial, name: p.name, label: cur.label }, qty)
    toast(`${fa(qty)} × «${p.name} — ${cur.label}» به سبد اضافه شد`, 'ok')
    event('add_to_cart', p.id)
  }

  return (
    <div className="sf-root">
      <Header cats={[p.category]} />
      <div className="sf-wrap">
        <nav className="b4-crumb" aria-label="مسیر">
          <button onClick={() => navigate('/')}>خانه</button> /
          <button onClick={() => navigate('/shop')}>فروشگاه</button> /
          <button onClick={() => navigate(`/shop?cat=${encodeURIComponent(p.category)}`)}>{p.category}</button> /
          <span>{p.name}</span>
        </nav>
        <div className="b4-product">
          {/* گالری — نسبت ثابت ۱:۱ */}
          <div className="b4-gallery">
            <div className="b4-gmain">
              <img src={gallery[img]?.url} alt={gallery[img]?.alt || p.name} width="800" height="800" />
            </div>
            <div className="b4-gthumbs">
              {gallery.map((g, i) => (
                <button className={`b4-gthumb ${img === i ? 'on' : ''}`} key={i} onClick={() => setImg(i)} aria-label={`تصویر ${i + 1}`}>
                  <img src={g.url} alt={g.alt || p.name} width="128" height="128" loading="lazy" />
                </button>
              ))}
            </div>
          </div>

          {/* اطلاعات خرید */}
          <div className="b4-pinfo">
            <span className="brand">{p.brand}</span>
            <h1>{p.name}</h1>
            <div className="b4-pmeta">
              <span className="m">⭐ درجه {p.grade}</span>
              {p.batch_code && <span className="m">کد بچ: <bdi dir="ltr">{p.batch_code}</bdi></span>}
              {p.harvest_date && <span className="m">برداشت: {p.harvest_date}</span>}
              <span className="m">{inStock ? `موجودی: ${fa(cur.stock_kg)} عدد` : 'ناموجود'}</span>
            </div>
            {disc && <div style={{ margin: '8px 0' }}><span className="b4-badge disc">{fa(Math.round((1 - cur.price_rial / cur.compare_at_rial) * 100))}٪ تخفیف</span></div>}
            <div className="b4-buyprice">
              <span className={`new ${disc ? 'disc' : ''}`}>{toman(cur?.price_rial)}</span>
              {disc && <span className="b4-price-old" style={{ fontSize: '.95rem' }}>{toman(cur.compare_at_rial)}</span>}
            </div>

            {/* تنوع — با تغییر گزینه، قیمت/موجودی/کد به‌روز می‌شود؛ گزینه ناموجود قابل انتخاب برای خرید نیست */}
            {vs.length > 1 && (
              <div className="b4-variants">
                <span className="vlabel" id="v-label">انتخاب بسته‌بندی</span>
                <div className="b4-vopts" role="radiogroup" aria-labelledby="v-label">
                  {vs.map((v) => (
                    <button key={v.id} role="radio" aria-checked={vid === v.id} className={`b4-vopt ${vid === v.id ? 'on' : ''}`}
                      disabled={!v.in_stock} onClick={() => { setVid(v.id); setQty(1) }}
                      title={v.in_stock ? '' : 'این گزینه ناموجود است'}>
                      {v.label}
                      <small>{v.in_stock ? toman(v.price_rial) : 'ناموجود'}</small>
                    </button>
                  ))}
                </div>
              </div>
            )}
            {cur && <div className="b4-sku">کد کالا: {cur.sku}</div>}

            {/* هزینه ارسال — پیام صریح پیش از پرداخت */}
            <div className="b4-shipnote">
              <span aria-hidden="true">🚚</span>
              <span>هزینه ارسال پس از انتخاب شهر و روش ارسال در مرحله «تکمیل خرید» و پیش از پرداخت محاسبه و اعلام می‌شود. سفارش بالای ۵۰۰ هزار تومان: ارسال رایگان.</span>
            </div>
            <div className="b4-retnote"><span aria-hidden="true">↩️</span> ۷ روز ضمانت مرجوعی در صورت مغایرت کیفیت — بازپرداخت پس از تأیید</div>

            <div className="b4-tabs">
              {['مشخصات', 'معرفی'].map((t) => (
                <button key={t} className={`b4-tab ${tab === t ? 'on' : ''}`} onClick={() => setTab(t)} aria-selected={tab === t}>{t}</button>
              ))}
            </div>
            {tab === 'مشخصات' ? (
              <table className="b4-specs"><tbody>
                <tr><td>دسته</td><td>{p.category}</td></tr>
                <tr><td>برند</td><td>{p.brand}</td></tr>
                <tr><td>درجه کیفیت</td><td>{p.grade}</td></tr>
                <tr><td>کد بچ (قابل رهگیری)</td><td><bdi dir="ltr">{p.batch_code || '—'}</bdi></td></tr>
                <tr><td>زمان برداشت</td><td>{p.harvest_date || '—'}</td></tr>
                <tr><td>کد کالا</td><td><bdi dir="ltr">{cur?.sku}</bdi></td></tr>
              </tbody></table>
            ) : (
              <p className="b4-desc">
                این کالا مستقیماً از برداشت روز قطعه‌های باغ کشتیار عرضه می‌شود: پس از برداشت، محصول در بسته‌بندی بهداشتی
                درجه‌بندی و سورت می‌شود، بچ‌دار می‌گردد و با کد بچ قابل رهگیری است. موجودی نمایش‌داده‌شده همان موجودی
                آزاد انبار سامانه است و پس از ثبت سفارش برای شما قطعی می‌شود. اگر کیفیت دریافتی مطابق انتظار نبود، تا
                ۷ روز پس از تحویل می‌توانید از صفحه «پیگیری سفارش» درخواست مرجوعی ثبت کنید؛ پس از تأیید کیفیت وجه
                بازپرداخت می‌شود.
              </p>
            )}
          </div>

          {/* جعبه خرید — دسکتاپ کنار، موبایل ثابت پایین */}
          <div className="b4-buybox b4-buybox-sticky" aria-label="خرید">
            <div className="b4-sumrow" style={{ padding: 0 }}>
              <span>قیمت نهایی</span>
              <span className="b4-buyprice" style={{ margin: 0 }}>
                <span className={`new ${disc ? 'disc' : ''}`} style={{ fontSize: '1.25rem' }}>{inStock ? toman(cur.price_rial * qty) : '—'}</span>
              </span>
            </div>
            {inStock && (
              <div style={{ display: 'flex', gap: 12, alignItems: 'center', margin: '12px 0' }}>
                <div className="b4-qty" aria-label="تعداد">
                  <button onClick={() => setQty(Math.max(1, qty - 1))} aria-label="کاهش تعداد">−</button>
                  <b aria-live="polite">{fa(qty)}</b>
                  <button onClick={() => setQty(Math.min(cur.stock_kg, qty + 1))} aria-label="افزایش تعداد">+</button>
                </div>
                <span style={{ fontSize: '.78rem', color: 'var(--b-ink2)' }}>حداکثر {fa(cur.stock_kg)} عدد</span>
              </div>
            )}
            <button className="b4-btn b4-btn-primary" style={{ width: '100%', marginTop: 8 }} disabled={!inStock} onClick={add}>
              {inStock ? `افزودن به سبد — ${toman(cur.price_rial * qty)}` : 'ناموجود'}
            </button>
            {!inStock && <p style={{ fontSize: '.78rem', color: 'var(--b-ink2)', textAlign: 'center', margin: '8px 0 0' }}>این گزینه فعلاً موجود نیست — بسته‌بندی دیگر را انتخاب کنید</p>}
          </div>
        </div>
      </div>
      <Footer content={{ contact: { phone: '۰۲۱-۹۱۰۰۰۰۰۰', hours: 'شنبه تا پنجشنبه ۸ تا ۱۸', address: 'خراسان، زرین‌دشت' } }} />
    </div>
  )
}
