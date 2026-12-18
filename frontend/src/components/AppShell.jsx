/* پوسته اپ: سایدبار نقش‌محور + نوار بالا + داشبورد نقش + ویجت فرمان + تم Aurora با ۶ طیف رنگی شب/روز */
import { useEffect, useRef, useState } from 'react'
import { useAuth, ROLES } from '../auth.jsx'
import { useToast } from './ui.jsx'
import { api } from '../api.js'
import AdminDash from '../dashboards/AdminDash.jsx'
import ProducerDash from '../dashboards/ProducerDash.jsx'
import SupervisorDash from '../dashboards/SupervisorDash.jsx'
import WorkerDash from '../dashboards/WorkerDash.jsx'
import AccountantDash from '../dashboards/AccountantDash.jsx'
import BuyerDash from '../dashboards/BuyerDash.jsx'
import StoreOps from '../dashboards/StoreOps.jsx'
import WorkDesk from '../pages/WorkDesk.jsx'
import Ops from '../pages/Ops.jsx'
import Books from '../pages/Books.jsx'
import Analytics from '../pages/Analytics.jsx'
import CommandAgent from './CommandAgent.jsx'

const MENUS = {
  admin:      { views: AdminDash,      items: [['desk', 'میز کار', '🧭'], ['home', 'پنل مدیریت', '🛡️'], ['analytics', 'گزارش تحلیلی', '🔮'], ['ops', 'عملیات و مالی', '⚙️'], ['books', 'دفاتر قانونی', '📚'], ['users', 'کاربران و نقش‌ها', '👥'], ['integ', 'یکپارچه‌سازی', '🔗'], ['logs', 'لاگ رویدادها', '📜'], ['web', 'وب‌سایت (v3)', '🌐'], ['orders', 'سفارش‌های فروشگاه', '🛒'], ['coupons', 'تخفیف و ارسال', '🎟️'], ['catalog', 'کاتالوگ و تنوع', '📦'], ['lowstock', 'کم‌موجودی', '⚠️'], ['funnel', 'قیف خرید', '📈'], ['audit', 'لاگ تغییرات حساس', '🧾'], ['security', 'امنیت', '🔐'], ['site', 'محتوای صفحات v4', '📝']] },
  content:    { views: StoreOps,       items: [['site', 'محتوای وب‌سایت', '🌐'], ['desk', 'میز کار', '🧭']] },
  support:    { views: StoreOps,       items: [['orders', 'سفارش‌ها و تیکت‌ها', '🛒'], ['desk', 'میز کار', '🧭']] },
  producer:   { views: ProducerDash,   items: [['desk', 'میز کار', '🧭'], ['home', 'داشبورد', '📊'], ['analytics', 'گزارش تحلیلی', '🔮'], ['land', 'زمین و تولید', '🗺️'], ['labor', 'کارکرد و دستمزد', '👷'], ['harvest', 'برداشت و بچ', '🍇'], ['ops', 'عملیات و فروش', '⚙️'], ['shop', 'فروشگاه', '🛒'], ['reports', 'گزارش‌ها', '📈']] },
  supervisor: { views: SupervisorDash, items: [['desk', 'میز کار', '🧭'], ['plan', 'برنامه برداشت', '🗓️'], ['teams', 'تیم‌ها و ظرفیت', '🧑‍🌾'], ['approve', 'تأیید کارکرد', '✅'], ['ops', 'انبار و قرارداد', '⚙️'], ['quality', 'کیفیت و سورت', '🏷️']] },
  worker:     { views: WorkerDash,     items: [['desk', 'میز کار من', '🧭'], ['today', 'دستور کار امروز', '📋'], ['log', 'ثبت کارکرد', '✍️'], ['pay', 'دستمزد من', '💰']] },
  accountant: { views: AccountantDash, items: [['desk', 'میز کار', '🧭'], ['periods', 'دوره‌های مالی', '🗓️'], ['books', 'دفاتر قانونی', '📚'], ['ops', 'دفتر و حقوق', '⚙️'], ['analytics', 'گزارش تحلیلی', '🔮'], ['costs', 'بهای تمام‌شده', '🧮'], ['vouchers', 'سندها و تعدیل', '🧾'], ['reports', 'گزارش‌های مالی', '📈']] },
  buyer:      { views: BuyerDash,      items: [['desk', 'میز کار من', '🧭'], ['shop', 'فروشگاه', '🛒'], ['orders', 'سفارش‌های من', '📦'], ['track', 'رهگیری محصول', '🔎'], ['account', 'حساب من', '👤']] },
}

/* طیف‌های رنگی نسخه ۳٫۲ — کلیدها با backend config و styles.css هماهنگ؛ پیش‌نمایش گرادیان برای انتخاب */
const PALETTES = [
  ['aurora', 'شفق قطبی', 'linear-gradient(135deg,#a78bfa,#f472b6)'],
  ['ocean', 'اقیانوس', 'linear-gradient(135deg,#4fc3f7,#818cf8)'],
  ['emerald', 'زمرد', 'linear-gradient(135deg,#4ade80,#a3e635)'],
  ['sunset', 'غروب', 'linear-gradient(135deg,#fb923c,#fbbf24)'],
  ['rose', 'رزگلد', 'linear-gradient(135deg,#f472b6,#fb7185)'],
  ['mono', 'فولادی', 'linear-gradient(135deg,#9fb6cf,#c3d2e3)'],
]

function getTheme() {
  try { return localStorage.getItem('theme') === 'light' ? 'light' : 'dark' } catch { return 'dark' }
}

function getPalette() {
  try { return localStorage.getItem('palette') || 'aurora' } catch { return 'aurora' }
}

