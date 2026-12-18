/* فروشگاه آنلاین دیجیتال — تجربه خرید مشتری‌محور (سبد، رزرو، تسویه، درخواست بدون حساب، پیگیری) */
import { useEffect, useMemo, useState } from 'react'
import { navigate } from '../router.js'
import { api, setToken, getToken } from '../api.js'
import { useToast } from '../components/ui.jsx'
import { addToCart, getCart, setQty as setCartQty, clearCart, cartCount, toman } from '../shopcart.js'

export default function Shop() {
  const toast = useToast()
  const [prods, setProds] = useState([])
  const [cats, setCats] = useState([])
  const [q, setQ] = useState(new URLSearchParams(window.location.search).get('q') || '')
  const [cat, setCat] = useState(new URLSearchParams(window.location.search).get('cat') || '')
  const [sort, setSort] = useState('pop')
  const [openP, setOpenP] = useState(null)
  const [qty, setQty] = useState(1)
  const [drawer, setDrawer] = useState(false)
  const [checkout, setCheckout] = useState(null) // 'login' | 'paying' | 'done' | 'fail'
  const [order, setOrder] = useState(null)
  const [inqP, setInqP] = useState(null)
  const [cc, setCc] = useState(cartCount())

  useEffect(() => {
    api.get('/api/shop/products').then((d) => {
      setProds(d.products)
      setCats(d.categories)
      const add = new URLSearchParams(window.location.search).get('add')
      const p = d.products.find((x) => String(x.id) === add)
      if (p) setOpenP(p)
    }).catch(() => {})
    const on = () => setCc(cartCount())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])

  const shown = useMemo(() => {
    let list = prods.filter((p) => (!cat || p.category === cat) && (!q || p.name.includes(q)))
    if (sort === 'cheap') list = [...list].sort((a, b) => a.price_rial - b.price_rial)
    if (sort === 'expensive') list = [...list].sort((a, b) => b.price_rial - a.price_rial)
    return list
  }, [prods, cat, q, sort])

  const CATG = { انار: 'linear-gradient(150deg,#ffd9d9,#fff2f2)', انگور: 'linear-gradient(150deg,#e8d9ff,#f7f2ff)', زعفران: 'linear-gradient(150deg,#ffe7b3,#fff8e8)', خرما: 'linear-gradient(150deg,#f2dfc4,#fdf6ec)', کشمش: 'linear-gradient(150deg,#dcd2f2,#f3effc)', آبمیوه: 'linear-gradient(150deg,#ffd6d6,#fff0f0)', خشکبار: 'linear-gradient(150deg,#ecdfc8,#f9f3e8)', سایر: 'linear-gradient(150deg,#e3e9ee,#f5f8fa)' }
  const GEMOJI = { انار: '🍎', انگور: '🍇', زعفران: '🌸', خرما: '🌴', کشمش: '🫐', آبمیوه: '🧃', خشکبار: '🥜', سایر: '🧺' }

  const open = (p) => { setOpenP(p); setQty(1) }
  const add = (p, n = 1) => {
    addToCart(p.id, n)
    toast(`«${p.name}» به سبد اضافه شد — رزرو واقعی هنگام تسویه انجام می‌شود`, 'ok')
    setOpenP(null)
  }

  return (
    <div className="sf-root">
      <header className="sf-head shop">
        <div className="sf-wrap sf-headin">
          <a className="sf-logo" href="/" onClick={(e) => { e.preventDefault(); navigate('/') }}>
            <span className="sf-lg">🌾</span>
            <span><b>فروشگاه کشتیار۳۶۰</b><small>مستقیم از باغ</small></span>
          </a>
          <form className="sf-search" onSubmit={(e) => { e.preventDefault(); }}>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="جستجو در محصولات…" />
            <button aria-label="جستجو">🔍</button>
          </form>
          <div className="sf-acts">
            <button className="sf-cartbtn" onClick={() => setDrawer(true)}>
              <span className="sf-ic">🛒</span><span className="sf-lbl">سبد</span>
              {cc > 0 && <i className="sf-bn">{cc.toLocaleString('fa-IR')}</i>}
            </button>
            <button className="sf-shopbtn back" onClick={() => navigate('/')}>→ سایت اصلی</button>
          </div>
        </div>
        <div className="sf-wrap sf-cats shop">
          <button className={`sf-cat ${!cat ? 'on' : ''}`} onClick={() => setCat('')}>🧺 همه</button>
          {cats.map((c) => (
            <button className={`sf-cat ${cat === c ? 'on' : ''}`} key={c} onClick={() => setCat(c)}>{GEMOJI[c]} {c}</button>
          ))}
          <select className="sf-sort" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="pop">پرفروش‌ترین</option>
            <option value="cheap">ارزان‌ترین</option>
            <option value="expensive">گران‌ترین</option>
          </select>
        </div>
      </header>

      <div className="sf-wrap">
        {q && <div className="sf-qnote">نتایج جستجوی «{q}» — {shown.length.toLocaleString('fa-IR')} محصول <button onClick={() => setQ('')}>حذف فیلتر</button></div>}
        <div className="sf-grid">
          {shown.map((p) => (
            <div className="sf-card" key={p.id} onClick={() => open(p)}>
              <div className="sf-img" style={{ background: CATG[p.category] || CATG['سایر'] }}>
                <span className="sf-em">{p.emoji}</span>
                {p.low_stock && p.stock_kg > 0 && <span className="sf-lblw">آخرین موجودی</span>}
                {p.stock_kg <= 0 && <span className="sf-lblout">ناموجود</span>}
              </div>
              <div className="sf-cbody">
                <h3>{p.name}</h3>
                <div className="sf-cmeta"><span className="sf-grade">درجه {p.grade}</span><span className="sf-cattag">{p.category}</span></div>
                <div className="sf-crow">
                  <b>{toman(p.price_rial)}</b>
                  <button className="sf-add" onClick={(e) => { e.stopPropagation(); open(p) }} disabled={p.stock_kg <= 0}>
                    {p.stock_kg <= 0 ? 'ناموجود' : 'خرید'}
                  </button>
                </div>
              </div>
            </div>
          ))}
          {!shown.length && <div className="sf-empty">🔍 محصولی با این فیلترها پیدا نشد — فیلتر را بردارید</div>}
        </div>
      </div>

      {openP && (
        <div className="shp-modal" onClick={() => setOpenP(null)}>
          <div className="shp-dialog" onClick={(e) => e.stopPropagation()}>
            <button className="shp-x" onClick={() => setOpenP(null)}>✕</button>
            <div className="shp-img" style={{ background: CATG[openP.category] || CATG['سایر'] }}><span className="sf-em">{openP.emoji}</span></div>
            <div className="shp-info">
              <h3>{openP.name}</h3>
              <div className="sf-cmeta">
                <span className="sf-grade">درجه {openP.grade}</span>
                <span className="sf-cattag">{openP.category}</span>
                {openP.batch_code && <code>بچ {openP.batch_code}</code>}
              </div>
              <p className="shp-desc">برداشت از قطعه‌های خودمان، سورت و بسته‌بندی همان روز؛ رهگیری کامل با کد بچ روی بسته. موجودی واقعی از انبار سامانه — رزرو ۴۸ ساعته پس از افزودن به سبد.</p>
              <div className="shp-stock">موجودی انبار: <b>{openP.stock_kg > 0 ? `${openP.stock_kg.toLocaleString('fa-IR')} کیلوگرم` : 'ناموجود'}</b></div>
              <div className="shp-buyc">
                <div className="shp-qty">
                  <button onClick={() => setQty(Math.max(1, qty - 1))}>−</button>
                  <b>{qty.toLocaleString('fa-IR')}</b>
                  <button onClick={() => setQty(Math.min(9, qty + 1))}>+</button>
                </div>
                <b className="shp-price">{toman(openP.price_rial)}</b>
              </div>
              <button className="sf-cta wide" onClick={() => add(openP, qty)} disabled={openP.stock_kg <= 0}>🛒 افزودن به سبد</button>
              <button className="shp-ghost" onClick={() => { setInqP(openP); setOpenP(null) }}>سفارش بدون حساب — درخواست تماس کارشناس فروش</button>
            </div>
          </div>
        </div>
      )}

      {inqP && <Inquiry product={inqP} onClose={() => setInqP(null)} />}

      {drawer && (
        <div className="shp-modal drawer" onClick={() => setDrawer(false)}>
          <div className="shp-dialog cartd" onClick={(e) => e.stopPropagation()}>
            <button className="shp-x" onClick={() => setDrawer(false)}>✕</button>
            <h3>🛒 سبد خرید شما</h3>
            <CartBody onCheckout={() => { setDrawer(false); setCheckout(getToken() ? 'paying' : 'login') }} onGuest={() => { setDrawer(false); setInqP({ name: 'سبد خرید شما', guestCart: true }) }} />
          </div>
        </div>
      )}

      {checkout === 'login' && <BuyerLogin onOk={() => setCheckout('paying')} onClose={() => setCheckout(null)} />}
      {checkout === 'paying' && <Paying onDone={(o) => { clearCart(); setOrder(o); setCheckout('done') }} onFail={(m) => { setOrder({ error: m }); setCheckout('fail') }} />}
      {(checkout === 'done' || checkout === 'fail') && <Done order={order} fail={checkout === 'fail'} onClose={() => setCheckout(null)} />}
    </div>
  )
}

