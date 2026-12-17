/* لندینگ — هیرو، آمار، نقش‌ها، امکانات، CTA */
import { ROLES } from '../auth.jsx'
import { fa, Count } from '../components/ui.jsx'

export default function Landing({ onEnter }) {
  return (
    <main style={{ position: 'relative', zIndex: 2 }}>
      <nav className="top">
        <div className="navcard">
          <span className="logo"><span className="lg">🌾</span><span><span className="ttl">کشتیار۳۶۰</span><small>فول‌استک FastAPI + React</small></span></span>
          <a href="#roles" className="nl">نقش‌ها</a>
          <a href="#features" className="nl">امکانات</a>
          <a href="#/login" className="nl active" onClick={(e) => { e.preventDefault(); onEnter() }}>🔐 ورود</a>
          <span className="badgepill verpill"><span className="dotlive" />نسخه ۲٫۱ • API زنده • دیتابیس</span>
        </div>
      </nav>

      <header className="hero wrap">
        <div className="hero-copy">
          <span className="badgepill"><span className="dotlive" />نسخه ۲٫۱ • بک‌اند FastAPI + دیتابیس + RBAC</span>
          <h1>مدیریت زنجیره تأمین<br /><span className="gradtext hero2">کشاورزی و باغداری ۳۶۰</span></h1>
          <p className="sub">
            نسخه کامل فول‌استک: بک‌اند FastAPI با JWT و کنترل دسترسی شش‌نقشی، بانک اطلاعاتی SQLAlchemy و فرانت React —
            هر بازیگر داشبورد و ورودی اختصاصی خودش را دارد و همه‌چیز سمت سرور اعتبارسنجی می‌شود.
          </p>
          <div className="hero-cta">
            <button className="btn grad" onClick={onEnter}>شروع تجربه <span>←</span></button>
            <a className="btn outline" href="#roles">🎭 داشبورد نقش‌ها</a>
          </div>
          <div className="deadline"><span className="clk">⏳</span><span>مهلت ثبت‌نام پایلوت: <bdi dir="ltr">1405-10-01</bdi></span></div>
        </div>
        <div className="hero-vis">
          <div className="halo" />
          <div className="orbit o1" /><div className="orbit o2" /><div className="orbit o3" />
          <div className="orb p1"><b /></div><div className="orb p2"><b /></div><div className="orb p3"><b /></div><div className="orb p4"><b /></div>
          <span className="sparkle" style={{ top: '12%', right: '6%' }}>✨</span>
          <span className="sparkle" style={{ top: '60%', left: '8%', animationDelay: '1.2s' }}>✨</span>
          <div className="floatchip f1">✅ بچ <b>B-1405-۰۱۷</b> رهگیری شد</div>
          <div className="floatchip f2">🚚 محموله ۸۵٪ مسیر تحویل</div>
          <div className="livecard glass gb">
            <div className="livehead">
              <div><div className="t">داشبورد زنده مزرعه</div><div className="s">دیتا از API واقعی • زرین‌دشت</div></div>
              <div className="ic">🌾</div>
            </div>
            <div className="livebox">
              <div className="statbox"><b className="pink"><Count value={12} /></b><span>قطعه در تولید</span></div>
              <div className="statbox"><b className="sky"><Count value={23} /></b><span>سفارش باز</span></div>
            </div>
            <div className="minibars">
              {[35, 52, 78, 60, 88, 70].map((h, i) => <i key={i} style={{ height: `${h}%`, animationDelay: `${.08 * i}s` }} />)}
            </div>
          </div>
        </div>
      </header>

      <div className="wrap">
        <div className="statsbar glass">
          {[['4', 'مزرعه فعال'], ['12', 'قطعه در تولید'], ['860', 'تن برداشت فصل'], ['6', 'نقش با داشبورد اختصاصی'], ['98', '٪ رهگیری بچ']].map(([v, l]) => (
            <div className="st" key={l}><b className="gradtext"><Count value={v} /></b><span>{l}</span></div>
          ))}
        </div>
      </div>

      <section className="sec wrap" id="roles">
        <div className="sechead">
          <h2>برای هر بازیگر، یک داشبورد اختصاصی</h2>
          <p>شش نقش با دسترسی و ورودی متفاوت — کنترل دسترسی سمت سرور با RBAC و توکن JWT.</p>
        </div>
        <div className="rolegrid">
          {Object.entries(ROLES).map(([key, r]) => (
            <div className="rolecard glass" key={key} style={{ '--ra1': r.c1, '--ra2': r.c2 }}>
              <div className="ric">{r.icon}</div>
              <h3>{r.name}</h3>
              <div className="rsub">{r.username}</div>
              <ul>
                <li>داشبورد و ورودی اختصاصی</li>
                <li>اعتبارسنجی سمت سرور</li>
                <li>دیتای زنده از بانک اطلاعاتی</li>
              </ul>
              <button className="ropen" onClick={onEnter}>ورود با این نقش</button>
            </div>
          ))}
        </div>
      </section>

      <section className="sec wrap" id="features">
        <div className="sechead">
          <h2>معماری فول‌استک</h2>
          <p>فرانت React (Vite) + بک‌اند FastAPI + بانک اطلاعاتی SQLAlchemy — آماده SQLite و PostgreSQL.</p>
        </div>
        <div className="featgrid">
          {[
            ['⚙️', 'بک‌اند FastAPI', 'مسیرهای نقش‌محور، JWT، هش PBKDF2 و صف یکپارچه‌سازی با وضعیت شفاف.', 'grn'],
            ['⚛️', 'فرانت React', 'شش داشبورد وصل به API واقعی — بدون دیتای جعلی داخل کد.', 'sky'],
            ['🗄️', 'بانک اطلاعاتی', 'مدل‌های کامل: کاربر، قطعه، دستور کار، کارکرد، بچ، سفارش، دوره و سند.', 'vio'],
            ['🛡️', 'RBAC سمت سرور', 'هر نقش فقط به مسیرهای خودش می‌رسد؛ تلاش نامجاز ۴۰۳ می‌گیرد.', 'amb'],
            ['🍇', 'رهگیری بچ', 'خط «قطعه ↔ بچ ↔ سفارش» برای همه نقش‌ها با کد بچ.', 'pink'],
            ['🤖', 'دستیار وضعیت', 'پاسخ مستند با ارجاع — فقط پیشنهاد، بدون اجرا.', 'teal'],
          ].map(([em, t, d, tone]) => (
            <div className={`feat glass ${tone === 'vio' ? 'gb' : ''}`} key={t}>
              <span className="fic" style={{ background: `var(--grad${tone[0].toUpperCase() + tone.slice(1)})` }}>{em}</span>
              <h3>{t}</h3><p>{d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="sec wrap">
        <div className="ctaband glass gb">
          <h2>با حساب نمایشی وارد شوید</h2>
          <p>کارت نقش را انتخاب کنید — نام کاربری و رمز دمو خودکار پر می‌شود.</p>
          <button className="btn grad" onClick={onEnter}>🚀 ورود به سامانه</button>
        </div>
      </section>

      <footer>
        <div className="wrap fnote">
          <span>© ۱۴۰۵ کشتیار۳۶۰ — پروتوتایپ آموزشی فول‌استک • دیتای نمایشی</span>
          <span>FastAPI • React • SQLAlchemy • JWT</span>
        </div>
      </footer>
    </main>
  )
}