export default function AppShell() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const role = user.role
  const R = ROLES[role] || { name: role, icon: '👤' }
  const menu = MENUS[role] || MENUS.buyer
  const [view, setView] = useState(menu.items[0][0])
  const [theme, setTheme] = useState(getTheme())
  const [palette, setPalette] = useState(getPalette())
  const [pickerOpen, setPickerOpen] = useState(false)
  const pickRef = useRef(null)

  useEffect(() => { document.body.dataset.role = role }, [role])
  useEffect(() => {
    document.documentElement.classList.toggle('light-theme', theme === 'light')
    try { localStorage.setItem('theme', theme === 'light' ? 'light' : 'dark') } catch { /* حالت خصوصی */ }
  }, [theme])
  useEffect(() => {
    document.documentElement.dataset.palette = palette
    try { localStorage.setItem('palette', palette) } catch { /* حالت خصوصی */ }
  }, [palette])

  // کاربری که تم شخصی انتخاب نکرده، پیش‌فرض تعیین‌شده مدیر را می‌بیند
  useEffect(() => {
    let chosen = false
    try { chosen = !!localStorage.getItem('keshtyar_theme_chosen') } catch { /* حالت خصوصی */ }
    if (chosen) return
    api.get('/api/meta/theme').then((d) => {
      if (d.mode === 'light' || d.mode === 'dark') setTheme(d.mode)
      if (d.palette && PALETTES.some(([k]) => k === d.palette)) setPalette(d.palette)
    }).catch(() => { /* بدون سرور — پیش‌فرض محلی */ })
  }, [])

  // بستن پنل انتخاب تم با کلیک بیرون آن
  useEffect(() => {
    if (!pickerOpen) return
    const close = (e) => { if (pickRef.current && !pickRef.current.contains(e.target)) setPickerOpen(false) }
    document.addEventListener('click', close)
    return () => document.removeEventListener('click', close)
  }, [pickerOpen])

  const pick = (fn) => (v) => {
    fn(v)
    try { localStorage.setItem('keshtyar_theme_chosen', '1') } catch { /* حالت خصوصی */ }
  }

  const cur = PALETTES.find(([k]) => k === palette) || PALETTES[0]

  return (
    <div className="appshell">
      <aside className="sidebar">
        <span className="logo"><span className="lg">🌾</span><span>کشتیار۳۶۰<small>پنل {R.name}</small></span></span>
        <div className="rolebadge">نقش: {R.name}</div>
        <nav className="smenu">
          {menu.items.map(([v, label, em]) => (
            <button key={v} className={`si ${view === v ? 'on' : ''}`} onClick={() => setView(v)}>
              <span className="em">{em}</span><span className="lbl">{label}</span>
            </button>
          ))}
        </nav>
        <div className="usercard">
          <div className="avatar">{user.name[0]}</div>
          <div><div className="un">{user.name}</div><div className="ur">{R.name}</div></div>
          <button className="out" title="خروج" onClick={() => { logout(); toast('از حساب خارج شدید — می‌توانید با نقش دیگری وارد شوید', 'info') }}>⎋</button>
        </div>
      </aside>

      <main className="appmain">
        <div className="topbar">
          <div className="tbdate glass">🗓️ <span>چهارشنبه ۲۵ آذر ۱۴۰۵</span></div>
          <div className="spacer" />
          <div className="searchbox glass"><span className="em">🔍</span><input placeholder="جستجوی قطعه، بچ، سفارش یا کارگر…" /></div>
          <div className="themewrap" ref={pickRef}>
            <button className="theme-toggle" title="تم و طیف رنگی" onClick={() => setPickerOpen(o => !o)}>
              {theme === 'light' ? '☀️ روز' : '🌙 شب'}
              <span style={{ width: 11, height: 11, borderRadius: '50%', display: 'inline-block', background: cur[2], boxShadow: '0 0 0 2px rgba(255,255,255,.3)' }} />
            </button>
            <div className={`themepop ${pickerOpen ? 'open' : ''}`}>
              <h5>حالت نمایش</h5>
              <div className="segmode">
                <button className={theme === 'dark' ? 'on' : ''} onClick={() => pick(setTheme)('dark')}>🌙 شب</button>
                <button className={theme === 'light' ? 'on' : ''} onClick={() => pick(setTheme)('light')}>☀️ روز</button>
              </div>
              <h5>طیف رنگی</h5>
              <div className="palgrid">
                {PALETTES.map(([k, name, grad]) => (
                  <button key={k} className={palette === k ? 'on' : ''} onClick={() => pick(setPalette)(k)} title={name}>
                    <span className="sw" style={{ background: grad }} />
                    <span className="pn">{name}</span>
                    {palette === k && <span className="tick">✓</span>}
                  </button>
                ))}
              </div>
            </div>
          </div>
          <button className="bell glass" onClick={() => toast('۲ اعلان جدید: هشدار کمبود کود، سفارش بازار خرد', 'info')}>🔔<i className="bdot" /></button>
          {role === 'buyer' && <button className="cartbtn glass" onClick={() => setView('shop')}>🛒<span className="cartn">{view === 'shop' ? '' : ''}</span></button>}
        </div>
        <div className="vtitle">
          <div><h2>{menu.items.find(([v]) => v === view)?.[1]}</h2><p>{R.name} • {user.name}</p></div>
          <span className="greetchip">{R.icon} نقش {ROLES[role]?.name}</span>
        </div>
        <Dash view={view} role={role} Views={menu.views} />
      </main>
      <CommandAgent />
    </div>
  )
}

function Dash({ view, role, Views }) {
  if (view === 'desk') return <WorkDesk role={role} />
  if (view === 'ops') return <Ops role={role} />
  if (view === 'books') return <Books />
  if (view === 'analytics') return <Analytics />
  return <Views view={view} role={role} />
}
