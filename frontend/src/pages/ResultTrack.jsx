/* نتیجه پرداخت (موفق/ناموفق/در انتظار) با شماره سفارش و گام بعدی + پیگیری سفارش با احراز مالکیت (کد + تلفن) و ثبت درخواست مرجوعی/پشتیبانی */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { toman, fa, setSEO, session } from '../lib/cart4.js'
import { Header, Footer, Loading, event } from '../lib/ui4.jsx'

/* ───── نتیجه پرداخت — سه حالت جدا با گام بعدی روشن ───── */
export function Result() {
  let saved = null
  try { saved = JSON.parse(sessionStorage.getItem('v4_result') || 'null') } catch { /* حالت خصوصی */ }
  const order = saved?.order
  const phone = saved?.form?.phone || ''
  const [reg, setReg] = useState(false)

  useEffect(() => { setSEO('نتیجه سفارش | فروشگاه کشتیار', '', '/order/result') }, [])
  useEffect(() => { if (order?.created) event('purchase', null) }, [])  // eslint-disable-line

  if (!order) return (
    <div className="sf-root"><Header simple />
      <div className="sf-wrap"><div className="b4-state" style={{ paddingTop: 60 }}>
        <span className="em">🧾</span><h3>اطلاعات نتیجه یافت نشد</h3>
        <p>اگر سفارش ثبت شده، با کد سفارش و تلفن از صفحه پیگیری قابل مشاهده است.</p>
        <button className="b4-btn b4-btn-primary" onClick={() => navigate('/track')}>پیگیری سفارش</button>
      </div></div>
    </div>
  )

  const failed = !!order.error
  return (
    <div className="sf-root"><Header simple />
      <div className="sf-wrap">
        <div className="b4-panel" style={{ maxWidth: 640, margin: '24px auto' }}>
          {failed ? (
            <div className="b4-state">
              <span className="em">⚠️</span>
              <h3>پرداخت ناموفق بود</h3>
              <p>{order.message || order.error}<br />سفارش شما ثبت نشد و وجهی کسر نشده است. می‌توانید دوباره تلاش کنید — اطلاعات فرم شما از بین نرفته است.</p>
              <div style={{ display: 'flex', gap: 12, justifyContent: 'center', flexWrap: 'wrap' }}>
                <button className="b4-btn b4-btn-primary" onClick={() => navigate('/checkout')}>تلاش مجدد پرداخت</button>
                <button className="b4-btn b4-btn-quiet" onClick={() => navigate('/cart')}>بازگشت به سبد</button>
              </div>
            </div>
          ) : (
            <div className="b4-state">
              <span className="em">✅</span>
              <h3>پرداخت با موفقیت انجام شد</h3>
              <p>{order.message}</p>
              <div style={{ background: 'var(--b-soft)', borderRadius: 12, padding: 16, margin: '8px 0 16px', textAlign: 'right' }}>
                <div className="b4-sumrow"><span>شماره سفارش</span><b style={{ fontFamily: 'monospace' }}>{order.order_code}</b></div>
                <div className="b4-sumrow"><span>مبلغ پرداختی</span><b>{toman(order.total_rial)}</b></div>
                {order.discount_rial > 0 && <div className="b4-sumrow" style={{ color: 'var(--b-danger)' }}><span>تخفیف</span><span>− {toman(order.discount_rial)}</span></div>}
                <div className="b4-sumrow"><span>هزینه ارسال</span><span>{order.shipping_cost_rial === 0 ? 'رایگان' : toman(order.shipping_cost_rial)}</span></div>
              </div>
              <div className="b4-okbox" style={{ textAlign: 'right', justifyContent: 'flex-start' }}>
                <span aria-hidden="true">📌</span>
                گام بعدی: شماره سفارش را نگه دارید. با «پیگیری سفارش» و همین شماره موبایل، وضعیت آماده‌سازی و ارسال را بدون تماس با پشتیبانی می‌بینید.
              </div>
              <div style={{ display: 'flex', gap: 12, justifyContent: 'center', flexWrap: 'wrap', marginTop: 8 }}>
                <button className="b4-btn b4-btn-primary" onClick={() => navigate(`/track?code=${order.order_code}${phone ? `&phone=${encodeURIComponent(phone)}` : ''}`)}>پیگیری این سفارش</button>
                <button className="b4-btn b4-btn-quiet" onClick={() => navigate('/shop')}>ادامه خرید</button>
              </div>
              {!reg && (
                <p style={{ fontSize: '.78rem', color: 'var(--b-ink2)', marginTop: 16 }}>
                  {order.created === false ? 'این سفارش پیش‌تر با همین درخواست ثبت شده بود — سفارش تکراری ساخته نشد.' : ''}
                </p>
              )}
            </div>
          )}
        </div>
      </div>
      <Footer content={{}} />
    </div>
  )
}

