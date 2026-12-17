/* کامپوننت‌های مشترک — پنل، KPI، جدول، چیپ، توست، نوارها و اعداد متحرک */
import { createContext, useContext, useEffect, useRef, useState } from 'react'

const FA = '۰۱۲۳۴۵۶۷۸۹'
export const fa = (n) => String(n).replace(/\d/g, (d) => FA[+d])
export const faMoney = (n) => fa(Number(n).toLocaleString('en-US').replace(/,/g, '٬'))

/* ── توست ── */
const ToastCtx = createContext(() => {})
export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = (msg, kind = 'info') => {
    const id = Math.random()
    setItems((xs) => [...xs, { id, msg, kind }])
    setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 3800)
  }
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toastbox">
        {items.map((t) => (
          <div key={t.id} className={`toast ${t.kind}`}>
            <span className="ic">{t.kind === 'ok' ? '✅' : t.kind === 'warn' ? '⚠️' : 'ℹ️'}</span>
            <span>{t.msg}</span>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}
export const useToast = () => useContext(ToastCtx)

/* ── شمارنده متحرک ── */
export function Count({ value, dec = 0 }) {
  const [txt, setTxt] = useState('۰')
  const ref = useRef(null)
  useEffect(() => {
    const target = parseFloat(value)
    if (isNaN(target)) { setTxt(String(value)); return }
    const t0 = performance.now()
    let raf
    const step = (t) => {
      const p = Math.min(1, (t - t0) / 1200), e = 1 - Math.pow(1 - p, 3)
      setTxt(fa((target * e).toFixed(dec)))
      if (p < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [value, dec])
  return <span ref={ref}>{txt}</span>
}

/* ── چیدمان ── */
export function Kpi({ label, value, hint, tone = 'grad', chip, spark, icon, dec }) {
  const toneColor = { grn: 'var(--grn)', amb: 'var(--amb)', sky: 'var(--sky)', pink: 'var(--pink2)' }[tone]
  return (
    <div className={`kcard glass ${tone === 'grad' ? 'gb' : ''}`}>
      {icon && <span className="fic" style={{ background: `var(--grad${icon[0] || 'Vio'})` }}>{icon[1]}</span>}
      <div className="kt">{label}{chip && <span className="chip grn">{chip}</span>}</div>
      <div className="kv" style={{ color: toneColor }}><Count value={value} dec={dec} /></div>
      <div className="kd" style={{ color: 'var(--mut)' }}>{hint}</div>
      {spark && (
        <svg className="spark" viewBox="0 0 100 40" preserveAspectRatio="none">
          <polyline points={spark.map((v, i) => `${(i * 100) / (spark.length - 1)},${36 - (v / Math.max(...spark)) * 30}`).join(' ')} fill="none" stroke="url(#spg)" strokeWidth="2.5" />
          <defs><linearGradient id="spg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#a78bfa" /><stop offset="1" stopColor="#ec4899" /></linearGradient></defs>
        </svg>
      )}
    </div>
  )
}

export function Panel({ title, sub, children, action, className = '', style }) {
  return (
    <section className={`panel glass ${className}`} style={style}>
      {(title || action) && (
        <div className="pt"><h3>{title}</h3>{sub}{action}</div>
      )}
      {children}
    </section>
  )
}

export function Chip({ tone = 'vio', children }) {
  return <span className={`chip ${tone}`}>{children}</span>
}

export function Table({ headers, rows, empty = 'داده‌ای ثبت نشده است' }) {
  if (!rows?.length) return <div className="empty"><span className="em">🗂️</span>{empty}</div>
  return (
    <div className="tblwrap">
      <table className="dt">
        <thead><tr>{headers.map((h, i) => <th key={i}>{h}</th>)}</tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  )
}

export function Hbar({ label, value, max, color = 'var(--grad)', display }) {
  const pct = Math.round((value / (max || Math.max(value, 1))) * 100)
  return (
    <div className="hbar">
      <span className="hl">{label}</span>
      <div className="htrack"><i style={{ width: `${Math.min(100, pct)}%`, background: color }} /></div>
      <span className="hv">{display ?? value}</span>
    </div>
  )
}

export function Stackbar({ label, value, max, color, display }) {
  const pct = Math.round((value / max) * 100)
  return (
    <div className="stackbar">
      <span className="sl">{label}</span>
      <div className="strack"><i style={{ width: `${pct}%`, background: color }} /></div>
      <span className="sv">{display}</span>
    </div>
  )
}

export const BAR_COLORS = {
  grad: 'linear-gradient(180deg,#a78bfa,#ec4899)',
  sky: 'linear-gradient(135deg,#38bdf8,#0284c7)',
  amb: 'linear-gradient(135deg,#fbbf24,#d97706)',
  grn: 'linear-gradient(135deg,#34d399,#059669)',
  pink: 'linear-gradient(135deg,#f472b6,#db2777)',
  vio: 'linear-gradient(135deg,#a78bfa,#7c3aed)',
  teal: 'linear-gradient(135deg,#2dd4bf,#0d9488)',
}

export function BarChart({ data, height = 220 }) {
  const max = Math.max(...data.map((d) => d.value), 1)
  return (
    <div className="chartwrap" style={{ height }}>
      {data.map((d, i) => (
        <div className="cb" key={i}>
          <div className="bar" style={{ height: `${(d.value / max) * 100}%`, animationDelay: `${.08 * i}s` }}>
            <span>{d.tooltip ?? d.value}</span>
          </div>
          <div className="xl">{d.label}</div>
        </div>
      ))}
    </div>
  )
}

export function Donut({ slices, center, sublabel, size = 190 }) {
  const R = 72, C = 2 * Math.PI * R
  let acc = 0
  const grads = ['dg1', 'dg2', 'dg3', 'dg4']
  const stops = [['#f472b6', '#db2777'], ['#a78bfa', '#7c3aed'], ['#38bdf8', '#0284c7'], ['#34d399', '#059669']]
  return (
    <div className="donutbox">
      <svg width={size} height={size} viewBox="0 0 190 190">
        <circle cx="95" cy="95" r={R} fill="none" stroke="rgba(255,255,255,.07)" strokeWidth="20" />
        {slices.map((s, i) => {
          const len = (s.pct / 100) * C
          const off = -(acc / 100) * C
          acc += s.pct
          return (
            <circle key={i} cx="95" cy="95" r={R} fill="none" stroke={`url(#${grads[i]})`} strokeWidth="20"
              strokeDasharray={`${len} ${C}`} strokeDashoffset={off} strokeLinecap="round" transform="rotate(-90 95 95)" />
          )
        })}
        {grads.map((g, i) => (
          <defs key={g}><linearGradient id={g} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor={stops[i][0]} /><stop offset="1" stopColor={stops[i][1]} />
          </linearGradient></defs>
        ))}
        <text x="95" y="90" textAnchor="middle" fill="#eef0ff" fontSize="26" fontWeight="900">{center}</text>
        <text x="95" y="112" textAnchor="middle" fill="#9aa0c3" fontSize="11">{sublabel}</text>
      </svg>
      <div className="legend">
        {slices.map((s, i) => <span key={i}><i style={{ background: BAR_COLORS[['pink', 'vio', 'sky', 'grn'][i]] }} />{s.label} {fa(s.pct)}٪</span>)}
      </div>
    </div>
  )
}

export function LineChart({ data, height = 210 }) {
  const max = Math.max(...data, 1), W = 500, H = 210
  const pts = data.map((v, i) => `${(i * W) / (data.length - 1)},${H - 20 - (v / max) * (H - 50)}`).join(' L ')
  return (
    <svg className="linechart" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" style={{ height }}>
      <defs>
        <linearGradient id="lga" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#a78bfa" stopOpacity=".5" /><stop offset="1" stopColor="#ec4899" stopOpacity=".05" /></linearGradient>
        <linearGradient id="lgl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#a78bfa" /><stop offset="1" stopColor="#ec4899" /></linearGradient>
      </defs>
      <path d={`M${pts} L${W},${H} L0,${H} Z`} fill="url(#lga)" />
      <path className="lcpath" d={`M${pts}`} fill="none" stroke="url(#lgl)" strokeWidth="3.5" strokeLinecap="round" />
    </svg>
  )
}

export function Ring({ pct = 0, label, sub }) {
  const C = 164, dash = Math.round((C * Math.min(100, pct)) / 100)
  return (
    <div className="ringcard glass">
      <svg width="64" height="64" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="26" fill="none" stroke="rgba(255,255,255,.09)" strokeWidth="7" />
        <circle cx="32" cy="32" r="26" fill="none" stroke="url(#rgg)" strokeWidth="7" strokeDasharray={`${dash} ${C}`} strokeLinecap="round" />
        <defs><linearGradient id="rgg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="var(--acc1, #38bdf8)" /><stop offset="1" stopColor="var(--acc2, #0284c7)" /></linearGradient></defs>
      </svg>
      <div><div className="rt">{label}</div><div className="rs">{sub}</div></div>
    </div>
  )
}

export function Lineage({ nodes }) {
  return (
    <div className="lineage">
      {nodes.map((n, i) => (
        <span key={i} style={{ display: 'contents' }}>
          {i > 0 && <span className="larrow">←</span>}
          <div className="lnode" style={i === nodes.length - 1 ? { borderColor: 'rgba(52,211,153,.5)' } : null}>
            <div className="a">{n.a}</div><div className="b">{n.b}</div>
          </div>
        </span>
      ))}
    </div>
  )
}

export function Loading({ label = 'در حال دریافت داده…' }) {
  return <div className="empty"><span className="loading" style={{ display: 'block', margin: '0 auto 12px' }} />{label}</div>
}

export function useViewData(loader, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let alive = true
    loader().then((d) => alive && (setData(d), setError(null))).catch((e) => alive && setError(e.message))
    return () => { alive = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])
  return { data, error, refresh: () => setTick((t) => t + 1) }
}
