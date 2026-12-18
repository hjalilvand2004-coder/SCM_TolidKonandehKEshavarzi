/* داشبورد خریدار — فروشگاه، سفارش‌ها، رهگیری، حساب (سبد واقعی از API) */
import { useState } from 'react'
import { api } from '../api.js'
import { useToast, Panel, Chip, Table, Loading, useViewData, fa, faMoney, Lineage, Kpi } from '../components/ui.jsx'

const ORD_TONE = { pending_payment: 'amb', processing: 'pink', shipping: 'sky', delivered: 'grn', return_requested: 'amb' }

export default function BuyerDash({ view }) {
  if (view === 'orders') return <Orders />
  if (view === 'track') return <Track />
  if (view === 'account') return <Account />
  return <Shop />
}

function Shop() {
  const toast = useToast()
  const { data: prods, refresh } = useViewData(() => api.get('/api/buyer/products'))
  const { data: cart, refresh: refreshCart } = useViewData(() => api.get('/api/buyer/cart'))

  const add = async (id, name) => {
    try { const r = await api.post('/api/buyer/cart/items', { product_id: id }); toast(r.message, 'ok'); refreshCart() }
    catch (err) { toast(err.message, 'warn') }
  }
  const checkout = async () => {
    try { const r = await api.post('/api/buyer/cart/checkout'); toast(r.message, 'ok'); refreshCart(); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }

  const total = cart ? cart.items.reduce((s, i) => s + i.price_rial, 0) : 0
  return (
    <>
      <div className="prodhero">
        <span className="htitle">🛍️ ویترین محصولات کشتیار۳۶۰</span>
        <Chip tone="grn">رزرو واقعی از مرجع واحد موجودی</Chip>
        <Chip tone="vio">مهلت رزرو از تنظیمات کانال فروشگاه</Chip>
      </div>
      <div className="prodgrid">
        {(prods?.products || []).map((p) => {
          const stockPct = Math.min(100, Math.round((p.stock_kg / 40) * 100))
          return (
            <div className="prodcard" key={p.id}>
              <div className="pemoji">{p.emoji}</div>
              <h4>{p.name}</h4>
              <span className="grade">{p.grade || 'درجه یک'}</span>
              <div className="price">{faMoney(p.price_rial)} <small>ریال / بسته</small></div>
              <div className="stockbar"><i className={p.low_stock ? 'low' : ''} style={{ width: `${Math.max(stockPct, 6)}%` }} /></div>
              <div className="meta">
                <span className="batchchip">بچ {p.batch_code || '—'}</span>
                <span>{p.low_stock ? '⚠️ موجودی کم' : `✅ ${fa(Number(p.stock_kg.toFixed(1)))} کیلو آزاد`}</span>
              </div>
              <button className="add" disabled={p.low_stock} onClick={() => add(p.id, p.name)}>
                {p.low_stock ? 'موجودی کافی نیست' : '🛒 افزودن به سبد'}
              </button>
            </div>
          )
        })}
        {!prods && <Loading />}
      </div>

      <Panel title="🧺 سبد خرید" sub={<Chip tone="pink">{cart ? `${fa(cart.items.length)} قلم • ${faMoney(total)} ریال` : '…'}</Chip>}>
        {cart ? (
          <Table headers={['قلم', 'بچ', 'قیمت (ریال)', 'مهلت رزرو', '']}
            rows={cart.items.map((i) => (
              <tr key={i.id}><td>{i.product}</td><td>{i.batch_code}</td><td>{faMoney(i.price_rial)}</td><td>{fa(i.hours_left)} ساعت</td>
                <td><button className="okbtn" onClick={checkout}>تسویه</button></td></tr>
            ))} empty="سبد خالی است — از ویترین بالا افزودن کنید" />
        ) : <Loading />}
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>موجودی هرگز بیشتر از قابل فروش واقعی نمایش داده نمی‌شود؛ رزروها در بانک اطلاعاتی ثبت می‌شوند.</p>
      </Panel>
    </>
  )
}

function Orders() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/buyer/orders'))
  const ret = async (code) => {
    try { const r = await api.post(`/api/buyer/orders/${code}/return-request`); toast(r.message, 'info'); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  return (
    <>
      <div className="kpirow">{data.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <Panel title="تاریخچه سفارش‌ها">
        <Table headers={['شماره', 'قلم', 'مبلغ (ریال)', 'وضعیت', '']}
          rows={data.orders.map((o) => (
            <tr key={o.code}><td>{o.code}</td><td>{o.items}</td><td>{faMoney(o.total_rial)}</td>
              <td><Chip tone={ORD_TONE[o.status]}>{o.status_fa}</Chip></td>
              <td>{o.can_return ? <button className="okbtn" onClick={() => ret(o.code)}>درخواست مرجوعی</button> : <span className="no">—</span>}</td></tr>
          ))} />
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>مرجوعی پس از تأیید کیفیت دوباره وارد فروش نمی‌شود (قاعده سمت سرور: فقط سفارش تحویل‌شده).</p>
      </Panel>
    </>
  )
}

function Track() {
  const toast = useToast()
  const [code, setCode] = useState('')
  const [res, setRes] = useState(null)
  const [tried, setTried] = useState(false)
  const go = async (e) => {
    e.preventDefault()
    try {
      const r = await api.get(`/api/buyer/trace/${encodeURIComponent(code)}`)
      setRes(r); toast(`بچ ${r.batch.code} تأیید شد — مسیر کامل از قطعه ${r.nodes[0].b}`, 'ok')
    } catch (err) {
      setRes(null); toast('این کد در سامانه یافت نشد — با کد نمونه B-1405-017 امتحان کنید', 'warn')
    } finally { setTried(true) }
  }
  return (
    <>
      <section className="formpanel gb" style={{ marginBottom: 22 }}>
        <form className="formgrid" style={{ gridTemplateColumns: '1fr auto', alignItems: 'end' }} onSubmit={go}>
          <div className="fgrp"><label>کد بچ</label>
            <input className="inp" value={code} onChange={(e) => setCode(e.target.value)} placeholder="مثلاً B-1405-017" /></div>
          <div style={{ paddingBottom: 1 }}><button className="btn grad sm" onClick={go}>🔍 رهگیری</button></div>
        </form>
      </section>
      {res ? (
        <Panel title={`شناسنامه بچ — ${res.batch.code}`} sub={<Chip tone="grn">اصالت تأیید شد ✅</Chip>}>
          <Lineage nodes={res.nodes} />
          <div style={{ display: 'flex', gap: 8, marginTop: 14, flexWrap: 'wrap' }}>
            {res.chips.map((c, i) => <Chip key={i} tone={['vio', 'sky', 'grn'][i]}>{c}</Chip>)}
          </div>
        </Panel>
      ) : (
        tried && <div className="empty"><span className="em">🔍</span>نتیجه‌ای یافت نشد</div>
      )}
      {!tried && !res && <div className="empty"><span className="em">🔍</span>هنوز کدی وارد نکرده‌اید — کد بچ نمونه را امتحان کنید: <b style={{ color: 'var(--pink2)' }}>B-1405-017</b></div>}
    </>
  )
}

function Account() {
  const { data } = useViewData(() => api.get('/api/buyer/account'))
  if (!data) return <Loading />
  const ST = { active: ['sky', 'فعال'], converted: ['grn', 'به سفارش تبدیل شد'], expired: ['red', 'منقضی — آزاد شد'] }
  return (
    <>
      <div className="sumrow">
        {data.sums.map((s, i) => (
          <div className="sumcard glass" key={i}><b style={{ color: s.tone === 'grn' ? 'var(--grn)' : undefined }}>{s.value}</b><span>{s.label}</span></div>
        ))}
      </div>
      <Panel title="سوابق رزرو" sub={<Chip tone="vio">رزرو مشترک با بازار خرد ✅</Chip>}>
        <Table headers={['مرجع', 'قلم', 'وزن', 'مهلت', 'وضعیت']}
          rows={data.reservations.map((r) => (
            <tr key={r.code}><td>{r.code}</td><td>{r.product}</td><td>{fa(r.qty_kg)} کیلو</td>
              <td>{r.status === 'active' ? `${fa(r.hours_left)} ساعت` : '—'}</td>
              <td><Chip tone={ST[r.status][0]}>{ST[r.status][1]}</Chip></td></tr>
          ))} />
      </Panel>
    </>
  )
}
