/* ویجت چت شناور دستیار هوشمند کشتیار — پاسخ از /api/shop/assistant (داده واقعی سایت)،
   تاریخچه گفت‌وگو در حافظه مرورگر، کارت محصول قابل کلیک، کارت وضعیت سفارش، پیشنهادهای پویا */
import { useEffect, useRef, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'

const WELCOME = { who: 'bot', text: 'سلام! 🌾 من دستیار کشتیار هستم.\nدرباره قیمت‌ها، ارسال، مرجوعی، کد بچ یا پیگیری سفارش هرچه بپرسید — یا یکی از پیشنهادها را بزنید.' }
const DEFAULT_CHIPS = ['قیمت محصولات', 'هزینه ارسال', 'شرایط مرجوعی', 'پیگیری سفارش', 'ساعت کاری و تماس']
const faToman = (rial) => `${(Number(rial || 0) / 10).toLocaleString('fa-IR')} تومان`

export default function ChatWidget() {
  const [open, setOpen] = useState(false)
  const [msgs, setMsgs] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem('kst-chat') || '')
      return Array.isArray(saved) && saved.length ? saved : [WELCOME]
    } catch { return [WELCOME] }
  })
  const [chips, setChips] = useState(DEFAULT_CHIPS)
  const [busy, setBusy] = useState(false)
  const [val, setVal] = useState('')
  const boxRef = useRef(null)

  useEffect(() => { try { localStorage.setItem('kst-chat', JSON.stringify(msgs.slice(-40))) } catch { /* حافظه پر است */ } }, [msgs])
  useEffect(() => { if (open && boxRef.current) boxRef.current.scrollTop = boxRef.current.scrollHeight }, [open, msgs, busy])

  const ask = async (text) => {
    const t = (text || val).trim()
    if (!t || busy) return
    setVal('')
    setMsgs((m) => [...m, { who: 'me', text: t }])
    setBusy(true)
    try {
      const d = await api.post('/api/shop/assistant', { message: t })
      setMsgs((m) => [...m, { who: 'bot', text: d.reply || 'پاسخی نیامد؛ دوباره تلاش کنید.' }])
      if (d.chips?.length) setChips(d.chips)
      if (d.products?.length) setMsgs((m) => [...m, { who: 'bot', products: d.products }])
      if (d.order) setMsgs((m) => [...m, { who: 'bot', order: d.order }])
    } catch {
      setMsgs((m) => [...m, { who: 'bot', text: 'ارتباط با سرور برقرار نشد — اتصال اینترنت را ببینید و دوباره بفرستید.' }])
    } finally { setBusy(false) }
  }

  return (
    <div className="kst-chat">
      {open && (
        <div className="kst-chatpanel" role="dialog" aria-label="دستیار هوشمند کشتیار">
          <div className="kst-chathead">
            <span className="t">🌾 دستیار کشتیار</span>
            <span className="s">پاسخ از داده واقعی فروشگاه</span>
            <button className="x" onClick={() => setOpen(false)} aria-label="بستن گفت‌وگو">✕</button>
          </div>
          <div className="kst-chatbox" ref={boxRef}>
            {msgs.map((m, i) => (
              <div key={i} className={'kst-msg ' + (m.who === 'me' ? 'me' : 'bot')}>
                {m.text && <div className="kst-bubble">{m.text}</div>}
                {(m.products || []).map((p) => (
                  <button key={p.id} className="kst-prod" onClick={() => { setOpen(false); navigate(`/shop/product/${p.id}`) }}>
                    {p.img && <img src={p.img} alt={p.name} loading="lazy" />}
                    <span className="kst-pname">{p.name}</span>
                    <span className="kst-price">از {faToman(p.price_rial)}</span>
                  </button>
                ))}
                {m.order && (
                  <div className="kst-order">
                    <b>سفارش {m.order.code}</b>
                    <span>وضعیت: {m.order.status_fa}</span>
                    {m.order.tracking_code ? <span>کد رهگیری: {m.order.tracking_code}</span> : null}
                    <span>مبلغ: {faToman(m.order.total_rial)}</span>
                  </div>
                )}
              </div>
            ))}
            {busy && (
              <div className="kst-msg bot"><div className="kst-bubble typing" aria-label="در حال نوشتن پاسخ"><i /><i /><i /></div></div>
            )}
          </div>
          <div className="kst-chips">
            {chips.map((c) => <button key={c} onClick={() => ask(c)} disabled={busy}>{c}</button>)}
          </div>
          <form className="kst-chatform" onSubmit={(e) => { e.preventDefault(); ask() }}>
            <input value={val} onChange={(e) => setVal(e.target.value)} placeholder="پرسش خود را بنویسید…"
              aria-label="متن پرسش" maxLength={300} />
            <button type="submit" disabled={busy || !val.trim()} aria-label="ارسال پرسش">➤</button>
          </form>
        </div>
      )}
      <button className="kst-chatfab" onClick={() => setOpen((o) => !o)} aria-label={open ? 'بستن دستیار' : 'گفت‌وگو با دستیار هوشمند'}>
        {open ? '✕' : '💬'}
      </button>
    </div>
  )
}
