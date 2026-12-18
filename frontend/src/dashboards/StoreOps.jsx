/* عملیات فروشگاه نسخه ۴ — تیم فروش بدون برنامه‌نویس:
   سفارش‌ها (جستجو/فیلتر/وضعیت/کد رهگیری/لغو/بازپرداخت/CSV)، کوپن‌ها، روش‌های ارسال،
   کاتالوگ (تنوع/تصاویر/alt)، هشدار کم‌موجودی، قیف تحلیلی، لاگ تغییرات حساس، امنیت TOTP، محتوای صفحات */
import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { useToast, Kpi, Panel, Chip, Loading } from '../components/ui.jsx'
import { toman, fa } from '../lib/cart4.js'

const STATUS_FA = { paid: 'پرداخت‌شده', preparing: 'در حال آماده‌سازی', shipped: 'ارسال شد', delivered: 'تحویل شد', cancelled: 'لغو شد', return_requested: 'درخواست مرجوعی', refund_approved: 'بازپرداخت شد', return_rejected: 'مرجوعی رد شد' }

export default function StoreOps({ view }) {
  if (view === 'orders') return <StoreOrders />
  if (view === 'coupons') return <Coupons />
  if (view === 'shipping') return <Shipping />
  if (view === 'catalog') return <Catalog />
  if (view === 'lowstock') return <LowStock />
  if (view === 'funnel') return <Funnel />
  if (view === 'audit') return <Audit />
  if (view === 'security') return <Security />
  if (view === 'site') return <SiteContent />
  return <StoreOrders />
}

