/* داشبورد کارگر — دستور کار امروز، ثبت کارکرد، دستمزد من */
import { useState } from 'react'
import { api } from '../api.js'
import { useToast, Kpi, Panel, Chip, Table, Loading, useViewData, fa, faMoney, Hbar, BAR_COLORS } from '../components/ui.jsx'

export default function WorkerDash({ view }) {
  if (view === 'log') return <Log />
  if (view === 'pay') return <Pay />
  return <Today />
}

function Today() {
  const toast = useToast()
  const { data } = useViewData(() => api.get('/api/worker/today'))
  if (!data) return <Loading />
  return (
    <>
      <div className="kpirow">{data.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <div className="grid2b">
        <Panel title="برنامه امروز" sub={<Chip tone="teal">قطعه A3 — انار ساوه</Chip>} className="gb">
          {data.tasks.map((t, i) => (
            <div className="projcard" key={i}>
              <div className="pr1"><h4>{t.title}</h4><Chip tone={t.chip_tone}>{t.chip}</Chip></div>
              <div className="meta">{t.meta}</div>
              <div className="pbar"><i style={{ width: `${t.progress}%` }} /></div>
            </div>
          ))}
          <div style={{ display: 'flex', gap: 10, marginTop: 14, flexWrap: 'wrap' }}>
            <button className="btn grad sm" onClick={() => toast('شروع کار شما ثبت شد — ۰۶:۰۲', 'ok')}>▶ شروع کار</button>
            <button className="btn outline sm" onClick={() => toast('پایان کار ثبت شد — منتظر تأیید سرپرست', 'info')}>⏹ پایان کار</button>
          </div>
        </Panel>
        <Panel title="هم‌تیمی‌های امروز">
          <Table headers={['نام', 'وظیفه', 'وضعیت']}
            rows={data.teammates.map((m, i) => (
              <tr key={i}><td>{m.name}</td><td>{m.task}</td>
                <td><Chip tone={m.status_fa === 'در جریان' ? 'grn' : m.status_fa.includes('انتظار') ? 'amb' : 'sky'}>{m.status_fa}</Chip></td></tr>
            ))} />
        </Panel>
      </div>
    </>
  )
}

function Log() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/worker/worklogs'))
  const [form, setForm] = useState({ kind: 'daily', amount: '۱ روز', note: '' })
  const submit = async (e) => {
    e.preventDefault()
    try { const r = await api.post('/api/worker/worklogs', form); toast(r.message, 'ok'); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }
  return (
    <div className="grid2b">
      <section className="formpanel gb">
        <h3>➕ ورودی جدید — ثبت کارکرد امروز (به API ثبت می‌شود)</h3>
        <form className="formgrid" onSubmit={submit}>
          <div className="fgrp"><label>تاریخ</label><input className="inp" value="۲۵ آذر ۱۴۰۵" readOnly style={{ opacity: .7 }} /></div>
          <div className="fgrp"><label>نوع فعالیت</label>
            <select className="inp" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              <option value="daily">روزمزد — برداشت</option><option value="piece">مقداری — سورت/بسته‌بندی</option><option value="machine">ساعتی — انتقال</option>
            </select></div>
          <div className="fgrp"><label>مقدار / ساعت</label><input className="inp" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} /></div>
          <div className="fgrp"><label>توضیح (اختیاری)</label><input className="inp" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} placeholder="مثلاً ردیف ۴" /></div>
        </form>
        <button className="btn grad sm" style={{ marginTop: 14 }} onClick={submit}>ثبت و ارسال برای تأیید</button>
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>کارکرد ثبت‌شده پس از تأیید سرپرست وارد دستمزد دوره می‌شود.</p>
      </section>
      <Panel title="سابقه کارکرد من">
        {data ? (
          <Table headers={['تاریخ', 'فعالیت', 'مقدار', 'مبلغ (ریال)', 'وضعیت']}
            rows={data.rows.map((l) => (
              <tr key={l.id}><td>{l.date_jalali}</td><td>{l.activity}</td><td>{l.amount}</td><td>{faMoney(l.total_rial)}</td>
                <td><Chip tone={l.status === 'approved' ? 'grn' : 'amb'}>{l.status_fa}</Chip></td></tr>
            ))} />
        ) : <Loading />}
      </Panel>
    </div>
  )
}

function Pay() {
  const { data } = useViewData(() => api.get('/api/worker/pay'))
  if (!data) return <Loading />
  return (
    <>
      <div className="sumrow">
        {data.sums.map((s, i) => (
          <div className="sumcard glass" key={i}><b style={{ color: s.tone === 'grn' ? 'var(--grn)' : s.tone === 'amb' ? 'var(--amb)' : undefined }}>{s.value}</b><span>{s.label}</span></div>
        ))}
      </div>
      <div className="grid2b">
        <Panel title="تفکیک دستمزد دوره">
          {data.split.map((s) => <Hbar key={s.label} label={s.label} value={s.value} max={11} display={fa(s.value)} color={BAR_COLORS[['teal', 'sky'][data.split.indexOf(s)]]} />)}
          <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 10 }}>ارقام به میلیون ریال — پس از قفل دوره، اصلاح فقط با سند تعدیل انجام می‌شود.</p>
        </Panel>
        <Panel title="پرداخت‌های قبلی" sub={<Chip tone="grn">بدون بازنویسی ✅</Chip>}>
          <Table headers={['دوره', 'مبلغ (ریال)', 'تاریخ پرداخت', 'وضعیت']}
            rows={data.history.map((h, i) => (
              <tr key={i}><td>{h.period}</td><td>{h.amount}</td><td>{h.date}</td><td><Chip tone="grn">{h.status_fa}</Chip></td></tr>
            ))} />
        </Panel>
      </div>
    </>
  )
}