function CartBody({ onCheckout, onGuest }) {
  const items = getCart()
  const [prods, setProds] = useState([])
  useEffect(() => { api.get('/api/shop/products').then((d) => setProds(d.products)).catch(() => {}) }, [])
  const rows = items.map((x) => ({ ...x, p: prods.find((p) => p.id === x.id) })).filter((x) => x.p)
  const total = rows.reduce((s, x) => s + x.p.price_rial * x.qty, 0)
  if (!rows.length) return <div className="sf-empty">سبد شما خالی است — از ویترین محصول انتخاب کنید 🛒</div>
  return (
    <>
      <div className="shp-citems">
        {rows.map((x) => (
          <div className="shp-citem" key={x.id}>
            <span className="shp-ce">{x.p.emoji}</span>
            <div className="shp-cn"><b>{x.p.name}</b><span>{toman(x.p.price_rial)}</span></div>
            <div className="shp-qty sm">
              <button onClick={() => setCartQty(x.id, x.qty - 1)}>−</button><b>{x.qty.toLocaleString('fa-IR')}</b><button onClick={() => setCartQty(x.id, x.qty + 1)}>+</button>
            </div>
          </div>
        ))}
      </div>
      <div className="shp-total">جمع کل: <b>{toman(total)}</b></div>
      <button className="sf-cta wide" onClick={onCheckout}>تسویه و ثبت سفارش ←</button>
      <button className="shp-ghost" onClick={onGuest}>بدون حساب کاربری — درخواست تماس برای این سبد</button>
      <p className="shp-note">تسویه نمایشی است: پس از ثبت، رزروها به سفارش واقعی در سامانه تبدیل می‌شود و کد پیگیری می‌گیرید.</p>
    </>
  )
}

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
        <h3>🔐 ورود خریدار برای تسویه</h3>
        <p className="shp-note">خرید بدون حساب با «درخواست تماس» هم ممکن است؛ برای تسویه آنلاین به حساب خریدار نیاز است.</p>
        <input className="shp-inp" value={u} onChange={(e) => setU(e.target.value)} placeholder="نام کاربری (buyer)" />
        <input className="shp-inp" type="password" value={p} onChange={(e) => setP(e.target.value)} placeholder="رمز عبور" />
        {err && <div className="shp-err">⚠️ {err}</div>}
        <button className="sf-cta wide" disabled={busy} onClick={go}>{busy ? 'در حال ورود…' : 'ورود و ادامه خرید'}</button>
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
            <button className="sf-cta wide" onClick={onClose}>بازگشت به فروشگاه</button>
          </>
        ) : (
          <>
            <div className="shp-doneic">🎉</div>
            <h3>سفارش شما ثبت شد!</h3>
            <p className="shp-note">{order.message}</p>
            <code className="shp-code">{order.code}</code>
            <div className="shp-brow">
              <button className="sf-cta" onClick={see}>📦 پیگیری سفارش</button>
              <button className="shp-ghost" onClick={onClose}>ادامه خرید</button>
            </div>
            {track && (
              <div className="shp-track">
                <b>{track.code}</b> — <span>{track.status_fa}</span>
                {track.items.map((i, k) => <div className="shp-ti" key={k}>{i.name} × {i.qty.toLocaleString('fa-IR')} — {toman(i.price_rial)}</div>)}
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
  const items = product.guestCart ? getCart() : [{ id: product.id }]
  const send = async () => {
    setBusy(true)
    try {
      const prods = (await api.get('/api/shop/products')).products
      const note = product.guestCart
        ? 'سبد: ' + items.map((x) => { const p = prods.find((y) => y.id === x.id); return `${p?.name || 'محصول'} ×${x.qty}` }).join(' ، ')
        : ''
      const r = await api.post('/api/shop/inquiries', {
        name: name.trim(), phone: phone.trim(),
        product_id: items[0]?.id || 0, qty: items[0]?.qty || 1, note,
      })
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
            <button className="sf-cta wide" onClick={onClose}>بستن</button>
          </>
        ) : (
          <>
            <h3>📞 درخواست خرید — بدون حساب</h3>
            <p className="shp-note">{product.guestCart ? 'کارشناس فروش برای سبد شما تماس می‌گیرد.' : `برای «${product.name}» کارشناس فروش تماس می‌گیرد.`}</p>
            <input className="shp-inp" value={name} onChange={(e) => setName(e.target.value)} placeholder="نام شما" />
            <input className="shp-inp" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="شماره تماس" />
            <button className="sf-cta wide" disabled={busy || !name.trim()} onClick={send}>{busy ? 'در حال ثبت…' : 'ثبت درخواست'}</button>
          </>
        )}
      </div>
    </div>
  )
}