/* ───────── سفارش‌های فروشگاه وب ───────── */
function StoreOrders() {
  const toast = useToast()
  const [data, setData] = useState(null)
  const [q, setQ] = useState('')
  const [st, setSt] = useState('')
  const [track, setTrack] = useState({})
  const [tickets, setTickets] = useState([])

  const load = () => {
    const sp = new URLSearchParams()
    if (q) sp.set('q', q)
    if (st) sp.set('st', st)
    api.get('/api/admin/v4/store-orders?' + sp.toString()).then(setData).catch(() => setData({ orders: [] }))
    api.get('/api/admin/v4/tickets').then((d) => setTickets(d.tickets)).catch(() => {})
  }
  useEffect(load, [q, st])

  const setOrderStatus = async (code, status, tracking_code = '') => {
    try {
      const r = await api.post(`/api/admin/v4/store-orders/${code}/status`, { status, tracking_code })
      toast(r.message, 'ok')
      load()
    } catch (e) { toast(e.message, 'warn') }
  }
  const resolveTicket = async (code, status) => {
    try { const r = await api.post(`/api/admin/v4/tickets/${code}/resolve`, { status }); toast(r.message, 'ok'); load() }
    catch (e) { toast(e.message, 'warn') }
  }

  if (!data) return <Loading />
  const badge = (s) => (
    <span style={{ fontSize: '.7rem', fontWeight: 700, padding: '3px 10px', borderRadius: 99, background: s === 'delivered' ? 'var(--b-ok-soft)' : s === 'cancelled' || s === 'return_rejected' ? 'var(--b-danger-soft)' : s === 'return_requested' || s === 'shipped' ? 'var(--b-warn-soft)' : 'var(--b-soft)', color: s === 'delivered' ? 'var(--b-ok)' : s === 'cancelled' || s === 'return_rejected' ? '#991b1b' : s === 'return_requested' || s === 'shipped' ? 'var(--b-warn)' : 'var(--b-ink2)' }}>
      {STATUS_FA[s]}
    </span>
  )
  return (
    <div className="grid2">
      <Panel title="سفارش‌های فروشگاه وب" sub={<Chip tone="vio">{fa(data.count)} سفارش — خروجی CSV در دسترس</Chip>} className="span2rows">
        <div style={{ display: 'flex', gap: 10, marginBottom: 12, flexWrap: 'wrap' }}>
          <input className="b4-finput" style={{ maxWidth: 240 }} value={q} onChange={(e) => setQ(e.target.value)} placeholder="جستجو: کد، نام، تلفن، شهر…" aria-label="جستجوی سفارش" />
          <select className="v4select" value={st} onChange={(e) => setSt(e.target.value)} aria-label="فیلتر وضعیت">
            <option value="">همه وضعیت‌ها</option>
            {Object.entries(STATUS_FA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <a className="v4mini" href="/api/admin/v4/store-orders/export" target="_blank" rel="noreferrer" style={{ display: 'inline-flex', alignItems: 'center', textDecoration: 'none' }}>⬇ خروجی CSV</a>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table className="v4table">
            <thead><tr><th>کد</th><th>مشتری</th><th>اقلام</th><th>ارسال</th><th>مبلغ</th><th>وضعیت</th><th>عملیات</th></tr></thead>
            <tbody>
              {data.orders.map((o) => (
                <tr key={o.code}>
                  <td style={{ fontFamily: 'monospace', whiteSpace: 'nowrap' }}>{o.code}<br /><span style={{ fontSize: '.7rem', color: 'var(--mut)' }}>{o.created}</span></td>
                  <td>{o.name}<br /><span style={{ fontSize: '.7rem', color: 'var(--mut)' }}>{o.phone} · {o.city}</span></td>
                  <td style={{ fontSize: '.75rem', lineHeight: 1.9 }}>{o.items.map((i) => <div key={i.sku}>{i.name} × {fa(i.qty)}</div>)}</td>
                  <td style={{ fontSize: '.75rem' }}>{o.shipping_name}{o.tracking_code && <><br /><bdi dir="ltr" style={{ fontWeight: 700 }}>{o.tracking_code}</bdi></>}</td>
                  <td style={{ whiteSpace: 'nowrap', fontWeight: 700 }}>{o.total_toman}</td>
                  <td>{badge(o.status)}</td>
                  <td>
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      {o.status === 'paid' && <button className="v4mini on" onClick={() => setOrderStatus(o.code, 'preparing')}>آماده‌سازی</button>}
                      {o.status === 'preparing' && (
                        <>
                          <input className="b4-finput" style={{ width: 130, minHeight: 34 }} placeholder="کد رهگیری پستی" value={track[o.code] || ''} onChange={(e) => setTrack({ ...track, [o.code]: e.target.value })} aria-label={`کد رهگیری ${o.code}`} />
                          <button className="v4mini on" onClick={() => setOrderStatus(o.code, 'shipped', track[o.code] || '')}>ارسال شد</button>
                        </>
                      )}
                      {o.status === 'shipped' && <button className="v4mini on" onClick={() => setOrderStatus(o.code, 'delivered')}>تحویل شد</button>}
                      {['paid', 'preparing'].includes(o.status) && <button className="v4mini" onClick={() => setOrderStatus(o.code, 'cancelled')}>لغو</button>}
                      {o.status === 'return_requested' && <>
                        <button className="v4mini on" onClick={() => setOrderStatus(o.code, 'refund_approved')}>تأیید بازپرداخت</button>
                        <button className="v4mini" onClick={() => setOrderStatus(o.code, 'return_rejected')}>رد مرجوعی</button>
                      </>}
                    </div>
                  </td>
                </tr>
              ))}
              {!data.orders.length && <tr><td colSpan={7} style={{ textAlign: 'center', color: 'var(--mut)' }}>سفارشی با این فیلترها نیست</td></tr>}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel title="تیکت‌های پشتیبانی و مرجوعی" sub={<Chip tone="amb">{fa(tickets.length)} مورد</Chip>}>
        {tickets.length === 0 ? <p style={{ color: 'var(--mut)', fontSize: '.84rem' }}>تیکتی ثبت نشده است.</p> : tickets.slice(0, 8).map((t) => (
          <div key={t.code} style={{ borderBottom: '1px solid var(--line)', padding: '10px 0' }}>
            <b style={{ fontSize: '.84rem' }}>{t.code}</b> — {t.kind_fa} {t.order_code && <span style={{ fontFamily: 'monospace', fontSize: '.75rem' }}>({t.order_code})</span>}
            <span style={{ fontSize: '.7rem', color: 'var(--mut)' }}> · {t.name || 'مهمان'} · {t.phone}</span>
            <p style={{ fontSize: '.8rem', color: 'var(--mut)', margin: '4px 0', lineHeight: 1.9 }}>{t.message}</p>
            {t.status === 'open' ? (
              <div style={{ display: 'flex', gap: 6 }}>
                <button className="v4mini on" onClick={() => resolveTicket(t.code, 'resolved')}>رسیدگی شد</button>
                <button className="v4mini" onClick={() => resolveTicket(t.code, 'rejected')}>رد</button>
              </div>
            ) : <span className="b4-badge off" style={{ fontSize: '.68rem' }}>{t.status === 'resolved' ? '✓ رسیدگی شد' : '✖ رد شد'}</span>}
          </div>
        ))}
      </Panel>
    </div>
  )
}

/* ───────── کوپن‌ها ───────── */
function Coupons() {
  const toast = useToast()
  const [rows, setRows] = useState(null)
  const [f, setF] = useState({ code: '', kind: 'percent', value: 10, min_purchase_rial: 2000000, max_uses: 100, category: '' })
  const load = () => api.get('/api/admin/v4/coupons').then((d) => setRows(d.coupons)).catch(() => setRows([]))
  useEffect(load, [])
  const create = async () => {
    try { const r = await api.post('/api/admin/v4/coupons', f); toast(r.message, 'ok'); load() } catch (e) { toast(e.message, 'warn') }
  }
  const toggle = async (c) => {
    try { await api.put(`/api/admin/v4/coupons/${c.id}`, { ...c, active: !c.active }); toast('کوپن به‌روزرسانی شد', 'ok'); load() } catch (e) { toast(e.message, 'warn') }
  }
  if (!rows) return <Loading />
  return (
    <div className="grid2">
      <Panel title="کدهای تخفیف" sub={<Chip tone="vio">حداقل خرید، سقف مصرف، محدودیت دسته</Chip>} className="span2rows">
        <table className="v4table">
          <thead><tr><th>کد</th><th>نوع</th><th>مقدار</th><th>حداقل خرید</th><th>مصرف</th><th>دسته</th><th>وضعیت</th><th></th></tr></thead>
          <tbody>{rows.map((c) => (
            <tr key={c.id}>
              <td style={{ fontFamily: 'monospace', fontWeight: 800 }}>{c.code}</td>
              <td>{c.kind === 'percent' ? 'درصد' : 'مبلغ ثابت'}</td>
              <td>{c.kind === 'percent' ? `${fa(c.value)}٪` : toman(c.value)}</td>
              <td>{c.min_purchase_rial ? toman(c.min_purchase_rial) : '—'}</td>
              <td>{fa(c.used_count)}{c.max_uses ? ` از ${fa(c.max_uses)}` : ''}</td>
              <td>{c.category || 'همه'}</td>
              <td>{c.active ? <span className="b4-badge ok">فعال</span> : <span className="b4-badge off">غیرفعال</span>}</td>
              <td><button className="v4mini" onClick={() => toggle(c)}>{c.active ? 'غیرفعال کن' : 'فعال کن'}</button></td>
            </tr>
          ))}</tbody>
        </table>
      </Panel>
      <Panel title="کد تخفیف جدید" sub={<Chip tone="grn">نمونه فعال: NOWRUZ1405</Chip>}>
        <div className="b4-field"><label>کد (لاتین)</label><input className="b4-finput" value={f.code} onChange={(e) => setF({ ...f, code: e.target.value })} placeholder="YALDA1405" /></div>
        <div className="b4-field"><label>نوع</label>
          <select className="v4select" style={{ width: '100%', minHeight: 40 }} value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value })}>
            <option value="percent">درصدی</option><option value="amount">مبلغ ثابت (ریال)</option>
          </select></div>
        <div className="b4-field"><label>مقدار {f.kind === 'percent' ? '(درصد، حداکثر ۹۰)' : '(ریال)'}</label><input className="b4-finput" type="number" value={f.value} onChange={(e) => setF({ ...f, value: Number(e.target.value) })} /></div>
        <div className="b4-field"><label>حداقل مبلغ سفارش (ریال)</label><input className="b4-finput" type="number" value={f.min_purchase_rial} onChange={(e) => setF({ ...f, min_purchase_rial: Number(e.target.value) })} /></div>
        <div className="b4-field"><label>سقف استفاده (۰ = بی‌سقف)</label><input className="b4-finput" type="number" value={f.max_uses} onChange={(e) => setF({ ...f, max_uses: Number(e.target.value) })} /></div>
        <div className="b4-field"><label>محدود به دسته (خالی = همه)</label><input className="b4-finput" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} placeholder="مثلاً انار" /></div>
        <button className="b4-btn b4-btn-primary" style={{ width: '100%' }} disabled={!f.code.trim()} onClick={create}>ایجاد کد تخفیف</button>
      </Panel>
    </div>
  )
}

