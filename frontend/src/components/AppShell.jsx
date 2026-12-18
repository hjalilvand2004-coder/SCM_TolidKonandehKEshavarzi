/* پوسته اپ: سایدبار نقش‌محور + نوار بالا + داشبورد نقش + ویجت فرمان + تم Aurora شب/روز */
import { useEffect, useState } from 'react'
import { useAuth, ROLES } from '../auth.jsx'
import { useToast } from './ui.jsx'
import AdminDash from '../dashboards/AdminDash.jsx'
import ProducerDash from '../dashboards/ProducerDash.jsx'
import SupervisorDash from '../dashboards/SupervisorDash.jsx'
import WorkerDash from '../dashboards/WorkerDash.jsx'
import AccountantDash from '../dashboards/AccountantDash.jsx'
import BuyerDash from '../dashboards/BuyerDash.jsx'
import WorkDesk from '../pages/WorkDesk.jsx'
import Ops from '../pages/Ops.jsx'
import Books from '../pages/Books.jsx'
import Analytics from '../pages/Analytics.jsx'
import CommandAgent from './CommandAgent.jsx'

const MENUS = {
  admin:      { views: AdminDash,      items: [['desk', 'میز کار', '🧭'], ['home', 'پنل مدیریت', '🛡️'], ['analytics', 'گزارش تحلیلی', '🔮'], ['ops', 'عملیات و مالی', '⚙️'], ['books', 'دفاتر قانونی', '📚'], ['users', 'کاربران و نقش‌ها', '👥'], ['integ', 'یکپارچه‌سازی', '🔗'], ['logs', 'لاگ رویدادها', '📜']] },
  producer:   { views: ProducerDash,   items: [['desk', 'میز کار', '🧭'], ['home', 'داشبورد', '📊'], ['analytics', 'گزارش تحلیلی', '🔮'], ['land', 'زمین و تولید', '🗺️'], ['labor', 'کارکرد و دستمزد', '👷'], ['harvest', 'برداشت و بچ', '🍇'], ['ops', 'عملیات و فروش', '⚙️'], ['shop', 'فروشگاه', '🛒'], ['reports', 'گزارش‌ها', '📈']] },
  supervisor: { views: SupervisorDash, items: [['desk', 'میز کار', '🧭'], ['plan', 'برنامه برداشت', '🗓️'], ['teams', 'تیم‌ها و ظرفیت', '🧑‍🌾'], ['approve', 'تأیید کارکرد', '✅'], ['ops', 'انبار و قرارداد', '⚙️'], ['quality', 'کیفیت و سورت', '🏷️']] },
  worker:     { views: WorkerDash,     items: [['desk', 'میز کار من', '🧭'], ['today', 'دستور کار امروز', '📋'], ['log', 'ثبت کارکرد', '✍️'], ['pay', 'دستمزد من', '💰']] },
  accountant: { views: AccountantDash, items: [['desk', 'میز کار', '🧭'], ['periods', 'دوره‌های مالی', '🗓️'], ['books', 'دفاتر قانونی', '📚'], ['ops', 'دفتر و حقوق', '⚙️'], ['analytics', 'گزارش تحلیلی', '🔮'], ['costs', 'بهای تمام‌شده', '🧮'], ['vouchers', 'سندها و تعدیل', '🧾'], ['reports', 'گزارش‌های مالی', '📈']] },
  buyer:      { views: BuyerDash,      items: [['desk', 'میز کار من', '🧭'], ['shop', 'فروشگاه', '🛒'], ['orders', 'سفارش‌های من', '📦'], ['track', 'رهگیری محصول', '🔎'], ['account', 'حساب من', '👤']] },
}

function getTheme() {
  try { return localStorage.getItem('theme') === 'light' ? 'light' : 'dark' } catch { return 'dark' }
}

export default function AppShell() {
  const { user, logout } = useAuth()
  const toast = useToast()
  const role = user.role
  const R = ROLES[role] || { name: role, icon: '👤' }
  const menu = MENUS[role] || MENUS.buyer
  const [view, setView] = useState(menu.items[0][0])
  const [theme, setTheme] = useState(getTheme())

  useEffect(() => { document.body.dataset.role = role }, [role])
  useEffect(() => {
    document.documentElement.classList.toggle('light-theme', theme === 'light')
    try { localStorage.setItem('theme', theme === 'light' ? 'light' : 'dark') } catch { /* حالت خصوصی */ }
  }, [theme])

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
          <button className="theme-toggle" title="تم شب/روز" onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}>
            {theme === 'light' ? '☀️ روز' : '🌙 شب'}
          </button>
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
