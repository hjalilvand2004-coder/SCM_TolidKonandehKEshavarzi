import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './fonts.css'
import './styles.css'
import { AuthProvider, useAuth } from './auth.jsx'
import { ToastProvider } from './components/ui.jsx'
import Storefront from './pages/Storefront.jsx'
import Shop from './pages/Shop.jsx'
import Login from './pages/Login.jsx'
import AppShell from './components/AppShell.jsx'
import { navigate } from './router.js'

function usePath() {
  const [path, setPath] = useState(window.location.pathname)
  useEffect(() => {
    const on = () => setPath(window.location.pathname)
    window.addEventListener('popstate', on)
    return () => window.removeEventListener('popstate', on)
  }, [])
  return path
}

function Root() {
  const { user, booting } = useAuth()
  const path = usePath()

  if (booting) {
    return (
      <div className="boot">
        <div className="bootlogo">🌾</div>
        <div className="loading" style={{ width: 34, height: 34 }} />
        <p>در حال بازیابی نشست شما…</p>
      </div>
    )
  }

  if (path.startsWith('/shop')) return <Shop />
  /* ویترین و فروشگاه عمومی‌اند؛ بک‌آفیس پرسنل در /app — صفحه ورود در /login */
  if (path === '/login') return user ? <AppShell /> : <Login onBack={() => navigate('/')} />
  if (path === '/app' || (path !== '/' && user)) return user ? <AppShell /> : <Login onBack={() => navigate('/')} />
  return <Storefront />
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <AuthProvider>
      <ToastProvider>
        <Stars />
        <div className="nebula n1" /><div className="nebula n2" /><div className="nebula n3" />
        <div className="pagegrid" />
        <Root />
      </ToastProvider>
    </AuthProvider>
  </StrictMode>,
)

/* آسمان پرستاره — فقط برای بک‌آفیس و صفحه ورود؛ ویترین پس‌زمینه مات خودش را دارد */
function Stars() {
  return <canvas id="stars" ref={(el) => {
    if (!el || el.__run) return
    el.__run = true
    const ctx = el.getContext('2d')
    const COLORS = ['#ffffff', '#ffffff', '#ffffff', '#a78bfa', '#f472b6', '#38bdf8']
    let W, H, arr = []
    const build = () => {
      W = el.width = innerWidth; H = el.height = innerHeight
      arr = Array.from({ length: Math.min(210, (W * H) / 9000) }, () => ({
        x: Math.random() * W, y: Math.random() * H,
        r: Math.random() * 1.5 + .4, tw: Math.random() * Math.PI * 2,
        sp: .4 + Math.random() * 1.4, c: COLORS[Math.floor(Math.random() * COLORS.length)],
      }))
    }
    const tick = (t) => {
      ctx.clearRect(0, 0, W, H)
      for (const s of arr) {
        ctx.globalAlpha = .25 + .75 * Math.abs(Math.sin(s.tw + t * .001 * s.sp))
        ctx.fillStyle = s.c
        ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, 6.283); ctx.fill()
      }
      requestAnimationFrame(tick)
    }
    build(); addEventListener('resize', build); requestAnimationFrame(tick)
  }} />
}
