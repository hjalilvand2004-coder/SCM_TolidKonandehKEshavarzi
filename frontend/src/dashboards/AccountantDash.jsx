/* داشبورد حسابدار — دوره‌ها، بهای تمام‌شده، سندها، گزارش */
import { useState } from 'react'
import { api } from '../api.js'
import { useToast, Kpi, Panel, Chip, Table, Loading, useViewData, fa, Stackbar, LineChart, Hbar, BAR_COLORS } from '../components/ui.jsx'

export default function AccountantDash({ view }) {
  if (view === 'costs') return <Costs />
  if (view === 'vouchers') return <Vouchers />
  if (view === 'reports') return <Reports />
  return <Periods />
}

function Periods() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/accountant/periods'))
  const lock = async (p) => {
    try { const r = await api.post(`/api/accountant/periods/${p.id}/lock`); toast(r.message, 'ok'); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  return (
    <>
      <div className="sumrow">
        {data.sums.map((s, i) => (
          <div className="sumcard glass" key={i}><b style={{ color: s.tone === 'grn' ? 'var(--grn)' : undefined }}>{s.value}</b><span>{s.label}</span></div>
        ))}
      </div>
      <Panel title="دوره‌های ۱۴۰۵" sub={<Chip tone="amb">قفل فقط پس از تأیید همه کارکردها</Chip>}>
        <Table headers={['دوره', 'نام', 'قلم کارکرد', 'در انتظار', 'جمع دستمزد (ریال)', 'وضعیت', '']}
          rows={data.rows.map((p) => (
            <tr key={p.id}><td>{p.code}</td><td>{p.name}</td><td>{fa(p.item_count)}</td><td>{fa(p.pending_count)}</td>
              <td>{p.total_wage_rial}</td>
              <td><Chip tone={p.locked ? 'vio' : 'grn'}>{p.status_fa}</Chip></td>
              <td>{p.locked ? <span className="no">قابل بازگشایی با مدیر</span> : <button className="okbtn" onClick={() => lock(p)}>قفل دوره</button>}</td></tr>
          ))} />
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>
          قاعده واقعی سمت سرور: اگر کارکرد در انتظار باشد، قفل با خطای ۴۰۹ رد می‌شود.
        </p>
      </Panel>
    </>
  )
}

function Costs() {
  const { data } = useViewData(() => api.get('/api/accountant/costs'))
  if (!data) return <Loading />
  const max = Math.max(...data.stack.map((s) => s.value))
  return (
    <>
      <div className="kpirow">{data.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <Panel title="ترکیب هزینه قطعه A3 (میلیون ریال)" sub={<Chip tone="vio">تأییدشده</Chip>}>
        {data.stack.map((s) => <Stackbar key={s.label} label={s.label} value={s.value} max={max} color={BAR_COLORS[s.color]} display={`${fa(s.value)} م`} />)}
        <div className="legend">
          {data.stack.map((s) => <span key={s.label}><i style={{ background: BAR_COLORS[s.color] }} />{s.label}</span>)}
        </div>
      </Panel>
    </>
  )
}

function Vouchers() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/accountant/vouchers'))
  const [form, setForm] = useState({ desc: '', amount_rial: '', period_code: 'PER-1405-09' })
  const submit = async (e) => {
    e.preventDefault()
    if (!form.desc.trim()) { toast('شرح سند را وارد کنید', 'warn'); return }
    try {
      const r = await api.post('/api/accountant/vouchers', { ...form, amount_rial: parseFloat(form.amount_rial) || 0 })
      toast(r.message, 'ok'); setForm({ ...form, desc: '', amount_rial: '' }); refresh()
    } catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  const KT = { تعدیل: 'amb', دستمزد: 'sky', پیمان: 'vio' }
  return (
    <div className="grid2b">
      <Panel title="سندهای ثبت‌شده" sub={<Chip tone="vio">{fa(data.rows.length)} سند</Chip>}>
        <Table headers={['سند', 'نوع', 'شرح', 'مبلغ (ریال)', 'دوره', 'وضعیت']}
          rows={data.rows.map((v) => (
            <tr key={v.id}><td>{v.code}</td><td><Chip tone={KT[v.kind_fa]}>{v.kind_fa}</Chip></td><td>{v.desc}</td>
              <td>{faMoney(v.amount_rial)}</td><td>{v.period_code}</td><td><Chip tone="grn">{v.status_fa}</Chip></td></tr>
          ))} />
      </Panel>
      <div>
        <section className="formpanel gb">
          <h3>➕ ورودی جدید — سند تعدیل (به API ثبت می‌شود)</h3>
          <form className="formgrid" onSubmit={submit}>
            <div className="fgrp" style={{ gridColumn: '1/-1' }}><label>شرح سند</label>
              <input className="inp" value={form.desc} onChange={(e) => setForm({ ...form, desc: e.target.value })} placeholder="مثلاً اصلاح نرخ برداشت قطعه C2" /></div>
            <div className="fgrp"><label>مبلغ (ریال)</label>
              <input className="inp" value={form.amount_rial} onChange={(e) => setForm({ ...form, amount_rial: e.target.value })} placeholder="مثلاً ۱۵٬۰۰۰٬۰۰۰" /></div>
            <div className="fgrp"><label>مرجع</label>
              <select className="inp" value={form.period_code} onChange={(e) => setForm({ ...form, period_code: e.target.value })}>
                {data.periods.map((p) => <option key={p.code} value={p.code}>{p.code} ({p.name}){p.locked ? ' — قفل‌شده' : ''}</option>)}
              </select></div>
          </form>
          <button className="btn grad sm" style={{ marginTop: 14 }} onClick={submit}>ثبت سند تعدیل</button>
        </section>
        <Panel title="قاعده قفل دوره" style={{ marginTop: 16 }}>
          <p style={{ color: 'var(--mut)', fontSize: '.86rem' }}>
            پس از قفل دوره، هیچ ویرایشی روی کارکردهای همان دوره ممکن نیست؛ اصلاح فقط با «سند تعدیل» ثبت و در بهای تمام‌شده لحاظ می‌شود.
          </p>
          <div style={{ display: 'flex', gap: 8, marginTop: 12, flexWrap: 'wrap' }}>
            <Chip tone="grn">بازنویسی ممنوع ✅</Chip><Chip tone="vio">ردپای کامل در لاگ</Chip>
          </div>
        </Panel>
      </div>
    </div>
  )
}

function Reports() {
  const toast = useToast()
  const { data } = useViewData(() => api.get('/api/accountant/reports'))
  if (!data) return <Loading />
  const maxC = Math.max(...data.costs.map((c) => c.value))
  return (
    <div className="grid2b">
      <Panel title="روند فروش فصل (میلیون ریال)" sub={<Chip tone="vio">۹ هفته اخیر</Chip>}>
        <LineChart data={data.sales_trend} />
        <div className="legend"><span><i style={{ background: BAR_COLORS.grad }} />▲ {fa(38)}٪ رشد از ابتدای فصل</span></div>
      </Panel>
      <Panel title="هزینه‌ها به تفکیک دسته (فصل)" action={<button className="btn ghost sm" onClick={() => toast('خروجی اکسل در نسخه نمایشی غیرفعال است', 'info')}>📤 اکسل</button>}>
        {data.costs.map((c) => <Hbar key={c.label} label={c.label} value={c.value} max={maxC} display={fa(c.value)} color={BAR_COLORS[c.color]} />)}
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>ارقام به میلیون ریال • اجاره زمین در دسته «خدمات» لحاظ شده است.</p>
      </Panel>
    </div>
  )
}

function faMoney(n) { return fa(Number(n).toLocaleString('en-US').replace(/,/g, '٬')) }
