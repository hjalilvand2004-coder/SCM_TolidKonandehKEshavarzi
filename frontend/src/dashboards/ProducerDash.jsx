/* داشبورد تولیدکننده / مدیر مزرعه — داشبورد، زمین، کارکرد، برداشت، فروشگاه، گزارش */
import { useState } from 'react'
import { api } from '../api.js'
import { useToast, Kpi, Panel, Chip, Table, Loading, useViewData, fa, faMoney, Hbar, Stackbar, BarChart, Donut, Lineage, LineChart, BAR_COLORS } from '../components/ui.jsx'

const WO_TONE = { pending: 'amb', running: 'sky', done: 'grn' }
const ORD_TONE = { pending_payment: 'amb', processing: 'pink', shipping: 'sky', delivered: 'grn', return_requested: 'amb' }

export default function ProducerDash({ view }) {
  if (view === 'land') return <Land />
  if (view === 'labor') return <Labor />
  if (view === 'harvest') return <Harvest />
  if (view === 'shop') return <Shop />
  if (view === 'reports') return <Reports />
  return <Home />
}

function Home() {
  const { data } = useViewData(() => api.get('/api/producer/dashboard'))
  if (!data) return <Loading />
  const kpis = data.kpis.map((k) => ({ ...k, dec: k.label.includes('موجودی') ? 1 : 0 }))
  return (
    <>
      <div className="kpirow">{kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <div className="grid2">
        <Panel title="برداشت هفتگی (تن)" sub={<Chip tone="vio">آذر ۱۴۰۵</Chip>}>
          <BarChart data={data.weekly} />
        </Panel>
        <Panel title="سهم کانال فروش" sub="۸ روز گذشته">
          <Donut slices={data.donut} center={`${fa(62)}٪`} sublabel="فروشگاه اختصاصی" />
        </Panel>
      </div>
      <div className="grid2b">
        <Panel title="پرونده‌های فعال تولید" >
          {data.projects.map((p, i) => (
            <div className="projcard" key={i}>
              <div className="pr1"><h4>قطعه {p.code} — {p.title}</h4><Chip tone={p.status === 'برداشت' ? 'pink' : p.status === 'گلدهی' ? 'vio' : 'grn'}>{p.status}</Chip></div>
              <div className="meta">{p.farm} • پیشرفت {fa(p.progress)}٪</div>
              <div className="pbar"><i style={{ width: `${p.progress}%`, background: BAR_COLORS[i % 2 ? 'vio' : 'grn'] }} /></div>
            </div>
          ))}
        </Panel>
        <Panel title="🤖 دستیار وضعیت تولید و تأیین" sub={<Chip tone="grn">فقط پیشنهاد</Chip>} className="assist gb">
          <div className="q">«{data.assistant.question}»</div>
          <div className="a">{data.assistant.answer}</div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {data.assistant.refs.map((r, i) => <Chip key={i} tone={['vio', 'grn', 'sky'][i]}>{r}</Chip>)}
          </div>
        </Panel>
      </div>
    </>
  )
}

function Land() {
  const toast = useToast()
  const { data: wo, refresh } = useViewData(() => api.get('/api/producer/workorders'))
  const { data: plots } = useViewData(() => api.get('/api/producer/plots'))
  const [form, setForm] = useState({ op_type: 'برداشت', plot_code: 'A3', date_jalali: '۲۹ آذر', crew: '۵ نفر' })

  const approve = async (code) => {
    // تأیید دستور کار: ثبت رویداد لاگ — در نسخه نمایشی وضعیت محلی تغییر می‌کند
    toast(`دستور کار ${code} تأیید شد`, 'ok')
  }
  const submit = async (e) => {
    e.preventDefault()
    try {
      const r = await api.post('/api/producer/workorders', form)
      toast(r.message, 'ok'); refresh()
    } catch (err) { toast(err.message, 'warn') }
  }

  return (
    <>
      <div className="grid2b">
        <Panel title="دستور کارهای فصل" sub={<Chip tone="vio">فصل پاییز ۱۴۰۵</Chip>}>
          {wo ? (
            <Table headers={['کد', 'عملیات', 'قطعه', 'تاریخ', 'نیرو', 'وضعیت', '']}
              rows={wo.workorders.map((w) => (
                <tr key={w.code}><td>{w.code}</td><td>{w.op_type}</td><td>{w.plot_code}</td><td>{w.date_jalali}</td><td>{w.crew}</td>
                  <td><Chip tone={WO_TONE[w.status]}>{w.status_fa}</Chip></td>
                  <td>{w.status === 'pending' ? <button className="okbtn" onClick={() => approve(w.code)}>تأیید</button> : <span className="no">—</span>}</td></tr>
              ))} />
          ) : <Loading />}
        </Panel>
      </div>
      <div className="grid2b">
        <section className="formpanel gb">
          <h3>📝 ورودی جدید — ثبت دستور کار (به API ثبت می‌شود)</h3>
          <form className="formgrid" onSubmit={submit}>
            <div className="fgrp"><label>نوع عملیات</label>
              <select className="inp" value={form.op_type} onChange={(e) => setForm({ ...form, op_type: e.target.value })}>
                {['برداشت', 'آبیاری', 'سم‌پاشی', 'تغذیه (کود)', 'هرس'].map((o) => <option key={o}>{o}</option>)}
              </select></div>
            <div className="fgrp"><label>قطعه</label>
              <select className="inp" value={form.plot_code} onChange={(e) => setForm({ ...form, plot_code: e.target.value })}>
                {(plots?.plots || []).map((p) => <option key={p.code} value={p.code}>{p.code} — {p.title}</option>)}
              </select></div>
            <div className="fgrp"><label>تاریخ (شمسی)</label>
              <input className="inp" value={form.date_jalali} onChange={(e) => setForm({ ...form, date_jalali: e.target.value })} /></div>
            <div className="fgrp"><label>نیروی موردنیاز</label>
              <input className="inp" value={form.crew} onChange={(e) => setForm({ ...form, crew: e.target.value })} /></div>
          </form>
          <button className="btn grad sm" style={{ marginTop: 14 }} onClick={submit}>➕ افزودن دستور کار</button>
        </section>
        <Panel title="پرونده‌ها و پیشرفت">
          {(plots?.plots || []).map((p, i) => (
            <div className="hbar" key={p.code}>
              <span className="hl">{p.code} — {p.title}</span>
              <div className="htrack"><i style={{ width: `${p.progress}%`, background: BAR_COLORS[['grn', 'sky', 'grad', 'pink'][i % 4]] }} /></div>
              <span className="hv">{fa(p.progress)}٪</span>
            </div>
          ))}
        </Panel>
      </div>
    </>
  )
}

function Labor() {
  const toast = useToast()
  const { data, refresh } = useViewData(() => api.get('/api/producer/labor'))
  const approve = async (id) => {
    try {
      const r = await api.post(`/api/producer/worklogs/${id}/approve`)
      toast(r.message, 'ok'); refresh()
    } catch (err) { toast(err.message, 'warn') }
  }
  if (!data) return <Loading />
  const k = data.sums
  return (
    <>
      <div className="sumrow">
        {[['ساعت ثبت‌شده', fa(k.hours)], ['روز کارکرد تأییدشده', fa(k.approved_days)], ['ساعت تراکتور (پیمان)', fa(k.machine_hours)], ['در انتظار تأیید', fa(k.pending), 'var(--amb)'], ['جمع دستمزد دوره (ریال)', faMoney(k.total_rial), 'var(--grn)']].map(([l, v, c]) => (
          <div className="sumcard glass" key={l}><b style={{ color: c }}>{v}</b><span>{l}</span></div>
        ))}
      </div>
      <Panel title="سابقه کارکرد دوره" sub={<Chip tone="amb">{fa(k.pending)} قلم در انتظار</Chip>}>
        <Table headers={['کارگر', 'نوع', 'فعالیت', 'مقدار', 'نرخ (ریال)', 'مبلغ (ریال)', 'وضعیت', '']}
          rows={data.rows.map((l) => (
            <tr key={l.id}><td>{l.worker}</td><td><Chip tone={{ daily: 'sky', piece: 'vio', machine: 'amb' }[l.kind]}>{l.kind_fa}</Chip></td>
              <td>{l.activity}</td><td>{l.amount}</td><td>{faMoney(l.rate_rial)}</td><td>{faMoney(l.total_rial)}</td>
              <td><Chip tone={l.status === 'approved' ? 'grn' : 'amb'}>{l.status_fa}</Chip></td>
              <td>{l.status === 'pending' ? <button className="okbtn" onClick={() => approve(l.id)}>تأیید</button> : <span className="no">—</span>}</td></tr>
          ))} />
      </Panel>
    </>
  )
}

function Harvest() {
  const { data } = useViewData(() => api.get('/api/producer/batches'))
  if (!data) return <Loading />
  const g = data.grades
  return (
    <>
      <div className="batchgrid">
        {data.batches.map((b) => (
          <div className={`bcard glass ${b.grade === 'درجه یک' ? 'gb' : ''}`} key={b.code}>
            <div className="bh"><b>{b.code}</b><Chip tone={{ 'درجه یک': 'grn', 'درجه دو': 'vio', 'ویژه': 'amb' }[b.grade] || 'sky'}>{b.grade}</Chip></div>
            <div className="bm">{b.product} • قطعه {b.plot_code}<br />وزن خالص: <b style={{ color: 'var(--pink2)' }}>{fa(b.weight_kg)} کیلو</b><br />برداشت: {b.harvest_date}</div>
            <div style={{ marginTop: 10 }}><Chip tone={b.status === 'آزاد' ? 'grn' : 'amb'}>{b.status}</Chip></div>
          </div>
        ))}
      </div>
      <Panel title="خط رهگیری — سفارش SO-219" sub={<Chip tone="grn">تحویل‌شده</Chip>}>
        <Lineage nodes={[{ a: 'قطعه مبدأ', b: data.lineage.nodes[0] }, { a: 'بچ اولیه', b: data.lineage.nodes[1] }, { a: 'سورت', b: data.lineage.nodes[2] }, { a: 'بسته‌بندی', b: data.lineage.nodes[3] }, { a: 'سفارش', b: data.lineage.nodes[4] }]} />
      </Panel>
      <div className="grid2b" style={{ marginTop: 16 }}>
        <Panel title="برداشت به تفکیک درجه (تن)">
          {g.map((x) => <Hbar key={x.label} label={x.label} value={x.value} max={550} display={fa(x.value)} color={BAR_COLORS[['grn', 'vio', 'amb'][g.indexOf(x)]]} />)}
        </Panel>
        <Panel title="ضایعات و کیفیت" sub={<Chip tone="grn">▲ بهبود ۰٫۶٪</Chip>}>
          <div className="sumrow" style={{ gridTemplateColumns: '1fr 1fr' }}>
            <div className="sumcard"><b style={{ color: 'var(--grn)' }}>{fa('۳٫۸')}٪</b><span>ضایعات فصل</span></div>
            <div className="sumcard"><b className="gradtext">{fa(94)}٪</b><span>انطباق درجه</span></div>
          </div>
          <p style={{ color: 'var(--mut)', fontSize: '.84rem' }}>ضایعات عمدتاً در مرحله سورت قطعه B1 ثبت شده است؛ پیشنهاد بازبینی استاندارد سم‌پاشی هفته ۱۴.</p>
        </Panel>
      </div>
    </>
  )
}

function Shop() {
  const toast = useToast()
  const { data } = useViewData(() => api.get('/api/producer/orders'))
  if (!data) return <Loading />
  return (
    <Panel title="سفارش‌های اخیر — دو کانال" sub={<Chip tone="vio">رزرو مشترک فعال ✅</Chip>}>
      <Table headers={['شماره', 'خریدار', 'کانال', 'قلم', 'مبلغ (ریال)', 'وضعیت']}
        rows={data.orders.map((o) => (
          <tr key={o.code}><td>{o.code}</td><td>{o.buyer}</td>
            <td><Chip tone={o.channel === 'shop' ? 'pink' : 'vio'}>{o.channel === 'shop' ? 'فروشگاه' : 'بازار خرد'}</Chip></td>
            <td>{o.items}</td><td>{faMoney(o.total_rial)}</td>
            <td><Chip tone={ORD_TONE[o.status]}>{o.status_fa}</Chip></td></tr>
        ))} />
    </Panel>
  )
}

function Reports() {
  const toast = useToast()
  const { data } = useViewData(() => api.get('/api/producer/reports'))
  if (!data) return <Loading />
  const maxC = Math.max(...data.costs_a3.map((c) => c.value))
  return (
    <>
      <div className="kpirow">{data.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <div className="grid2b">
        <Panel title="بهای تمام‌شده قطعه A3 (میلیون ریال)" sub={<Chip tone="vio">تأییدشده</Chip>}>
          {data.costs_a3.map((c) => <Stackbar key={c.label} label={c.label} value={c.value} max={118} color={BAR_COLORS[c.color]} display={`${fa(c.value)} م`} />)}
          <p style={{ fontSize: '.76rem', color: 'var(--mut2)', marginTop: 12 }}>اجاره زمین (CL-1405-۰۱۲) در سهم دوره پرونده لحاظ شده است.</p>
        </Panel>
        <Panel title="🤖 تحلیل هوشمند — ریسک فروش" sub={<Chip tone="grn">فقط پیشنهاد</Chip>} className="gb">
          {data.risks.map((r, i) => (
            <div className="projcard" key={i}><div className="pr1"><h4>{r.title}</h4><Chip tone={i ? 'red' : 'amb'}>{r.chip}</Chip></div><div className="meta">{r.meta}</div></div>
          ))}
        </Panel>
      </div>
      <Panel title="روند فروش دو کانال (میلیون ریال)" sub={<Chip tone="vio">۹ هفته اخیر</Chip>} action={<button className="btn ghost sm" onClick={() => toast('خروجی اکسل در نسخه نمایشی غیرفعال است', 'info')}>📤 اکسل</button>}>
        <LineChart data={data.sales_trend} />
        <div className="legend"><span><i style={{ background: BAR_COLORS.grad }} />▲ {fa(38)}٪ رشد از ابتدای فصل</span></div>
      </Panel>
    </>
  )
}
