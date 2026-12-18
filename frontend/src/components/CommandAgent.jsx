/* ویجت فرمان هوشمند — از کاربر فرمان می‌گیرد و در سامانه اقدام می‌کند.
   الگو بر اساس پیوست widget (1).js: FAB شناور + پنل گفتگو + چیپ‌های سریع + تأیید اقدام.
   تم: توکن‌های Aurora (شب/روز). اجرای اقدام فقط با تأیید کاربر + ممیزی سمت سرور. */
import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'

export default function CommandAgent() {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const [msgs, setMsgs] = useState([])
  const [chips, setChips] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [unread, setUnread] = useState(0)
  const msgsEl = useRef(null)

  useEffect(() => {
    if (!user) return
    api.get('/api/commands/chips').then((d) => setChips(d.chips || [])).catch(() => {})
    setMsgs([{ role: 'agent', text: `سلام ${user.name.split(' ')[0]}! من دستیار فرمان کشتیار۳۶۰ هستم. فرمان بدهید — مثلاً «دستور کار برداشت برای قطعه A3 با ۶ نفر» — و برای هر اقدام، قبل از اجرا تأیید شما لازم است.` }])
  }, [user])

  useEffect(() => {
    if (msgsEl.current) msgsEl.current.scrollTop = msgsEl.current.scrollHeight
  }, [msgs, open])

  const push = (role, extra) => {
    setMsgs((m) => [...m, { role, ...extra }])
    if (role === 'agent' && !open) setUnread((u) => u + 1)
  }

  const run = async (cmdText) => {
    if (!cmdText || busy) return
    setBusy(true)
    push('user', { text: cmdText })
    setText('')
    push('agent', { text: 'در حال بررسی وضعیت شماست…', typing: true })
    try {
      const res = await api.post('/api/commands/parse', { text: cmdText })
      setMsgs((m) => m.slice(0, -1))  // حذف typing
      const a = res.action
      push('agent', {
        text: res.reply + (res.citations?.length ? `\n📎 ${res.citations.join(' • ')}` : ''),
        action: a || null,
        execDone: res.executed || false,
      })
    } catch (e) {
      setMsgs((m) => m.slice(0, -1))
      push('agent', { text: `⚠ پردازش فرمان ناموفق بود (${e.message}). دوباره تلاش کنید.` })
    }
    setBusy(false)
  }

  const execute = async (action, msgIdx) => {
    setBusy(true)
    try {
      const r = await api.post('/api/commands/execute', { action })
      setMsgs((m) => m.map((mm, i) => i === msgIdx ? { ...mm, text: `${r.ok ? '✅' : '⚠️'} ${r.message}`, action: null } : mm))
    } catch (e) {
      setMsgs((m) => m.map((mm, i) => i === msgIdx ? { ...mm, text: `⚠️ ${e.message}`, action: null } : mm))
    }
    setBusy(false)
  }

  const toggle = (v) => {
    setOpen(v)
    if (v) setUnread(0)
  }

  return (
    <>
      <button className="cmd-fab" aria-label="ویجت فرمان هوشمند" onClick={() => toggle(!open)}>
        🧭<span className="cmd-badge" style={{ display: unread ? 'grid' : 'none' }}>{unread > 9 ? '۹+' : unread}</span>
      </button>
      <div className={`cmd-panel ${open ? 'open' : ''}`}>
        <div className="cmd-head">
          <div className="clogo">🧭</div>
          <div><b>دستیار فرمان کشتیار۳۶۰</b><small>فرمان بدهید — سامانه با تأیید شما اقدام می‌کند</small></div>
          <button className="cmd-close" onClick={() => toggle(false)}>✕</button>
        </div>
        <div className="cmd-msgs" ref={msgsEl}>
          {msgs.map((m, i) => (
            <div className={`cmd-msg ${m.role}`} key={i}>
              <div className="cmd-av">{m.role === 'user' ? '👤' : '🤖'}</div>
              <div className="cmd-bubble">
                {m.text}
                {m.action && (
                  <div className="cmd-confirm">
                    <span className={`risk ${m.action.risk}`}>{m.action.risk === 'high' ? 'اقدام حساس' : 'اقدام کم‌ریسک'}</span>
                    <div className="ct">{m.action.confirm_text}</div>
                    <div className="row">
                      <button className="go" disabled={busy} onClick={() => execute(m.action, i)}>تأیید و اجرا</button>
                      <button className="no" onClick={() => setMsgs((mm) => mm.map((x, j) => j === i ? { ...x, text: 'انصراف داده شد — اقدامی انجام نشد.', action: null } : x))}>انصراف</button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
        <div className="cmd-chips">
          {chips.map((c, i) => <button className="cmd-chip" key={i} onClick={() => run(c)}>{c}</button>)}
        </div>
        <div className="cmd-composer">
          <input value={text} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && run(text)}
            placeholder="فرمان خود را بنویسید…" aria-label="فرمان" />
          <button className="cmd-send" disabled={busy} onClick={() => run(text)}>فرمان</button>
        </div>
      </div>
    </>
  )
}