/* ───── پیگیری سفارش — مالکیت با کد سفارش + تلفن احراز می‌شود ───── */
export function Track() {
  const params = new URLSearchParams(window.location.search)
  const [code, setCode] = useState(params.get('code') || '')
  const [phone, setPhone] = useState(params.get('phone') || '')
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [ticket, setTicket] = useState(null)  // {kind, msg}

  useEffect(() => { setSEO('پیگیری سفارش | فروشگاه کشتیار', 'وضعیت سفارش خود را با کد سفارش و شماره موبایل ببینید — بدون تماس با پشتیبانی', '/track') }, [])

  const go = async (e) => {
    e?.preventDefault()
    setErr(''); setRes(null); setBusy(true)
    try {
      const r = await api.get(`/api/shop/track/${encodeURIComponent(code.trim().toUpperCase())}?phone=${encodeURIComponent(phone.trim())}`)
      setRes(r)
    } catch (ex) { setErr(ex.message || 'پیگیری ناموفق بود') } finally { setBusy(false) }
  }

  const sendTicket = async (kind) => {
    setTicket(null)
    try {
      const r = await api.post('/api/shop/tickets', {
        order_code: res.code, phone: phone.trim(), kind,
        message: kind === 'return' ? 'درخواست مرجوعی از صفحه پیگیری — مغایرت کیفیت' : 'درخواست پشتیبانی از صفحه پیگیری',
      })
      setTicket({ ok: true, msg: r.message })
    } catch (ex) { setTicket({ ok: false, msg: ex.message }) }
  }

  return (
    <div className="sf-root">
      <Header simple />
      <div className="sf-wrap" style={{ maxWidth: 720, margin: '0 auto' }}>
        <nav className="b4-crumb"><button onClick={() => navigate('/')}>خانه</button> / <span>پیگیری سفارش</span></nav>
        <div className="b4-panel">
          <h2>📦 پیگیری سفارش</h2>
          <p style={{ color: 'var(--b-ink2)', fontSize: '.85rem', lineHeight: 2 }}>کد سفارش و شماره موبایلی که هنگام خرید ثبت کرده‌اید را وارد کنید؛ وضعیت را بدون تماس با پشتیبانی می‌بینید.</p>
          <form onSubmit={go}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: 0 }}>
              <div className="b4-field">
                <label htmlFor="tcode">کد سفارش</label>
                <input id="tcode" value={code} onChange={(e) => setCode(e.target.value)} placeholder="SO2-۲۰۱ یا SO2-201" dir="auto" />
              </div>
              <div className="b4-field">
                <label htmlFor="tphone">شماره موبایل ثبت‌شده</label>
                <input id="tphone" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="۰۹۱۲۳۴۵۶۷۸۹" />
              </div>
            </div>
            <button className={`b4-btn b4-btn-primary ${busy ? 'loading' : ''}`} style={{ width: '100%' }} disabled={busy || !code.trim()} onClick={go}>
              {busy ? 'در حال جستجو…' : 'مشاهده وضعیت سفارش'}
            </button>
          </form>
          {err && <div className="b4-errbox" role="alert" style={{ marginTop: 12 }}><span aria-hidden="true">⚠️</span><div>{err}<br />کد و شماره را با هم بررسی کنید؛ هر دو باید از همان سفارش باشند.</div></div>}
          {ticket && <div className={ticket.ok ? 'b4-okbox' : 'b4-errbox'} role="status" style={{ marginTop: 12 }}>{ticket.ok ? '✓ ' : '⚠️ '}{ticket.msg}</div>}
        </div>

        {busy && <Loading />}
        {res && (
          <div className="b4-panel" style={{ marginTop: 16 }}>
            <div className="b4-oitem" style={{ border: 'none', padding: 0 }}>
              <div className="oh">
                <span className="ocode">{res.code}</span>
                <span className={`b4-badge`} style={{
                  background: res.status === 'delivered' ? 'var(--b-ok-soft)' : res.status === 'cancelled' ? 'var(--b-danger-soft)' : 'var(--b-warn-soft)',
                  color: res.status === 'delivered' ? 'var(--b-ok)' : res.status === 'cancelled' ? '#991b1b' : 'var(--b-warn)',
                }}>وضعیت: {res.status_fa}</span>
              </div>
              <div className="oitems">
                {res.items.map((i, k) => <div key={k}>{i.name} × {fa(i.qty)} — {toman(i.line_total_rial)}</div>)}
                <div style={{ marginTop: 8 }}>
                  <span style={{ color: 'var(--b-ink2)' }}>جمع کالاها {toman(res.subtotal_rial)}</span>
                  {res.discount_rial > 0 && <> · <span style={{ color: 'var(--b-danger)' }}>تخفیف − {toman(res.discount_rial)}</span></>}
                  · <span>ارسال {res.shipping_cost_rial === 0 ? 'رایگان' : toman(res.shipping_cost_rial)}</span>
                  · <b>{toman(res.total_rial)}</b>
                </div>
                <div style={{ marginTop: 4, color: 'var(--b-ink2)' }}>
                  {res.shipping_name}{res.tracking_code ? <> · کد رهگیری پستی: <bdi dir="ltr" style={{ fontWeight: 800 }}>{res.tracking_code}</bdi></> : ''}
                  {res.city ? <> · {res.city}</> : ''}
                </div>
              </div>
            </div>
            <div className="b4-steps-v" aria-label="مراحل سفارش">
              {res.steps.map((s, i) => (
                <div className={`srow ${s.mark === 'done' ? 'done' : s.mark === 'warn' ? 'warn' : s.mark === 'current' ? 'done' : 'todo'}`} key={i}>
                  <span className="dot" aria-hidden="true">{s.mark === 'warn' ? '!' : s.done ? '✓' : i + 1}</span>
                  <span className="sname">{s.name}</span>
                </div>
              ))}
            </div>
            {res.tracking_code && (
              <div className="b4-okbox"><span aria-hidden="true">🚚</span> سفارش ارسال شده است — با کد رهگیری بالا از سایت پست قابل ردیابی است.</div>
            )}
            {res.status === 'delivered' && (
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 8 }}>
                <button className="b4-btn b4-btn-ghost" onClick={() => sendTicket('return')}>درخواست مرجوعی (۷ روز)</button>
                <button className="b4-btn b4-btn-quiet" onClick={() => sendTicket('support')}>درخواست پشتیبانی</button>
              </div>
            )}
            {res.status !== 'delivered' && res.status !== 'cancelled' && (
              <button className="b4-btn b4-btn-quiet" style={{ marginTop: 8 }} onClick={() => sendTicket('support')}>سوال یا مشکل در این سفارش</button>
            )}
          </div>
        )}
      </div>
      <Footer content={{}} />
    </div>
  )
}