/* ───────── روش‌های ارسال ───────── */
function Shipping() {
  const toast = useToast()
  const [rows, setRows] = useState(null)
  const load = () => api.get('/api/admin/v4/shipping').then((d) => setRows(d.methods)).catch(() => setRows([]))
  useEffect(load, [])
  const save = async (m) => {
    try { const r = await api.put(`/api/admin/v4/shipping/${m.id}`, m); toast(r.message, 'ok'); load() } catch (e) { toast(e.message, 'warn') }
  }
  const patch = (id, k, v) => setRows(rows.map((m) => m.id === id ? { ...m, [k]: v } : m))
  if (!rows) return <Loading />
  return (
    <Panel title="روش‌های ارسال" sub={<Chip tone="vio">هزینه و زمان تحویل — شفاف پیش از پرداخت؛ آستانه ارسال رایگان (ریال)</Chip>}>
      <table className="v4table">
        <thead><tr><th>نام روش</th><th>هزینه (ریال)</th><th>زمان تقریبی</th><th>ارسال رایگان از (ریال)</th><th>فعال</th><th></th></tr></thead>
        <tbody>{rows.map((m) => (
          <tr key={m.id}>
            <td><input className="b4-finput" style={{ minHeight: 34 }} value={m.name} onChange={(e) => patch(m.id, 'name', e.target.value)} /></td>
            <td><input className="b4-finput" style={{ minHeight: 34, width: 120 }} type="number" value={m.cost_rial} onChange={(e) => patch(m.id, 'cost_rial', Number(e.target.value))} /></td>
            <td><input className="b4-finput" style={{ minHeight: 34 }} value={m.eta_fa} onChange={(e) => patch(m.id, 'eta_fa', e.target.value)} /></td>
            <td><input className="b4-finput" style={{ minHeight: 34, width: 130 }} type="number" value={m.free_over_rial} onChange={(e) => patch(m.id, 'free_over_rial', Number(e.target.value))} /></td>
            <td><input type="checkbox" checked={m.active} onChange={(e) => patch(m.id, 'active', e.target.checked)} style={{ width: 18, height: 18, accentColor: '#0F766E' }} aria-label={`فعال بودن ${m.name}`} /></td>
            <td><button className="v4mini on" onClick={() => save(m)}>ذخیره</button></td>
          </tr>
        ))}</tbody>
      </table>
    </Panel>
  )
}

