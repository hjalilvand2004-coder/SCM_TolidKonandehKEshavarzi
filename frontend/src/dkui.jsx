/* اجزای مشترک طراحی دیجی‌کالایی — کارت محصول، قیمت، تایمر شگفت‌انگیز، لوگو */
import { useEffect, useState } from 'react'
import { toman } from './shopcart.js'

export const CATG = {
  انار: 'linear-gradient(145deg,#ffe1e1,#fff5f5)', انگور: 'linear-gradient(145deg,#e9dcff,#f8f4ff)',
  زعفران: 'linear-gradient(145deg,#ffe9bd,#fff9ee)', خرما: 'linear-gradient(145deg,#f3dfc2,#fdf5ea)',
  کشمش: 'linear-gradient(145deg,#e2d8f5,#f5f1fd)', آبمیوه: 'linear-gradient(145deg,#ffdbdb,#fff1f1)',
  خشکبار: 'linear-gradient(145deg,#efe0c8,#faf4e9)', سایر: 'linear-gradient(145deg,#e5eaf0,#f6f8fa)',
}
export const GEMOJI = { انار: '🍎', انگور: '🍇', زعفران: '🌸', خرما: '🌴', کشمش: '🫐', آبمیوه: '🧃', خشکبار: '🥜', سایر: '🧺' }

/* شماره فارسی */
export const fa = (n) => Number(n).toLocaleString('fa-IR')

/* کارت محصول دیجی‌کالایی — تخفیف، قیمت خط‌خورده، ستاره درجه، دکمه سریع سبد */
export function DkCard({ p, onOpen, onAdd }) {
  const disc = p.discount_pct > 0
  return (
    <div className="dk-pcard" onClick={() => onOpen(p)}>
      {disc && <span className="dk-badge" style={{ position: 'absolute', top: 10, right: 10, zIndex: 2 }}>{fa(p.discount_pct)}٪</span>}
      {p.low_stock && p.stock_kg > 0 && <span className="dk-low">آخرین موجودی</span>}
      <div className="dk-tile" style={{ background: CATG[p.category] || CATG['سایر'] }}>
        <span className="dk-em">{p.emoji}</span>
        {p.stock_kg <= 0 && <span className="dk-out">ناموجود</span>}
      </div>
      <h4>{p.name}</h4>
      <div className="dk-meta">
        <span className="dk-grade">⭐ درجه {p.grade}</span>
        {p.batch_code && <code className="dk-bcc">{p.batch_code}</code>}
      </div>
      <div className="dk-prices">
        <span className="dk-prices-r">
          {disc && <div className="dk-old">{toman(p.price_rial)}</div>}
          <div className={`dk-new ${disc ? 'disc' : ''}`}>{toman(disc ? p.final_rial : p.price_rial)}</div>
        </span>
      </div>
      <button className="dk-quick" onClick={(e) => { e.stopPropagation(); onAdd(p) }} disabled={p.stock_kg <= 0} aria-label="افزودن سریع به سبد">+</button>
    </div>
  )
}

/* تایمر شمارشی شگفت‌انگیز — تا پایان روز، بدون داده جعلی */
export function useCountdown() {
  const [t, setT] = useState('--:--:--')
  useEffect(() => {
    const tick = () => {
      const now = new Date()
      const end = new Date(now); end.setHours(23, 59, 59, 999)
      const s = Math.max(0, Math.floor((end - now) / 1000))
      const pad = (x) => String(x).padStart(2, '0')
      setT(`${pad(Math.floor(s / 3600))}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`)
    }
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [])
  return t
}

/* لوگو — نام + لبخند قرمز دیجی‌کالایی */
export function DkLogo({ onClick }) {
  return (
    <div className="dk-logo" onClick={onClick}>
      <svg className="dk-smile" viewBox="0 0 44 24" aria-hidden="true">
        <path d="M2 4 C2 16, 12 22, 22 22 C32 22, 42 16, 42 4 C38 12, 31 16, 22 16 C13 16, 6 12, 2 4 Z" fill="#ef4056" />
      </svg>
      <span className="dk-word">کشتیارکالا</span>
    </div>
  )
}
