/* صفحه لاگین — شکیل، نقش‌محور، متصل به API واقعی */
import { useState } from 'react'
import { useAuth, ROLES, DEMO_PASSWORD } from '../auth.jsx'
import { useToast } from '../components/ui.jsx'
import { navigate } from '../router.js'

export default function Login({ onBack }) {
  const { login } = useAuth()
  const toast = useToast()
  const [tab, setTab] = useState('login')
  const [role, setRole] = useState('producer')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [regName, setRegName] = useState('')
  const [totp, setTotp] = useState('')
  const [totpNeeded, setTotpNeeded] = useState(false)

  const pickRole = (key) => {
    setRole(key)
    setUsername(ROLES[key].username)
    setPassword(DEMO_PASSWORD)
    toast(`نقش «${ROLES[key].name}» انتخاب شد — حساب نمایشی آماده است`, 'ok')
  }

  const submit = async (e) => {
    e.preventDefault()
    const u = username.trim() || ROLES[role].username
    const p = password.trim() || DEMO_PASSWORD
    setBusy(true)
    try {
      const user = await login(u, p, totp.trim())
      setTotpNeeded(false)
      navigate('/app')
      toast(`خوش آمدید، ${user.name} — نقش: ${ROLES[user.role]?.name ?? user.role}`, 'ok')
    } catch (err) {
      if (err.detail && err.detail.requires_totp) {
        setTotpNeeded(true)
        toast('ورود دومرحله‌ای فعال است — کد ۶ رقمی اپلیکیشن احرازکننده را وارد کنید', 'info')
      } else {
        toast(err.message || 'ورود ناموفق بود', 'warn')
      }
    } finally {
      setBusy(false)
    }
  }

  const register = async (e) => {
    e.preventDefault()
    if (!regName.trim()) { toast('نام خود را وارد کنید', 'warn'); return }
    setBusy(true)
    try {
      const user = await login('buyer', DEMO_PASSWORD)
      navigate('/app')
      toast(`${regName} عزیز — حساب نمایشی خریدار آماده شد (حساب دمو: علی احمدی)`, 'ok')
    } catch (err) {
      toast(err.message, 'warn')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="loginwrap">
      <button className="btn ghost sm backhome" onClick={onBack}>→ بازگشت</button>

      <div className="lgvis">
        <span className="badgepill"><span className="dotlive" />فول‌استک FastAPI + React + دیتابیس • نسخه ۲٫۱</span>
        <h1>به <span className="gradtext hero2">کشتیار۳۶۰</span> خوش آمدید</h1>
        <p>پرونده تولید، کارکرد، برداشت بچ‌دار و فروشگاه — این نسخه به API واقعی و بانک اطلاعاتی وصل است؛ هر نقش، داشبورد و ورودی اختصاصی خودش را دارد و دسترسی‌ها سمت سرور کنترل می‌شود.</p>
        <div className="ministats">
          <div className="ms glass"><b className="gradtext">۶</b><span>نقش با داشبورد اختصاصی</span></div>
          <div className="ms glass"><b className="gradtext">JWT</b><span>احراز هویت امن</span></div>
          <div className="ms glass"><b className="gradtext">RBAC</b><span>کنترل سمت سرور</span></div>
        </div>
        <span className="sparkle" style={{ top: '14%', left: '10%' }}>✨</span>
        <span className="sparkle" style={{ top: '44%', left: '36%', animationDelay: '1.4s' }}>✨</span>
        <span className="sparkle" style={{ bottom: '16%', left: '16%', animationDelay: '2.2s' }}>✨</span>
      </div>

      <div className="lgform">
        <div className="lgcard glass gb">
          <div className="lgtabs">
            <button className={tab === 'login' ? 'on' : ''} onClick={() => setTab('login')}>ورود</button>
            <button className={tab === 'reg' ? 'on' : ''} onClick={() => setTab('reg')}>ثبت‌نام</button>
          </div>

          {tab === 'login' ? (
            <form onSubmit={submit} id="lg-login">
              <label>ورود پرسنل بک‌آفیس — نقش خود را انتخاب کنید — منو، تم رنگی و ورودی‌ها بر اساس نقش تغییر می‌کند:</label>
              <div className="rolechips">
                {Object.entries(ROLES).map(([key, r]) => (
                  <button type="button" key={key} className={`rc ${role === key ? 'sel' : ''}`}
                    style={{ '--ra1': r.c1, '--ra2': r.c2 }} onClick={() => pickRole(key)}>
                    <span className="rem">{r.icon}</span>
                    <span className="rn">{r.name}<span className="ru">{r.username}</span></span>
                  </button>
                ))}
              </div>
              <label>شماره موبایل یا نام کاربری</label>
              <input className="inp" value={username} onChange={(e) => setUsername(e.target.value)} placeholder="۰۹۱۲ ۳۴۵ ۶۷۸۹" autocomplete="off" />
              <label>رمز عبور</label>
              <input className="inp" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" />
              <div className="lgrow">
                <label style={{ display: 'flex', gap: 7, alignItems: 'center', margin: 0, cursor: 'pointer' }}>
                  <input type="checkbox" defaultChecked /> مرا به خاطر بسپار
                </label>
                <a href="#" onClick={(e) => { e.preventDefault(); toast('بازیابی رمز در نسخه نمایشی غیرفعال است', 'info') }}>فراموشی رمز؟</a>
              </div>
              {totpNeeded && (
                <>
                  <label>کد دومرحله‌ای (TOTP) — فقط برای مدیر سامانه</label>
                  <input className="inp" value={totp} onChange={(e) => setTotp(e.target.value)} placeholder="۶ رقم" inputMode="numeric" maxLength={6} style={{ letterSpacing: 6, textAlign: 'center' }} />
                </>
              )}
              <button className="btn grad wide" disabled={busy}>
                {busy ? <span className="loading" /> : totpNeeded ? 'تأیید کد و ورود' : 'ورود به سامانه'}
              </button>
              <p className="demohint">🔑 حساب‌های نمایشی: نام کاربری هر نقش + رمز <bdi dir="ltr">Keshtyar@1405</bdi></p>
            </form>
          ) : (
            <form onSubmit={register} id="lg-reg">
              <label>نام و نام خانوادگی</label>
              <input className="inp" value={regName} onChange={(e) => setRegName(e.target.value)} placeholder="مثلاً مهدی رستمی" />
              <label>شماره موبایل</label>
              <input className="inp" placeholder="۰۹۱۲ ۳۴۵ ۶۷۸۹" />
              <label>رمز عبور</label>
              <input className="inp" type="password" placeholder="حداقل ۸ کاراکتر" />
              <button className="btn grad wide" disabled={busy}>
                {busy ? <span className="loading" /> : 'ایجاد حساب (نقش خریدار نمایشی)'}
              </button>
              <p className="demohint">در این نسخه، ثبت‌نام به حساب نمایشی خریدار متصل می‌شود؛ در نسخه تولیدی، کاربر با کد تأیید پیامکی فعال خواهد شد.</p>
            </form>
          )}

          <div className="demobox">
            <p style={{ fontSize: '.74rem', color: 'var(--mut2)' }}>
              🔒 احراز هویت با JWT و هش PBKDF2 انجام می‌شود؛ دسترسی هر مسیر سمت سرور با RBAC کنترل می‌گردد. دیتای این محیط نمایشی است.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