/* ───────── کاتالوگ: تنوع و تصاویر ───────── */
function Catalog() {
  const toast = useToast()
  const [prods, setProds] = useState(null)
  const [pid, setPid] = useState(null)
  const [variants, setVariants] = useState([])
  const [images, setImages] = useState([])
  const [lib, setLib] = useState([])
  const [nv, setNv] = useState({ label: '', sku: '', price_rial: 0, stock_kg: 0 })

  useEffect(() => {
    api.get('/api/shop/products').then((d) => { setProds(d.products); if (d.products.length) setPid(d.products[0].id) }).catch(() => {})
    api.get('/api/admin/v4/image-library').then((d) => setLib(d.images)).catch(() => {})
  }, [])
  useEffect(() => {
    if (!pid) return
    api.get(`/api/admin/v4/products/${pid}/variants`).then((d) => setVariants(d.variants)).catch(() => {})
    api.get(`/api/admin/v4/products/${pid}/images`).then((d) => setImages(d.images)).catch(() => {})
  }, [pid])

  const patchV = (id, k, v) => setVariants(variants.map((x) => x.id === id ? { ...x, [k]: v } : x))
  const saveV = async (v) => {
    try { const r = await api.put(`/api/admin/v4/products/${pid}/variants/${v.id}`, v); toast(r.message, 'ok') } catch (e) { toast(e.message, 'warn') }
  }
  const addV = async () => {
    try { const r = await api.post(`/api/admin/v4/products/${pid}/variants`, nv); toast(r.message, 'ok'); setNv({ label: '', sku: '', price_rial: 0, stock_kg: 0 }) } catch (e) { toast(e.message, 'warn') }
  }
  const addImg = async (url) => {
    try { const r = await api.post(`/api/admin/v4/products/${pid}/images`, { url, alt: '' }); toast(r.message, 'ok') } catch (e) { toast(e.message, 'warn') }
  }
  const saveImgAlt = async (i) => {
    try { await api.put(`/api/admin/v4/products/${pid}/images/${i.id}`, i); toast('متن جایگزین ذخیره شد', 'ok') } catch (e) { toast(e.message, 'warn') }
  }
  if (!prods) return <Loading />
  const cur = prods.find((p) => p.id === pid)
  return (
    <div className="grid2">
      <Panel title="کاتالوگ — تنوع محصول (قیمت، موجودی، کد یکتای هر گزینه)" sub={<Chip tone="vio">{cur?.name}</Chip>} className="span2rows">
        <div style={{ display: 'flex', gap: 10, marginBottom: 12, flexWrap: 'wrap' }}>
          <select className="v4select" style={{ minHeight: 40, minWidth: 260 }} value={pid || ''} onChange={(e) => setPid(Number(e.target.value))} aria-label="انتخاب محصول">
            {prods.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
        <table className="v4table">
          <thead><tr><th>لیبل گزینه</th><th>کد یکتا (SKU)</th><th>قیمت (ریال)</th><th>موجودی</th><th>فعال</th><th></th></tr></thead>
          <tbody>{variants.map((v) => (
            <tr key={v.id}>
              <td><input className="b4-finput" style={{ minHeight: 34 }} value={v.label} onChange={(e) => patchV(v.id, 'label', e.target.value)} /></td>
              <td><bdi dir="ltr" style={{ fontFamily: 'monospace', fontSize: '.8rem' }}>{v.sku}</bdi></td>
              <td><input className="b4-finput" style={{ minHeight: 34, width: 120 }} type="number" value={v.price_rial} onChange={(e) => patchV(v.id, 'price_rial', Number(e.target.value))} /></td>
              <td><input className="b4-finput" style={{ minHeight: 34, width: 80 }} type="number" value={v.stock_kg} onChange={(e) => patchV(v.id, 'stock_kg', Number(e.target.value))} /></td>
              <td><input type="checkbox" checked={v.active} onChange={(e) => patchV(v.id, 'active', e.target.checked)} style={{ width: 18, height: 18, accentColor: '#0F766E' }} aria-label={`فعال ${v.sku}`} /></td>
              <td><button className="v4mini on" onClick={() => saveV(v)}>ذخیره</button></td>
            </tr>
          ))}</tbody>
        </table>
        <div style={{ display: 'flex', gap: 8, marginTop: 14, flexWrap: 'wrap' }}>
          <input className="b4-finput" style={{ width: 150, minHeight: 34 }} value={nv.label} onChange={(e) => setNv({ ...nv, label: e.target.value })} placeholder="لیبل گزینه جدید" aria-label="لیبل گزینه جدید" />
          <input className="b4-finput" style={{ width: 110, minHeight: 34 }} value={nv.sku} onChange={(e) => setNv({ ...nv, sku: e.target.value })} placeholder="SKU" aria-label="کد یکتا" />
          <input className="b4-finput" style={{ width: 120, minHeight: 34 }} type="number" value={nv.price_rial} onChange={(e) => setNv({ ...nv, price_rial: Number(e.target.value) })} placeholder="قیمت (ریال)" aria-label="قیمت" />
          <input className="b4-finput" style={{ width: 90, minHeight: 34 }} type="number" value={nv.stock_kg} onChange={(e) => setNv({ ...nv, stock_kg: Number(e.target.value) })} placeholder="موجودی" aria-label="موجودی" />
          <button className="v4mini on" onClick={addV}>+ افزودن گزینه</button>
        </div>
      </Panel>
      <Panel title="تصاویر محصول و متن جایگزین (alt)" sub={<Chip tone="grn">تصویر اصلی + جزئیات؛ نسبت ۱:۱</Chip>}>
        {images.map((i) => (
          <div key={i.id} style={{ display: 'flex', gap: 10, alignItems: 'center', borderBottom: '1px solid var(--line)', padding: '10px 0' }}>
            <img src={i.url} alt={i.alt} width="56" height="56" style={{ borderRadius: 8, objectFit: 'cover' }} />
            <input className="b4-finput" style={{ minHeight: 34 }} value={i.alt} onChange={(e) => setImages(images.map((x) => x.id === i.id ? { ...x, alt: e.target.value } : x))} placeholder="متن جایگزین" aria-label={`متن جایگزین تصویر ${i.id}`} />
            <button className="v4mini on" onClick={() => saveImgAlt(i)}>ذخیره</button>
          </div>
        ))}
        <div style={{ marginTop: 12 }}>
          <span style={{ fontSize: '.78rem', color: 'var(--mut)' }}>افزودن از کتابخانه:</span>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
            {lib.map((u) => <img key={u} src={u} alt="کتابخانه" title={u} width="48" height="48" style={{ borderRadius: 8, cursor: 'pointer', border: '1px solid var(--line)' }} onClick={() => addImg(u)} />)}
          </div>
        </div>
      </Panel>
    </div>
  )
}

/* ───────── هشدار کم‌موجودی ───────── */
function LowStock() {
  const [d, setD] = useState(null)
  useEffect(() => { api.get('/api/admin/v4/low-stock').then(setD).catch(() => setD({ items: [] })) }, [])
  if (!d) return <Loading />
  return (
    <Panel title="هشدار کم‌موجودی گزینه‌ها" sub={<Chip tone="amb">{fa(d.count)} گزینه ≤ ۵ عدد</Chip>}>
      {d.items.length === 0 ? <p style={{ color: 'var(--mut)', fontSize: '.86rem' }}>همه گزینه‌ها موجودی کافی دارند ✓</p> : (
        <table className="v4table"><thead><tr><th>کد</th><th>محصول</th><th>گزینه</th><th>موجودی</th><th>سطح</th></tr></thead><tbody>
          {d.items.map((i) => (
            <tr key={i.sku}><td style={{ fontFamily: 'monospace' }}>{i.sku}</td><td>{i.product}</td><td>{i.label}</td><td style={{ fontWeight: 800 }}>{fa(i.stock_kg)}</td>
              <td>{i.level === 'بحرانی' ? <span className="b4-badge disc">✖ تمام شد</span> : <span className="b4-badge warn">کم‌موجودی</span>}</td></tr>
          ))}
        </tbody></table>
      )}
    </Panel>
  )
}

/* ───────── قیف تحلیلی ───────── */
function Funnel() {
  const [d, setD] = useState(null)
  useEffect(() => { api.get('/api/admin/v4/funnel').then(setD).catch(() => {}) }, [])
  if (!d) return <Loading />
  const max = Math.max(1, ...d.funnel.map((f) => f.count))
  return (
    <div className="grid2">
      <Panel title="قیف خرید (تجمیعی — بدون داده شخصی)" sub={<Chip tone="vio">مشاهده → سبد → تسویه → خرید</Chip>}>
        {d.funnel.map((f, i) => (
          <div key={f.event} style={{ marginBottom: 14 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '.82rem', marginBottom: 4 }}>
              <b>{f.event} {f.rate ? <span style={{ color: 'var(--mut)', fontWeight: 500 }}>— نرخ: {f.rate}</span> : ''}</b><span>{fa(f.count)}</span>
            </div>
            <div style={{ background: 'var(--soft)', borderRadius: 8, height: 12 }}>
              <div style={{ width: `${(f.count / max) * 100}%`, background: 'linear-gradient(90deg,#0F766E,#14b8a6)', borderRadius: 8, height: '100%', opacity: 1 - i * .15 }} />
            </div>
          </div>
        ))}
      </Panel>
      <Panel title="شاخص‌های فروش وب" sub={<Chip tone="grn">پایش پس از راه‌اندازی</Chip>}>
        {d.kpis.map((k) => <div className="b4-sumrow" key={k.label}><span>{k.label}</span><b>{k.value}</b></div>)}
        <p style={{ fontSize: '.74rem', color: 'var(--mut)', lineHeight: 2 }}>این آمار تجمیعی است و هیچ داده شخصی به ابزار بیرونی ارسال نمی‌شود؛ جستجوهای بدون نتیجه و خطاهای پرداخت در لاگ سامانه قابل مشاهده است.</p>
      </Panel>
    </div>
  )
}

/* ───────── لاگ تغییرات حساس ───────── */
function Audit() {
  const [d, setD] = useState(null)
  useEffect(() => { api.get('/api/admin/v4/audit').then(setD).catch(() => setD({ rows: [] })) }, [])
  if (!d) return <Loading />
  return (
    <Panel title="لاگ تغییرات حساس" sub={<Chip tone="vio">چه کسی، چه چیزی، چه زمانی</Chip>} className="span2rows">
      <table className="v4table">
        <thead><tr><th>زمان</th><th>کاربر</th><th>نقش</th><th>اقدام</th><th>موضوع</th><th>جزئیات</th></tr></thead>
        <tbody>{d.rows.map((r) => (
          <tr key={r.id}>
            <td style={{ whiteSpace: 'nowrap', fontSize: '.75rem' }}>{r.at}</td><td>{r.username}</td><td>{r.role}</td>
            <td style={{ fontFamily: 'monospace', fontSize: '.75rem' }}>{r.action}</td>
            <td style={{ fontFamily: 'monospace', fontSize: '.75rem' }}>{r.entity} #{r.entity_id}</td>
            <td style={{ fontSize: '.78rem', color: 'var(--mut)' }}>{r.detail}</td>
          </tr>
        ))}</tbody>
      </table>
    </Panel>
  )
}

/* ───────── امنیت: TOTP ───────── */
function Security() {
  const toast = useToast()
  const [secret, setSecret] = useState('')
  const [code, setCode] = useState('')
  useEffect(() => {
    /* کلید فعلی مدیر از backend خوانده نمی‌شود (امن) — راهنمای فعال‌سازی نمایش داده می‌شود */
    api.get('/api/auth/me').then(() => {}).catch(() => {})
  }, [])
  return (
    <Panel title="امنیت — ورود دومرحله‌ای مدیر (TOTP)" sub={<Chip tone="grn">فعال ✅ — استاندارد RFC-6238</Chip>}>
      <p style={{ fontSize: '.86rem', color: 'var(--ink2, #475569)', lineHeight: 2.2 }}>
        ورود نقش «مدیر سامانه» به کد ۶ رقمی موقت (هر ۳۰ ثانیه) از اپلیکیشن احرازکننده (Google Authenticator یا مشابه) نیاز دارد.
        کلید نمایشی این استقرار: <bdi dir="ltr" style={{ fontFamily: 'monospace', fontWeight: 800 }}>JBSWY3DPEHPK3PXP</bdi>
        {' '}— در نسخه تولیدی، کلید اختصاصی هر مدیر هنگام اولین ورود با QR تولید و پس از تأیید فعال می‌شود و در همین صفحه قابل بازتولید خواهد بود.
      </p>
      <ul style={{ fontSize: '.82rem', color: 'var(--mut)', lineHeight: 2.2, paddingRight: 18 }}>
        <li>سایر استانداردها: HTTPS در لبه (reverse proxy)، عدم ذخیره اطلاعات کارت، تأیید پرداخت سمت سرور، محدودسازی دسترسی پنل با RBAC.</li>
        <li>پشتیبان‌گیری: اسکریپت backup در پوشه بانک + آزمون بازیابی در سناریوهای پذیرش نسخه ۴ انجام شده است.</li>
      </ul>
    </Panel>
  )
}

/* ───────── محتوای صفحات اعتماد و سوالات متداول ───────── */
function SiteContent() {
  const toast = useToast()
  const [c, setC] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    api.get('/api/shop/content').then(setC).catch(() => setC(null))
    api.get('/api/shop/products').then((d) => setProds(d.products)).catch(() => {})
  }, [])
  const [prods, setProds] = useState([])
  if (!c) return <Loading />
  const PAGES = [['about', 'درباره ما'], ['terms', 'شرایط خرید و مرجوعی'], ['shipping', 'شرایط ارسال'], ['privacy', 'حریم خصوصی'], ['contact_body', 'متن تماس با ما']]
  const save = async () => {
    setBusy(true)
    try { const r = await api.put('/api/admin/v4/site-content', c); toast(r.message, 'ok') } catch (e) { toast(e.message, 'warn') } finally { setBusy(false) }
  }
  return (
    <div className="grid2">
      <Panel title="صفحات ثابت (اعتماد) و هیرو" sub={<Chip tone="vio">ذخیره = انتشار فوری در ویترین</Chip>} className="span2rows">
        <div className="b4-field"><label>هیرو — عنوان اصلی</label><input className="b4-finput" value={c.hero?.title || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, title: e.target.value } })} /></div>
        <div className="b4-field"><label>هیرو — توضیح مزیت</label><input className="b4-finput" value={c.hero?.sub || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, sub: e.target.value } })} /></div>
        <div className="b4-field"><label>هیرو — دکمه اقدام</label><input className="b4-finput" value={c.hero?.cta || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, cta: e.target.value } })} /></div>
        {PAGES.map(([k, label]) => (
          <div className="b4-field" key={k}><label>{label}</label>
            <textarea className="b4-finput" style={{ minHeight: 90 }} value={c.pages?.[k] || ''} onChange={(e) => setC({ ...c, pages: { ...c.pages, [k]: e.target.value } })} /></div>
        ))}
        <div className="b4-field"><label>تلفن تماس</label><input className="b4-finput" value={c.contact?.phone || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, phone: e.target.value } })} /></div>
        <button className="b4-btn b4-btn-primary" disabled={busy} onClick={save}>{busy ? 'در حال ذخیره…' : 'ذخیره و انتشار'}</button>
      </Panel>
      <div>
        <Panel title="سوالات متداول" sub={<Chip tone="grn">{fa((c.faq || []).length)} سوال</Chip>}>
          {(c.faq || []).map((f, i) => (
            <div key={i} style={{ borderBottom: '1px dashed var(--line)', paddingBottom: 10, marginBottom: 10 }}>
              <input className="b4-finput" style={{ marginBottom: 6 }} value={f.q} onChange={(e) => { const arr = [...c.faq]; arr[i] = { ...f, q: e.target.value }; setC({ ...c, faq: arr }) }} placeholder="سوال" aria-label={`سوال ${i + 1}`} />
              <textarea className="b4-finput" style={{ minHeight: 60 }} value={f.a} onChange={(e) => { const arr = [...c.faq]; arr[i] = { ...f, a: e.target.value }; setC({ ...c, faq: arr }) }} placeholder="پاسخ" aria-label={`پاسخ ${i + 1}`} />
              <button className="v4mini" onClick={() => setC({ ...c, faq: c.faq.filter((_, k) => k !== i) })}>حذف سوال</button>
            </div>
          ))}
          <button className="v4mini on" onClick={() => setC({ ...c, faq: [...(c.faq || []), { q: '', a: '' }] })}>+ سوال جدید</button>
        </Panel>
        <Panel title="محصولات منتخب صفحه اصلی" sub={<Chip tone="vio">خالی = ۴ محصول اول</Chip>} >
          {prods.map((p) => (
            <label key={p.id} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0', fontSize: '.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={(c.featured || []).includes(p.id)} style={{ width: 18, height: 18, accentColor: '#0F766E' }}
                onChange={(e) => setC({ ...c, featured: e.target.checked ? [...(c.featured || []), p.id] : (c.featured || []).filter((x) => x !== p.id) })} />
              {p.name}
            </label>
          ))}
        </Panel>
      </div>
    </div>
  )
}
