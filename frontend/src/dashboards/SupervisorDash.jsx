/* داشبورد سرپرست برداشت — برنامه، تیم‌ها، تأیید، کیفیت */
import { useState } from 'react'
import { api } from '../api.js'
import { useToast, Kpi, Panel, Chip, Table, Loading, useViewData, fa, Ring } from '../components/ui.jsx'

const HP_TONE = { running: 'sky', pending: 'amb', done: 'grn' }

export default function SupervisorDash({ view }) {
  if (view === 'teams') return <Teams />
  if (view === 'approve') return <Approvals />
  if (view === 'quality') return <Quality />
  return <Plan />
}

function Plan() {
  const { data } = useViewData(() => api.get('/api/supervisor/plan'))
  if (!data) return <Loading />
  return (
    <>
      <div className="kpirow">{data.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <Panel title="برنامه روزها" sub={<Chip tone="vio">قابل تأیید فقط برای این نقش</Chip>}>
        <Table headers={['روز', 'قطعه', 'محصول', 'حجم هدف', 'نیرو', 'ساعت', 'وضعیت']}
          rows={data.plan.map((h, i) => (
            <tr key={i}><td>{h.day}</td><td>{h.plot_code}</td><td>{h.plot_title}</td><td>{fa(h.target_ton)} تن</td>
              <td>{fa(h.crew_count)} نفر</td><td>{h.hours}</td>
              <td><Chip tone={HP_TONE[h.status]}>{h.status_fa}</Chip></td></tr>
          ))} />
      </Panel>
    </>
  )
}

function Teams() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/supervisor/teams'))
  const [form, setForm] = useState({ name: '', plot_code: 'A3', members: 4, shift: 'صبح (۰۶–۱۴)' })
  const submit = async (e) => {
    e.preventDefault()
    if (!form.name.trim()) { toast('نام تیم را وارد کنید', 'warn'); return }
    try { const r = await api.post('/api/supervisor/teams', form); toast(r.message, 'ok'); setForm({ ...form, name: '' }); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  return (
    <>
      <Panel title="ظرفیت تیم‌ها" sub={<Chip tone="sky">حلقه = نیروی تأییدشده از لازم</Chip>}>
        <div className="ringbox">
          {data.teams.map((t) => (
            <Ring key={t.id} pct={(t.members / t.needed) * 100} label={`${t.name} — قطعه ${t.plot_code}`}
              sub={`${fa(t.members)} از ${fa(t.needed)} نیرو تأییدشده${t.members < t.needed * 0.5 ? ' — کمبود جدی' : ''}`} />
          ))}
        </div>
      </Panel>
      <section className="formpanel gb" style={{ marginTop: 16 }}>
        <h3>➕ ورودی جدید — ثبت تیم برداشت (به API ثبت می‌شود)</h3>
        <form className="formgrid" onSubmit={submit}>
          <div className="fgrp"><label>نام تیم</label><input className="inp" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="مثلاً تیم د" /></div>
          <div className="fgrp"><label>قطعه هدف</label>
            <select className="inp" value={form.plot_code} onChange={(e) => setForm({ ...form, plot_code: e.target.value })}>
              {['A3', 'B1', 'C2', 'D1'].map((c) => <option key={c}>{c}</option>)}
            </select></div>
          <div className="fgrp"><label>تعداد نیرو</label><input className="inp" value={form.members} onChange={(e) => setForm({ ...form, members: e.target.value })} /></div>
          <div className="fgrp"><label>شیفت</label>
            <select className="inp" value={form.shift} onChange={(e) => setForm({ ...form, shift: e.target.value })}>
              <option>صبح (۰۶–۱۴)</option><option>عصر (۱۴–۲۲)</option>
            </select></div>
        </form>
        <button className="btn grad sm" style={{ marginTop: 14 }} onClick={submit}>ثبت و درج در برنامه</button>
      </section>
    </>
  )
}

function Approvals() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/supervisor/approvals'))
  const approve = async (id) => {
    try { const r = await api.post(`/api/supervisor/worklogs/${id}/approve`); toast(r.message, 'ok'); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }
  const approveAll = async () => {
    try { const r = await api.post('/api/supervisor/worklogs/approve-all'); toast(r.message, 'ok'); refresh() }
    catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  const s = data.sums
  return (
    <>
      <div className="sumrow">
        {[['در انتظار تأیید من', fa(s.pending), 'var(--amb)'], ['تأییدشده', fa(s.approved)], ['رد‌شده (با دلیل مستند)', fa(s.rejected)], ['روز-نفر دوره', fa(s.day_person)]].map(([l, v, c]) => (
          <div className="sumcard glass" key={l}><b style={{ color: c }}>{v}</b><span>{l}</span></div>
        ))}
      </div>
      <Panel title="صف تأیید" action={<button className="btn grad sm" onClick={approveAll}>تأیید همه ✅</button>}>
        <Table headers={['کارگر', 'فعالیت', 'مقدار', 'وضعیت', '']}
          rows={data.rows.map((l) => (
            <tr key={l.id}><td>{l.worker}</td><td>{l.activity}</td><td>{l.amount}</td>
              <td><Chip tone="amb">در انتظار</Chip></td>
              <td><button className="okbtn" onClick={() => approve(l.id)}>تأیید</button></td></tr>
          ))} empty="همه کارکردها تأیید شده است ✅" />
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>رد کارکرد فقط با دلیل مستند ممکن است و در لاگ ثبت می‌شود.</p>
      </Panel>
    </>
  )
}

function Quality() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/supervisor/sorts'))
  const [form, setForm] = useState({ batch_code: '', grade: 'درجه یک', weight_kg: '', packaging: 'PK-036' })
  const submit = async (e) => {
    e.preventDefault()
    if (!form.batch_code) { toast('بچ را انتخاب کنید', 'warn'); return }
    try {
      const r = await api.post('/api/supervisor/sorts', { ...form, weight_kg: parseFloat(form.weight_kg) || 300 })
      toast(r.message, 'ok'); refresh()
    } catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  const G = { 'درجه یک': 'grn', 'درجه دو': 'vio', 'صناعتی': 'amb', 'ویژه': 'amb' }
  return (
    <div className="grid2b">
      <section className="formpanel gb">
        <h3>➕ ورودی جدید — ثبت سورت بچ (به API ثبت می‌شود)</h3>
        <form className="formgrid" onSubmit={submit}>
          <div className="fgrp"><label>بچ</label>
            <select className="inp" value={form.batch_code} onChange={(e) => setForm({ ...form, batch_code: e.target.value })}>
              <option value="">— انتخاب کنید —</option>
              {data.batches.map((b) => <option key={b.code} value={b.code}>{b.label}</option>)}
            </select></div>
          <div className="fgrp"><label>درجه کیفی</label>
            <select className="inp" value={form.grade} onChange={(e) => setForm({ ...form, grade: e.target.value })}>
              {['درجه یک', 'درجه دو', 'صناعتی'].map((g) => <option key={g}>{g}</option>)}
            </select></div>
          <div className="fgrp"><label>وزن خالص (کیلو)</label><input className="inp" value={form.weight_kg} onChange={(e) => setForm({ ...form, weight_kg: e.target.value })} placeholder="مثلاً ۳۰۰" /></div>
          <div className="fgrp"><label>بسته‌بندی</label>
            <select className="inp" value={form.packaging} onChange={(e) => setForm({ ...form, packaging: e.target.value })}>
              <option>PK-036</option><option>PK-037</option><option>بدون بسته‌بندی</option>
            </select></div>
        </form>
        <button className="btn grad sm" style={{ marginTop: 14 }} onClick={submit}>ثبت نتیجه سورت</button>
        <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>ثبت سورت، موجودی قابل فروش همان بچ را به‌روزرسانی می‌کند.</p>
      </section>
      <Panel title="آخرین سورت‌ها" sub={<Chip tone="grn">انطباق {fa(94)}٪</Chip>}>
        <Table headers={['بچ', 'درجه', 'وزن خالص', 'بسته‌بندی', 'وضعیت']}
          rows={data.sorts.map((s) => (
            <tr key={s.id}><td>{s.batch_code}</td><td><Chip tone={G[s.grade]}>{s.grade}</Chip></td>
              <td>{fa(s.weight_kg)} کیلو</td><td>{s.packaging}</td>
              <td><Chip tone={s.status_fa.includes('تازه') ? 'sky' : 'grn'}>{s.status_fa}</Chip></td></tr>
          ))} />
      </Panel>
    </div>
  )
}
