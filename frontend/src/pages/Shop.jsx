/* فروشگاه دیجی‌کالایی — سه صفحه: فهرست /shop، محصول /shop/product/:id، سبد /shop/cart
   سبد مشترک در localStorage؛ تسویه با ورود خریدار درجا؛ سفارش بدون حساب با درخواست INQ */
import { useEffect, useMemo, useState } from 'react'
import { navigate } from '../router.js'
import { api, setToken, getToken } from '../api.js'
import { useToast } from '../components/ui.jsx'
import { addToCart, getCart, setQty as setCartQty, clearCart, cartCount, toman } from '../shopcart.js'
import { DkCard, DkLogo, fa, CATG, GEMOJI } from '../dkui.jsx'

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
  if (path === '/shop/cart') return <CartPage />
  return <Listing />
}

/* ───── چارچوب مشترک: تیکر + هدر ───── */
function Frame({ children, q, setQ, cc }) {
  return (
    <div className="sf-root">
      <div className="dk-ticker">🍓 ویژه برداشت پاییز: ارسال رایگان برای سفارش‌های بالای ۵۰۰ هزار تومان — مستقیم از باغ تا سفره</div>
      <header className="dk-header">
        <div className="sf-wrap dk-headin">
          <DkLogo onClick={() => navigate('/')} />
          <form className="dk-search" onSubmit={(e) => e.preventDefault()}>
            <input value={q} onChange={(e) => setQ?.(e.target.value)} placeholder="جستجوی محصولات…" />
            <span className="mg">🔍</span>
          </form>
          <div className="dk-headacts">
            <button className="dk-loginbtn" onClick={() => navigate('/shop')}><span>👤</span> فروشگاه</button>
            <button className="dk-cartbtn" aria-label="سبد خرید" onClick={() => navigate('/shop/cart')}>
              🛒{cc > 0 && <i className="dk-bn">{fa(cc)}</i>}
            </button>
          </div>
        </div>
      </header>
      <div className="sf-wrap">{children}</div>
    </div>
  )
}

/* ───── فهرست محصولات ───── */
function Listing() {
  const toast = useToast()
  const [prods, setProds] = useState([])
  const [cats, setCats] = useState([])
  const [q, setQ] = useState(new URLSearchParams(window.location.search).get('q') || '')
  const [cat, setCat] = useState(new URLSearchParams(window.location.search).get('cat') || '')
  const [sort, setSort] = useState(new URLSearchParams(window.location.search).get('sort') || 'pop')
  const [cc, setCc] = useState(cartCount())

  useEffect(() => {
    api.get('/api/shop/products').then((d) => { setProds(d.products); setCats(d.categories) }).catch(() => {})
    const on = () => setCc(cartCount())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])

  const shown = useMemo(() => {
    let list = prods.filter((p) => (!cat || p.category === cat) && (!q || p.name.includes(q)))
    if (sort === 'cheap') list = [...list].sort((a, b) => (a.final_rial || a.price_rial) - (b.final_rial || b.price_rial))
    if (sort === 'expensive') list = [...list].sort((a, b) => (b.final_rial || b.price_rial) - (a.final_rial || a.price_rial))
    if (sort === 'disc') list = [...list].sort((a, b) => b.discount_pct - a.discount_pct)
    return list
  }, [prods, cat, q, sort])

  const quickAdd = (p) => { addToCart(p.id); toast(`«${p.name}» به سبد اضافه شد`, 'ok') }

  return (
    <Frame q={q} setQ={setQ} cc={cc}>
      <div className="dk-crumb">
        <button onClick={() => navigate('/')}>کشتیارکالا</button> /
        <button onClick={() => navigate('/shop')}>فروشگاه</button>
        {cat && <> / <button onClick={() => setCat('')}>{cat}</button></>}
        {q && <> / <span>جستجوی «{q}»</span></>}
      </div>
      <div className="dk-listing">
        <aside className="dk-filters">
          <h4>دسته‌بندی</h4>
          <button className={`dk-fcat ${!cat ? 'on' : ''}`} onClick={() => setCat('')}>🧺 همه محصولات</button>
          {cats.map((c) => (
            <button className={`dk-fcat ${cat === c ? 'on' : ''}`} key={c} onClick={() => setCat(c)}>{GEMOJI[c]} {c}</button>
          ))}
          <select className="dk-fsort" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="pop">پرفروش‌ترین</option>
            <option value="cheap">ارزان‌ترین</option>
            <option value="expensive">گران‌ترین</option>
            <option value="disc">بیشترین تخفیف</option>
          </select>
        </aside>
        <div>
          <div className="dk-count">{fa(shown.length)} کالا</div>
          <div className="dk-grid2">
            {shown.map((p) => (
              <DkCard key={p.id} p={p} onOpen={(x) => navigate(`/shop/product/${x.id}`)} onAdd={quickAdd} />
            ))}
            {!shown.length && <div className="dk-empty" style={{ gridColumn: '1/-1' }}><span className="em">🔍</span><p>کالایی با این فیلترها پیدا نشد</p></div>}
          </div>
        </div>
      </div>
    </Frame>
  )
}

