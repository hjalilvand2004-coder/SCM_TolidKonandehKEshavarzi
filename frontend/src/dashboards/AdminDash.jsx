/* داشبورد مدیر سامانه — پنل، کاربران، یکپارچه‌سازی، لاگ، پیش‌فرض تم */
import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { useToast, Kpi, Panel, Chip, Table, Loading, useViewData, fa } from '../components/ui.jsx'
import StoreOps from './StoreOps.jsx'

const ROLE_CHIPS = { admin: 'vio', producer: 'grn', supervisor: 'sky', worker: 'teal', accountant: 'amb', buyer: 'pink' }
const ROLE_FA = { admin: 'مدیر سامانه', producer: 'تولیدکننده', supervisor: 'سرپرست برداشت', worker: 'کارگر', accountant: 'حسابدار', buyer: 'خریدار' }

export default function AdminDash({ view }) {
  if (['orders', 'coupons', 'shipping', 'catalog', 'lowstock', 'funnel', 'audit', 'security', 'site'].includes(view)) return <StoreOps view={view} />
  if (view === 'users') return <Users />
  if (view === 'integ') return <Integ />
  if (view === 'logs') return <Logs />
  if (view === 'web') return <WebContent />
  return <Home />
}

function Home() {
  const { data, error } = useViewData(() => api.get('/api/admin/stats'))
  if (error) return <div className="empty">⚠️ {error}</div>
  if (!data) return <Loading />
  return (
    <>
      <div className="kpirow">{data.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <div className="healthrow">
        {[['SSO سازمانی', '🏢', 'vio'], ['CLM قراردادها', '📜', 'grn'], ['لجستیک و حمل', '🚚', 'sky'], ['موجودی و انبار', '📦', 'amb']].map(([t, em, tone]) => (
          <div className="healthcard glass" key={t}>
            <span className="hic" style={{ background: `var(--grad${tone[0].toUpperCase() + tone.slice(1)})` }}>{em}</span>
            <div><h4>{t}</h4><div className="hs">آخرین همگام‌سازی از سرور</div></div>
            <div className="stat"><Chip tone="grn">متصل</Chip></div>
          </div>
        ))}
      </div>
      <ThemeCard />
      <div className="grid2b">
        <Panel title="صف خروجی پیام‌ها (Outbox)" sub={<Chip tone="grn">همه ارسال شد ✅</Chip>}>
          <Table headers={['پیام', 'مقصد', 'زمان', 'تلاش', 'وضعیت']}
            rows={data.outbox.map((o, i) => (
              <tr key={i}><td>{o.message}</td><td>{o.destination}</td><td>{o.created}</td><td>{fa(o.attempts)}</td>
                <td><Chip tone={o.status === 'sent' ? 'grn' : 'amb'}>{o.status === 'sent' ? 'ارسال‌شده' : 'در انتظار'}</Chip></td></tr>
            ))} />
        </Panel>
        <Panel title="پایش فیلدهای اختیاری فرم‌ها" sub={<Chip tone="vio">FR-19</Chip>}>
          {data.optional_fields.map((f, i) => (
            <div className="projcard" key={i}>
              <div className="pr1"><h4>{f.form} — {f.field}</h4><Chip tone="sky">{fa(f.shown_pct)}٪ نمایش به کاربر</Chip></div>
              <div className="meta">فیلد اختیاری است؛ در صورت پنهان‌شدن، شماره آن در فرم رعایت می‌شود</div>
            </div>
          ))}
        </Panel>
      </div>
    </>
  )
}


const DEF_CONTENT = {
  ticker: "🍓 ویژه برداشت پاییز: ارسال رایگان برای سفارش‌های بالای ۵۰۰ هزار تومان — مستقیم از باغ تا سفره",
  hero: { title: "با کشتیار، تازه‌ترین برداشت روز را بخرید!", sub: "بدون واسطه، با رهگیری کامل کد بچ", cta: "شروع خرید", sub2: "تا ۲۵٪ تخفیف شگفت‌انگیز امروز" },
  hero_badge: "فروش آنلاین مستقیم از باغ — بدون واسطه",
  services: [["🛒", "سفارش آسان"], ["🚚", "ارسال سریع"], ["🔍", "رهگیری بچ"], ["🏅", "تضمین کیفیت"], ["💳", "پرداخت امن"], ["🎧", "پشتیبانی"], ["↩️", "مرجوعی آسان"], ["🎁", "بسته‌بندی هدیه"]],
  banners: [
    { title: "انار درجه یک تازه برداشت", sub: "سورت‌شده و بسته‌بندی بهداشتی", cta: "مشاهده" },
    { title: "زعفران دسته اول", sub: "۴٫۶ گرمی با بسته‌بندی هدیه", cta: "خرید کنید" },
    { title: "آب‌انار طبیعی ۱۰۰٪", sub: "بدون شکر افزوده از میوه خود باغ", cta: "سفارش دهید" },
    { title: "انگور عسکری رسید", sub: "برداشت امروز از قطعه‌های خودمان", cta: "مشاهده" },
  ],
  amazing: [{ id: 1, pct: 15 }, { id: 2, pct: 10 }, { id: 4, pct: 12 }],
  about_title: "مجموعه کشت و صنعت کشتیار",
  about_body: "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم...",
  stats: [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
  contact: { phone: "۰۲۱-۹۱۰۰۰۰۰۰", address: "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار", hours: "شنبه تا پنجشنبه ۸ تا ۱۸", instagram: "@keshtyar360" },
}

function WebContent() {
  const toast = useToast()
  const [c, setC] = useState(null)
  const [inqs, setInqs] = useState([])
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    api.get('/api/shop/content').then(setC).catch(() => setC(DEF_CONTENT))
    api.get('/api/admin/shop-inquiries').then((d) => setInqs(d.inquiries)).catch(() => {})
  }, [])
  if (!c) return <Loading />
  const save = async () => {
    setBusy(true)
    try {
      const r = await api.put('/api/admin/shop-content', { content: c })
      toast(r.message || 'ثبت شد', 'ok')
    } catch (e) { toast(e.message || 'خطا', 'warn') } finally { setBusy(false) }
  }
  const setB = (i, k, v) => { const b = [...c.banners]; b[i] = { ...b[i], [k]: v }; setC({ ...c, banners: b }) }
  return (
    <>
      <Panel title="محتوای وب‌سایت عمومی و فروشگاه" sub={<Chip tone="vio">نسخه ۳٫۳</Chip>}>
        <div className="webcard">
          <span className="wlbl">نوار کمپین بالای سایت (تیکر)</span>
          <input value={c.ticker || ''} onChange={(e) => setC({ ...c, ticker: e.target.value })} />
          <span className="wlbl">هیرو کمپین تمام‌عرض</span>
          <div className="wrow">
            <input value={c.hero?.title || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, title: e.target.value } })} placeholder="عنوان بزرگ" />
            <input value={c.hero?.sub || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, sub: e.target.value } })} placeholder="زیرعنوان" />
          </div>
          <div className="wrow">
            <input value={c.hero?.sub2 || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, sub2: e.target.value } })} placeholder="خط طلایی" />
            <input value={c.hero?.cta || ''} onChange={(e) => setC({ ...c, hero: { ...c.hero, cta: e.target.value } })} placeholder="متن دکمه" />
          </div>
          <span className="wlbl">پیشنهاد شگفت‌انگیز — شناسه محصول و درصد تخفیف</span>
          {(c.amazing || []).map((a, i) => (
            <div className="wrow" key={i}>
              <input type="number" value={a.id} onChange={(e) => { const arr = [...c.amazing]; arr[i] = { ...a, id: Number(e.target.value) }; setC({ ...c, amazing: arr }) }} placeholder="شناسه محصول" />
              <input type="number" value={a.pct} onChange={(e) => { const arr = [...c.amazing]; arr[i] = { ...a, pct: Number(e.target.value) }; setC({ ...c, amazing: arr }) }} placeholder="درصد تخفیف" />
              <button className="okbtn" onClick={() => setC({ ...c, amazing: c.amazing.filter((_, k) => k !== i) })}>حذف</button>
            </div>
          ))}
          <button className="okbtn" style={{ marginTop: 6 }} onClick={() => setC({ ...c, amazing: [...(c.amazing || []), { id: 1, pct: 10 }] })}>+ افزودن پیشنهاد شگفت‌انگیز</button>
          <span className="wlbl">بنرهای کمپین (۴ کارت رنگی)</span>
          {c.banners.map((b, i) => (
            <div className="wrow" key={i}>
              <input value={b.title} onChange={(e) => setB(i, 'title', e.target.value)} placeholder="عنوان بنر" />
              <input value={b.sub} onChange={(e) => setB(i, 'sub', e.target.value)} placeholder="زیرعنوان" />
              <input value={b.cta} onChange={(e) => setB(i, 'cta', e.target.value)} placeholder="متن دکمه" />
            </div>
          ))}
          <span className="wlbl">عنوان معرفی شرکت</span>
          <input value={c.about_title || ''} onChange={(e) => setC({ ...c, about_title: e.target.value })} />
          <span className="wlbl">متن معرفی شرکت (ویترین — بخش درباره ما)</span>
          <textarea value={c.about_body || ''} onChange={(e) => setC({ ...c, about_body: e.target.value })} />
          <span className="wlbl">آمار نمایشی (۴ مورد: مقدار و برچسب)</span>
          {(c.stats || []).map((st, i) => (
            <div className="wrow" key={i}>
              <input value={st[0]} onChange={(e) => { const s2 = [...c.stats]; s2[i] = [e.target.value, st[1]]; setC({ ...c, stats: s2 }) }} placeholder="عدد" />
              <input value={st[1]} onChange={(e) => { const s2 = [...c.stats]; s2[i] = [st[0], e.target.value]; setC({ ...c, stats: s2 }) }} placeholder="برچسب" />
            </div>
          ))}
          <span className="wlbl">اطلاعات تماس</span>
          <div className="wrow">
            <input value={c.contact?.phone || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, phone: e.target.value } })} placeholder="تلفن" />
            <input value={c.contact?.instagram || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, instagram: e.target.value } })} placeholder="اینستاگرام" />
            <input value={c.contact?.hours || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, hours: e.target.value } })} placeholder="ساعات کاری" />
          </div>
          <span className="wlbl">آدرس</span>
          <textarea value={c.contact?.address || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, address: e.target.value } })} />
          <button className="okbtn" style={{ marginTop: 14 }} disabled={busy} onClick={save}>💾 ذخیره و انتشار در وب‌سایت</button>
        </div>
      </Panel>
      <Panel title="درخواست‌های خرید بازدیدکنندگان (بدون حساب)" sub={<Chip tone="grn">{inqs.length.toLocaleString('fa-IR')} مورد</Chip>}>
        {inqs.length ? (
          <Table headers={['کد', 'نام', 'تلفن', 'محصول', 'تعداد', 'یادداشت', 'زمان']}
            rows={inqs.map((r, i) => (
              <tr key={i}><td><code>{r.code}</code></td><td>{r.name}</td><td>{r.phone || '—'}</td>
                <td>{r.product}</td><td>{r.qty.toLocaleString('fa-IR')}</td>
                <td className="p2">{r.note || '—'}</td><td className="p2">{r.ts}</td></tr>
            ))} />
        ) : <div className="empty">هنوز درخواستی ثبت نشده — از ویترین عمومی «سفارش بدون حساب» ثبت می‌شود</div>}
      </Panel>
    </>
  )
}

