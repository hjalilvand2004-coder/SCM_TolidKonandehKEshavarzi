/* میز کار روزانه — ویجت‌های نقش‌محور با منبع و تازگی (فصل ۶ SRS ۰٫۴) */
import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Chip, Panel, Loading, fa, faMoney, useToast } from '../components/ui.jsx'

/* ویجت با مدیریت ۴۰۳ — ویجت بدون مجوز اصلاً رندر نمی‌شود (نمایش رفتار مجوزها) */
function useWidget(loader) {
  const [state, setState] = useState({ data: null, denied: false, loading: true })
  useEffect(() => {
    let live = true
    loader()
      .then((d) => live && setState({ data: d, denied: false, loading: false }))
      .catch((e) => live && setState({ data: null, denied: e.status === 403, loading: false }))
    return () => { live = false }
  }, [])
  return state
}

const TONE = { amb: 'amb', grn: 'grn', sky: 'sky', pink: 'pink', vio: 'vio' }

function Fresh({ source, freshness }) {
  return (
    <div className="wfresh">
      <span>📡 منبع: {source}</span>
      <span>🕒 {freshness || 'زنده'}</span>
    </div>
  )
}

function Pulse() {
  const { data } = useWidget(() => api.get('/api/workdesk/today'))
  const toast = useToast()
  if (!data) return <Panel title="🧭 نبض امروز مزرعه"><Loading /></Panel>
  return (
    <Panel title="🧭 نبض امروز — چه کاری لازم است؟" sub={<Chip tone="vio">{data.farm_season.farm} • {data.farm_season.season}</Chip>}>
      <div className="pulsec">
        {data.pulse.map((p, i) => (
          <div className="pulsecard" key={i}>
            <div className="p1"><b>{p.title}</b><Chip tone={TONE[p.tone] || 'vio'}>{p.deadline}</Chip></div>
            <div className="p2">چرا: {p.why}</div>
            <div className="p3">
              <span className="ownchip">👤 مسئول: {p.owner}</span>
              <button className="plink" onClick={() => toast(`مسیر اقدام: ${p.link} — از منوی مربوط در پنل خودتان`, 'info')}>رفتن به اقدام ↗</button>
            </div>
          </div>
        ))}
      </div>
      <Fresh source={data.scope} freshness={data.freshness} />
    </Panel>
  )
}

function Widget({ title, loader, children, sub }) {
  const { data, denied, loading } = useWidget(loader)
  if (denied) return null
  if (loading || !data) return <Panel title={title}><Loading /></Panel>
  return <Panel title={title} sub={sub}>{children(data)}<Fresh source={data.source || data.scope} freshness={data.freshness} /></Panel>
}

export default function WorkDesk({ role }) {
  return (
    <>
      <Pulse />
      <div className="grid2">
        <Widget title="📦 فشار موجودی و ماندگاری" sub={<Chip tone="vio">انبار و فروش</Chip>}
          loader={() => api.get('/api/workdesk/inventory-pressure')}>
          {(d) => (
            <table className="wtable">
              <thead><tr><th>بچ</th><th>آزاد</th><th>رزرو</th><th>قرنطینه</th><th>مهلت فروش</th></tr></thead>
              <tbody>
                {d.rows.map((r, i) => (
                  <tr key={i}><td>{r.batch}</td><td>{fa(Number(r.free_kg.toFixed(1)))}</td>
                    <td>{fa(Number(r.reserved_kg.toFixed(1)))}</td>
                    <td>{r.quarantine_kg > 0 ? <Chip tone="amb">{fa(Number(r.quarantine_kg.toFixed(1)))}</Chip> : '—'}</td>
                    <td>{r.sell_by}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Widget>
        <Widget title="💧 نبض نقدینگی" sub={<Chip tone="grn">قطعی از دفتر کل</Chip>}
          loader={() => api.get('/api/workdesk/liquidity')}>
          {(d) => (
            <div className="liqrow">
              {d.kpis.map((k, i) => (
                <div className="liqcard" key={i}>
                  <div className="ll">{k.label}</div>
                  <div className="lv">{faMoney(k.value_rial)}</div>
                  {k.note && <div className="ln">{k.note}</div>}
                </div>
              ))}
              <div className="ln">{d.note}</div>
            </div>
          )}
        </Widget>
        <Widget title="🧾 آمادگی بستن حقوق" sub={<Chip tone="vio">منابع انسانی</Chip>}
          loader={() => api.get('/api/workdesk/payroll-readiness')}>
          {(d) => (
            <table className="wtable">
              <thead><tr><th>کنترل</th><th>تعداد</th><th>اقدام</th></tr></thead>
              <tbody>
                {d.checks.map((c, i) => (
                  <tr key={i}><td>{c.blocker ? <Chip tone="amb">مسدودکننده</Chip> : <Chip tone="grn">آماده</Chip>} {c.label}</td>
                    <td>{fa(c.value)}</td><td>{c.action}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Widget>
        <Widget title="🚚 سلامت سفارش و حمل" sub={<Chip tone="pink">فروش و لجستیک</Chip>}
          loader={() => api.get('/api/workdesk/order-health')}>
          {(d) => d.rows.length === 0 ? (
            <p className="oktext">همه سفارش‌های مجاز شما بدون توقف پیش می‌روند ✅</p>
          ) : (
            <table className="wtable">
              <thead><tr><th>سفارش</th><th>کانال</th><th>مسئله</th></tr></thead>
              <tbody>
                {d.rows.map((r, i) => (
                  <tr key={i}><td>{r.code}</td><td>{r.channel}</td><td>{r.issue}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Widget>
        <Widget title="💡 فرصت فروش کانال‌ها" sub={<Chip tone="vio">مقایسه حاشیه پس از کارمزد</Chip>}
          loader={() => api.get('/api/workdesk/sales-opportunity')}>
          {(d) => (
            <table className="wtable">
              <thead><tr><th>محصول</th><th>کانال</th><th>قیمت</th><th>خالص شما</th><th>آزاد</th></tr></thead>
              <tbody>
                {d.rows.slice(0, 6).map((r, i) => (
                  <tr key={i}><td>{r.product}</td><td>{r.channel}</td>
                    <td>{faMoney(r.price_rial)}</td>
                    <td><b>{faMoney(r.net_rial)}</b></td>
                    <td>{fa(Number(r.free_kg.toFixed(1)))} کیلو</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Widget>
        <Panel title="🤖 دستیار مستند — قواعد استفاده" className="gb">
          <p className="wtext">پاسخ عددی فقط از گزارش‌های سامانه با استناد داده می‌شود؛ مدل چیزی از خودش نمی‌سازد.
            پرسش‌های مالیِ خارج از محدوده نقش، پاسخ نمی‌گیرند. پنل مدیریت: <Chip tone="grn">دستیار → خلاصه صبحگاهی و مغایرت‌ها</Chip></p>
          <p className="wtext">میز کار شما {role === 'buyer' ? 'فقط داده‌های خودتان را نشان می‌دهد' : 'بر اساس مجوزهای تخصیصی فیلتر شده است'} — ویجت‌های بدون مجوز اصلاً نمایش داده نمی‌شوند.</p>
        </Panel>
      </div>
    </>
  )
}