/* ───── صفحه محصول (گالری + جعبه خرید + ویژگی‌ها + تب‌ها) ───── */
function ProductPage({ id }) {
  const toast = useToast()
  const [p, setP] = useState(null)
  const [tab, setTab] = useState('معرفی')
  const [thumb, setThumb] = useState(0)
  const [inq, setInq] = useState(false)
  const [cc, setCc] = useState(cartCount())

  useEffect(() => {
    api.get('/api/shop/products').then((d) => {
      const found = d.products.find((x) => x.id === id)
      setP(found || null)
      if (found) {
        try {
          const rec = JSON.parse(localStorage.getItem('dk_recent') || '[]').filter((x) => x !== id).slice(0, 8)
          localStorage.setItem('dk_recent', JSON.stringify([id, ...rec]))
        } catch { /* حالت خصوصی */ }
      }
    }).catch(() => {})
    const on = () => setCc(cartCount())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [id])

  if (!p) return <Frame q="" cc={0}><div className="dk-empty"><span className="em">🔎</span><p>این کالا یافت نشد</p></div></Frame>
  const disc = p.discount_pct > 0
  const add = () => { addToCart(p.id); toast(`«${p.name}» به سبد اضافه شد`, 'ok') }

  return (
    <Frame q="" cc={cc}>
      <div className="dk-crumb">
        <button onClick={() => navigate('/')}>کشتیارکالا</button> /
        <button onClick={() => navigate('/shop')}>فروشگاه</button> /
        <button onClick={() => navigate(`/shop?cat=${encodeURIComponent(p.category)}`)}>{p.category}</button> /
        <span>{p.name}</span>
      </div>
      <div className="dk-product">
        {/* گالری */}
        <div className="dk-gallery">
          <div className="dk-bigimg" style={{ background: CATG[p.category] || CATG['سایر'] }}>
            {{ 0: p.emoji, 1: '🌱', 2: '🔖', 3: '🏞️' }[thumb]}
          </div>
          <div className="dk-thumbs">
            {[[0, p.emoji], [1, '🌱'], [2, '🔖'], [3, '🏞️']].map(([i, em]) => (
              <button className={`dk-thumb ${thumb === i ? 'on' : ''}`} key={i} onClick={() => setThumb(i)}>{em}</button>
            ))}
          </div>
          <div className="dk-dkp">DKP-{1000000 + p.id}</div>
        </div>

        {/* اطلاعات */}
        <div className="dk-pinfo">
          <h1>{p.name}</h1>
          <div className="dk-chips">
            <span className="dk-chip">⭐ درجه {p.grade}</span>
            <span className="dk-chip">{GEMOJI[p.category]} {p.category}</span>
            {p.batch_code && <span className="dk-chip">کد بچ: <bdi dir="ltr">{p.batch_code}</bdi></span>}
            <span className="dk-chip">{p.stock_kg > 0 ? `موجودی: ${fa(p.stock_kg)} کیلوگرم` : 'ناموجود'}</span>
          </div>
          <div className="dk-features">
            <div className="dk-feature"><span className="k">دسته</span><span className="v">{p.category}</span></div>
            <div className="dk-feature"><span className="k">درجه کیفیت</span><span className="v">درجه {p.grade}</span></div>
            <div className="dk-feature"><span className="k">اصل و منشأ</span><span className="v">باغ کشتیار — زرین‌دشت</span></div>
          </div>
          <div className="dk-tabs">
            {['معرفی', 'مشخصات'].map((t) => (
              <button className={`dk-tab ${tab === t ? 'on' : ''}`} key={t} onClick={() => setTab(t)}>{t}</button>
            ))}
          </div>
          {tab === 'معرفی' ? (
            <p className="dk-desc">
              این کالا مستقیماً از برداشت روز قطعه‌های باغ کشتیار عرضه می‌شود: پس از برداشت، محصول در بسته‌بندی بهداشتی
              درجه‌بندی و سورت می‌شود، بچ‌دار می‌گردد و با کد بچ قابل رهگیری است — می‌توانید ببینید محصول از کدام قطعه
              و در چه تاریخی برداشت شده است. موجودی نمایش‌داده‌شده همان موجودی آزاد انبار سامانه است و پس از ثبت سفارش،
              رزرو {fa(48)} ساعته برای شما نگه داشته می‌شود.
            </p>
          ) : (
            <table className="dk-spec"><tbody>
              <tr><td>دسته</td><td>{p.category}</td></tr>
              <tr><td>درجه</td><td>{p.grade}</td></tr>
              <tr><td>کد بچ</td><td><bdi dir="ltr">{p.batch_code || '—'}</bdi></td></tr>
              <tr><td>موجودی انبار</td><td>{p.stock_kg > 0 ? `${fa(p.stock_kg)} کیلوگرم` : 'ناموجود'}</td></tr>
              <tr><td>کد کالا</td><td><bdi dir="ltr">DKP-{1000000 + p.id}</bdi></td></tr>
            </tbody></table>
          )}
        </div>

        {/* جعبه خرید */}
        <div className="dk-buybox">
          <div className="dk-seller">
            <div><b>کشتیار ۳۶۰</b><div className="sat">۹۸٪ رضایت — عملکرد عالی</div></div>
            <span>🏅</span>
          </div>
          <div className="dk-buyprice">
            {disc && <><span className="dk-badge">{fa(p.discount_pct)}٪</span> <span className="dk-old">{toman(p.price_rial)}</span></>}
            <div className={`dk-new ${disc ? 'disc' : ''}`}>{toman(disc ? p.final_rial : p.price_rial)}</div>
          </div>
          <button className="dk-ctabuy" onClick={add} disabled={p.stock_kg <= 0}>
            {p.stock_kg <= 0 ? 'ناموجود' : 'افزودن به سبد خرید'}
          </button>
          <div className="dk-guarantee">🛡️ رزرو {fa(48)} ساعته پس از افزودن به سبد</div>
          <div className="dk-guarantee">🚚 ارسال سریع از باغ — بسته‌بندی بهداشتی</div>
          <div className="dk-guarantee">↩️ درخواست مرجوعی پس از تحویل از حساب خریدار</div>
          <button className="dk-pghost" onClick={() => setInq(true)}>سفارش بدون حساب — درخواست تماس کارشناس فروش</button>
        </div>
      </div>

      {inq && <Inquiry product={p} onClose={() => setInq(false)} />}
    </Frame>
  )
}

/* ───── صفحه سبد خرید ───── */
function CartPage() {
  const toast = useToast()
  const [items, setItems] = useState(getCart())
  const [prods, setProds] = useState([])
  const [recents, setRecents] = useState([])
  const [cc, setCc] = useState(cartCount())
  const [flow, setFlow] = useState(null) // 'login' | 'paying' | 'done' | 'fail'
  const [order, setOrder] = useState(null)

  const refresh = () => { setItems(getCart()); setCc(cartCount()) }
  useEffect(() => {
    api.get('/api/shop/products').then((d) => {
      setProds(d.products)
      try {
        const rec = JSON.parse(localStorage.getItem('dk_recent') || '[]')
        setRecents(rec.map((id) => d.products.find((p) => p.id === id)).filter(Boolean).slice(0, 8))
      } catch { /* حالت خصوصی */ }
    }).catch(() => {})
    window.addEventListener('cartchange', refresh)
    return () => window.removeEventListener('cartchange', refresh)
  }, [])

  const rows = items.map((x) => ({ ...x, p: prods.find((p) => p.id === x.id) })).filter((x) => x.p)
  const total = rows.reduce((s, x) => s + (x.p.final_rial || x.p.price_rial) * x.qty, 0)

  return (
    <Frame q="" cc={cc}>
      <div className="dk-crumb">
        <button onClick={() => navigate('/')}>کشتیارکالا</button> / <button onClick={() => navigate('/shop')}>فروشگاه</button> / <span>سبد خرید</span>
      </div>
      <div className="dk-cartpage">
        <div className="dk-cartmain">
          <h2>سبد خرید</h2>
          {rows.length === 0 ? (
            <div className="dk-empty">
              <span className="em">🛒</span>
              <p>سبد کشتیارکالایی شما خالی است!</p>
              <button className="dk-ctabuy" style={{ width: 'auto', marginTop: 16, padding: '12px 30px' }} onClick={() => navigate('/shop')}>مشاهده محصولات ←</button>
            </div>
          ) : rows.map((x) => (
            <div className="dk-citem" key={x.id}>
              <div className="dk-ctile" style={{ background: CATG[x.p.category] || CATG['سایر'] }}
                onClick={() => navigate(`/shop/product/${x.id}`)}>{x.p.emoji}</div>
              <div className="dk-cn">
                <b>{x.p.name}</b>
                <div className={`dk-new ${x.p.discount_pct ? 'disc' : ''}`}>
                  {toman(x.p.final_rial || x.p.price_rial)} × {fa(x.qty)} = {toman((x.p.final_rial || x.p.price_rial) * x.qty)}
                </div>
              </div>
              <div className="shp-qty sm">
                <button onClick={() => { setCartQty(x.id, x.qty - 1); refresh() }}>−</button>
                <b>{fa(x.qty)}</b>
                <button onClick={() => { setCartQty(x.id, x.qty + 1); refresh() }}>+</button>
              </div>
            </div>
          ))}
        </div>
        {rows.length > 0 && (
          <div className="dk-sumcard">
            <div className="row"><span>قیمت کالاها ({fa(rows.reduce((s, x) => s + x.qty, 0))})</span><span>{toman(total)}</span></div>
            <div className="row"><span>تخفیف شگفت‌انگیز</span><span style={{ color: '#ef4056' }}>اعمال شده ✓</span></div>
            <div className="dk-shipping">🚚 ارسال رایگان برای سفارش بالای ۵۰۰٬۰۰۰ تومان</div>
            <div className="row total"><span>جمع سبد</span><b>{toman(total)}</b></div>
            <button className="dk-ctabuy" style={{ marginTop: 14 }} onClick={() => setFlow(getToken() ? 'paying' : 'login')}>ثبت سفارش ←</button>
            <button className="dk-pghost" onClick={() => { clearCart(); refresh() }}>حذف همه کالاها</button>
          </div>
        )}
      </div>

      {recents.length > 0 && (
        <div className="dk-section" style={{ marginTop: 16 }}>
          <div className="dk-sechead"><h3>بازدیدهای اخیر شما</h3></div>
          <div className="dk-row">
            {recents.map((p) => (
              <DkCard key={p.id} p={p} onOpen={(x) => navigate(`/shop/product/${x.id}`)} onAdd={(x) => { addToCart(x.id); toast(`«${x.name}» به سبد اضافه شد`, 'ok') }} />
            ))}
          </div>
        </div>
      )}

      {flow === 'login' && <BuyerLogin onOk={() => setFlow('paying')} onClose={() => setFlow(null)} />}
      {flow === 'paying' && <Paying onDone={(o) => { clearCart(); refresh(); setOrder(o); setFlow('done') }} onFail={(m) => { setOrder({ error: m }); setFlow('fail') }} />}
      {(flow === 'done' || flow === 'fail') && <Done order={order} fail={flow === 'fail'} onClose={() => setFlow(null)} />}
    </Frame>
  )
}

/* ───── تسویه: ورود خریدار درجا، پرداخت، نتیجه ───── */
function BuyerLogin({ onOk, onClose }) {
  const [u, setU] = useState('buyer')
  const [p, setP] = useState('Keshtyar@1405')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const go = async () => {
    setBusy(true); setErr('')
    try {
      const d = await api.post('/api/auth/login', { username: u.trim(), password: p })
      setToken(d.access_token)
      if (d.user.role !== 'buyer') { setErr('این حساب نقش خریدار ندارد — با حساب خریدار وارد شوید'); setBusy(false); return }
      onOk()
    } catch (e) { setErr(e.message || 'ورود ناموفق'); setBusy(false) }
  }
  return (
    <div className="shp-modal" onClick={onClose}>
      <div className="shp-dialog login" onClick={(e) => e.stopPropagation()}>
        <button className="shp-x" onClick={onClose}>✕</button>
        <h3>🔐 ورود | ثبت‌نام خریدار</h3>
        <p className="shp-note">برای ثبت نهایی سفارش به حساب خریدار نیاز است؛ بدون حساب از «سفارش بدون حساب» استفاده کنید.</p>
        <input className="shp-inp" value={u} onChange={(e) => setU(e.target.value)} placeholder="نام کاربری (buyer)" />
        <input className="shp-inp" type="password" value={p} onChange={(e) => setP(e.target.value)} placeholder="رمز عبور" />
        {err && <div className="shp-err">⚠️ {err}</div>}
        <button className="dk-ctabuy" disabled={busy} onClick={go}>{busy ? 'در حال ورود…' : 'ورود و ادامه خرید'}</button>
      </div>
    </div>
  )
}

function Paying({ onDone, onFail }) {
  useEffect(() => {
    (async () => {
      try {
        const prods = (await api.get('/api/shop/products')).products
        for (const x of getCart()) {
          const p = prods.find((y) => y.id === x.id)
          if (!p) continue
          for (let i = 0; i < x.qty; i++) await api.post('/api/buyer/cart/items', { product_id: x.id })
        }
        const r = await api.post('/api/buyer/cart/checkout')
        onDone({ code: r.order_code, message: r.message })
      } catch (e) { onFail(e.message || 'تسویه ناموفق') }
    })()
  }, [])
  return <div className="shp-modal"><div className="shp-dialog paying"><div className="bootlogo">🧾</div><p>در حال ثبت رزروها و قطعی‌سازی سفارش…</p></div></div>
}

function Done({ order, fail, onClose }) {
  const [track, setTrack] = useState(null)
  const see = () => { api.get(`/api/shop/track/${order.code}`).then(setTrack).catch(() => {}) }
  return (
    <div className="shp-modal" onClick={onClose}>
      <div className="shp-dialog done" onClick={(e) => e.stopPropagation()}>
        <button className="shp-x" onClick={onClose}>✕</button>
        {fail ? (
          <>
            <div className="shp-doneic warn">⚠️</div>
            <h3>سفارش قطعی نشد</h3>
            <p className="shp-note">{order.error}</p>
            <button className="dk-ctabuy" onClick={onClose}>بازگشت به فروشگاه</button>
          </>
        ) : (
          <>
            <div className="shp-doneic">🎉</div>
            <h3>سفارش شما با موفقیت ثبت شد</h3>
            <p className="shp-note">{order.message}</p>
            <code className="shp-code">{order.code}</code>
            <div className="shp-brow">
              <button className="dk-ctabuy" style={{ width: 'auto', padding: '12px 24px' }} onClick={see}>📦 پیگیری سفارش</button>
              <button className="dk-pghost" style={{ width: 'auto' }} onClick={() => navigate('/shop')}>ادامه خرید</button>
            </div>
            {track && (
              <div className="shp-track">
                <b>{track.code}</b> — <span>{track.status_fa}</span>
                {track.items.map((i, k) => <div className="shp-ti" key={k}>{i.name} × {fa(i.qty)} — {toman(i.price_rial)}</div>)}
                <b className="shp-tt">جمع: {toman(track.total_rial)}</b>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

function Inquiry({ product, onClose }) {
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [res, setRes] = useState(null)
  const [busy, setBusy] = useState(false)
  const send = async () => {
    setBusy(true)
    try {
      const r = await api.post('/api/shop/inquiries', { name: name.trim(), phone: phone.trim(), product_id: product.id, qty: 1, note: '' })
      setRes(r)
    } catch (e) { setRes({ error: e.message }) } finally { setBusy(false) }
  }
  return (
    <div className="shp-modal" onClick={onClose}>
      <div className="shp-dialog login" onClick={(e) => e.stopPropagation()}>
        <button className="shp-x" onClick={onClose}>✕</button>
        {res ? (
          <>
            <div className="shp-doneic">📞</div>
            <h3>{res.error ? 'ثبت نشد' : 'درخواست ثبت شد'}</h3>
            <p className="shp-note">{res.error || res.message}</p>
            <button className="dk-ctabuy" onClick={onClose}>بستن</button>
          </>
        ) : (
          <>
            <h3>📞 درخواست خرید — بدون حساب</h3>
            <p className="shp-note">برای «{product.name}» کارشناس فروش تماس می‌گیرد.</p>
            <input className="shp-inp" value={name} onChange={(e) => setName(e.target.value)} placeholder="نام شما" />
            <input className="shp-inp" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="شماره تماس" />
            <button className="dk-ctabuy" disabled={busy || !name.trim()} onClick={send}>{busy ? 'در حال ثبت…' : 'ثبت درخواست'}</button>
          </>
        )}
      </div>
    </div>
  )
}