function ThemeCard() {
  const toast = useToast()
  const [t, setT] = useState(null)
  const [saving, setSaving] = useState(false)
  useEffect(() => { api.get('/api/admin/settings/theme').then(setT).catch(() => {}) }, [])
  if (!t) return null
  const save = async () => {
    setSaving(true)
    try {
      const r = await api.put('/api/admin/settings/theme', { mode: t.mode, palette: t.palette })
      toast(r.message || 'ثبت شد', 'ok')
    } catch (e) { toast(e.message || 'خطا در ثبت', 'warn') } finally { setSaving(false) }
  }
  return (
    <Panel title="پیش‌فرض تم سامانه (شب/روز + طیف رنگی)" sub={<Chip tone="vio">نسخه ۳٫۲</Chip>}>
      <div className="themecard">
        <div className="trow">
          <select value={t.mode} onChange={(e) => setT({ ...t, mode: e.target.value })} aria-label="حالت پیش‌فرض">
            {Object.entries(t.modes || { dark: 'شب', light: 'روز' }).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select value={t.palette} onChange={(e) => setT({ ...t, palette: e.target.value })} aria-label="طیف رنگی پیش‌فرض">
            {Object.entries(t.palettes || {}).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <button className="okbtn" disabled={saving} onClick={save}>💾 ذخیره پیش‌فرض برای همه</button>
        </div>
        <div className="hint">این پیش‌فرض برای کاربرانی اعمال می‌شود که هنوز تم شخصی انتخاب نکرده‌اند؛ انتخاب شخصی هر کاربر از نوار بالا بر آن مقدم است. کنتراست متن و پس‌زمینه در هر ۶ طیف × ۲ حالت با استاندارد WCAG (حداقل ۴٫۵:۱ برای متن) به‌صورت خودکار تأیید می‌شود.</div>
      </div>
    </Panel>
  )
}

function Users() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/admin/users'))
  const [form, setForm] = useState({ name: '', role: 'worker', phone: '' })

  const submit = async (e) => {
    e.preventDefault()
    if (!form.name.trim()) { toast('نام کاربر را وارد کنید', 'warn'); return }
    try {
      const r = await api.post('/api/admin/users', form)
      toast(r.note, 'ok'); setForm({ name: '', role: 'worker', phone: '' }); refresh()
    } catch (err) { toast(err.message, 'warn') }
  }

  return (
    <div className="grid2b">
      <Panel title="فهرست کاربران" sub={<Chip tone="vio">{data ? `${fa(data.users.length)} کاربر` : '…'}</Chip>} className="span2rows">
        {data ? (
          <Table headers={['نام', 'نقش', 'موبایل', 'وضعیت', 'آخرین ورود']}
            rows={data.users.map((u) => (
              <tr key={u.id}><td>{u.name}</td>
                <td><Chip tone={ROLE_CHIPS[u.role]}>{ROLE_FA[u.role]}</Chip></td>
                <td>{u.phone || '—'}</td>
                <td><Chip tone={u.active ? 'grn' : 'red'}>{u.active ? 'فعال' : 'غیرفعال'}</Chip></td>
                <td>{u.last_login}</td></tr>
            ))} />
        ) : <Loading />}
      </Panel>
      <section className="formpanel gb">
        <h3>➕ ورودی جدید — ایجاد کاربر</h3>
        <form className="formgrid" onSubmit={submit}>
          <div className="fgrp"><label>نام و نام خانوادگی</label>
            <input className="inp" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="مثلاً زهرا موسوی" /></div>
          <div className="fgrp"><label>نقش</label>
            <select className="inp" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              {Object.entries(ROLE_FA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select></div>
          <div className="fgrp"><label>شماره موبایل</label>
            <input className="inp" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="۰۹۱۲ ۰۰۰ ۰۰۰۰" /></div>
          <div className="fgrp"><label>وضعیت اولیه</label><select className="inp"><option>فعال</option></select></div>
        </form>
        <button className="btn grad sm" style={{ marginTop: 14 }} onClick={submit}>ایجاد کاربر و ارسال دعوت‌نامه</button>
      </section>
      <Panel title="ماتریس دسترسی — نمونه">
        <Table headers={['مجوز', 'تولیدکننده', 'سرپرست', 'کارگر', 'حسابدار']}
          rows={[
            <tr key="a"><td>تأیید کارکرد</td><td>✓</td><td>✓</td><td>—</td><td>—</td></tr>,
            <tr key="b"><td>قفل دوره مالی</td><td>—</td><td>—</td><td>—</td><td>✓</td></tr>,
            <tr key="c"><td>ثبت فروشگاه</td><td>✓</td><td>—</td><td>—</td><td>—</td></tr>,
            <tr key="d"><td>مدیریت کاربران</td><td>—</td><td>—</td><td>—</td><td>—</td></tr>,
          ]} />
      </Panel>
    </div>
  )
}

function Integ() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/admin/integrations'))
  const test = async (id) => {
    try {
      const r = await api.post(`/api/admin/integrations/${id}/test`)
      toast(r.message, 'ok'); refresh()
    } catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  return (
    <div className="grid2b">
      <Panel title="تنظیمات سرویس‌ها" sub={<Chip tone="grn">۴ سرویس فعال</Chip>} className="gb">
        <Table headers={['سرویس', 'نوع اتصال', 'تلاش مجدد', 'وضعیت', '']}
          rows={data.services.map((s) => (
            <tr key={s.id}><td>{s.name}</td><td>{s.kind}</td><td>{fa(s.retries)} مرتبه</td>
              <td><Chip tone={s.status === 'connected' ? 'grn' : 'amb'}>{s.status === 'connected' ? 'متصل' : 'در انتظار'}</Chip></td>
              <td><button className="okbtn" onClick={() => test(s.id)}>تست اتصال</button></td></tr>
          ))} />
        <p style={{ fontSize: '.78rem', color: 'var(--mut2)', marginTop: 12 }}>
          پیام‌های ناموفق در صف با «در انتظار همگام‌سازی» شفاف می‌مانند؛ هیچ تغییری بی‌مداخله کاربر رخ نمی‌دهد.
        </p>
      </Panel>
      <Panel title="کلید و امنیت" sub={<Chip tone="grn">HMAC فعال</Chip>}>
        {data.security.map((s, i) => (
          <div className="projcard" key={i}><div className="pr1"><h4>{s.title}</h4><Chip tone="grn">{s.chip}</Chip></div><div className="meta">{s.meta}</div></div>
        ))}
      </Panel>
    </div>
  )
}

function Logs() {
  const { data } = useViewData(() => api.get('/api/admin/logs'))
  return (
    <Panel title="رویدادهای سامانه" sub={<span style={{ fontSize: '.8rem', color: 'var(--mut)' }}>هیچ سابقه پرداخت بازنویسی نمی‌شود</span>}>
      {data ? (
        <Table headers={['زمان', 'کاربر', 'رویداد', 'مرجع', 'وضعیت']}
          rows={data.logs.map((l, i) => (
            <tr key={i}><td>{l.ts}</td><td>{l.username}</td><td>{l.event}</td><td>{l.ref}</td>
              <td><Chip tone={l.status === 'موفق' ? 'grn' : l.status.includes('انتظار') ? 'amb' : 'sky'}>{l.status}</Chip></td></tr>
          ))} />
      ) : <Loading />}
    </Panel>
  )
}
