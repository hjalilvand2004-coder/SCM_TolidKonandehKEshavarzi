/* عملیات و مالی — طرف‌ها، قرارداد CLM، خرید، انبار، دفتر، حقوق، کانال‌ها، رویدادها (SRS ۰٫۴) */
import { useState } from 'react'
import { api } from '../api.js'
import { Chip, Panel, Table, Loading, fa, faMoney, useToast, useViewData } from '../components/ui.jsx'

const TABS = [
  ['parties', 'طرف‌های تجاری', '🤝'],
  ['contracts', 'قرارداد CLM', '📜'],
  ['procurement', 'خرید و تأمین', '🛒'],
  ['inventory', 'انبار و بچ‌ها', '📦'],
  ['ledger', 'دفتر و اسناد', '📚'],
  ['payroll', 'حقوق و پیمان', '🧾'],
  ['channels', 'کانال‌های فروش', '🏬'],
  ['events', 'رویدادهای اتصال', '🔗'],
]
const ROLE_TABS = {
  admin: null,  // همه
  producer: ['parties', 'contracts', 'procurement', 'inventory', 'channels', 'events'],
  accountant: ['parties', 'procurement', 'ledger', 'payroll', 'events'],
  supervisor: ['inventory', 'contracts'],
}
const PO_ST = { 'درخواست': 'vio', 'استعلام': 'sky', 'سفارش داده شد': 'sky', 'دریافت جزئی': 'amb', 'دریافت کامل': 'grn', 'پرداخت شد': 'grn' }

export default function Ops({ role }) {
  const allowed = ROLE_TABS[role]  // null = همه
  const tabs = allowed ? TABS.filter(([k]) => allowed.includes(k)) : TABS
  const [tab, setTab] = useState(tabs[0]?.[0])
  const toast = useToast()
  return (
    <>
      <div className="optabs">
        {tabs.map(([k, label, em]) => (
          <button key={k} className={`optab ${tab === k ? 'on' : ''}`} onClick={() => setTab(k)}>
            <span>{em}</span>{label}
          </button>
        ))}
      </div>
      {tab === 'parties' && <Parties canEdit={role === 'admin' || role === 'producer'} />}
      {tab === 'contracts' && <Contracts />}
      {tab === 'procurement' && <Procurement canEdit={role === 'admin' || role === 'producer'} toast={toast} />}
      {tab === 'inventory' && <Inv />}
      {tab === 'ledger' && <Ledger />}
      {tab === 'payroll' && <Payroll />}
      {tab === 'channels' && <Channels />}
      {tab === 'events' && <Events />}
    </>
  )
}

function Parties({ canEdit }) {
  const { data, refresh } = useViewData(() => api.get('/api/ops/parties'))
  const [name, setName] = useState('')
  const toast = useToast()
  if (!data) return <Loading />
  const add = async () => {
    try {
      const r = await api.post('/api/ops/parties', { name, roles: 'تأمین‌کننده' })
      toast(r.message, 'grn'); setName(''); refresh()
    } catch (e) { toast(e.message, 'amb') }
  }
  return (
    <Panel title="🤝 پرونده طرف‌های تجاری — هر طرف، چند نقش" sub={<Chip tone="vio">OPS-01</Chip>}>
      {canEdit && (
        <div className="inlineform">
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="نام شخص یا شرکت…" />
          <button className="okbtn" onClick={add} disabled={!name.trim()}>ایجاد پرونده</button>
        </div>
      )}
      <Table headers={['کد', 'نام', 'نوع', 'نقش‌ها', 'موبایل', 'امتیاز', 'مدارک']}
        rows={data.rows.map((p) => (
          <tr key={p.id}><td>{p.code}</td><td>{p.name}</td><td>{p.kind_fa}</td><td>{p.roles || '—'}</td>
            <td>{p.phone || '—'}</td><td>{fa(p.rating)}٪</td><td><Chip tone="grn">{p.docs_status}</Chip></td></tr>
        ))} />
    </Panel>
  )
}

function Contracts() {
  const { data } = useViewData(() => api.get('/api/ops/contracts'))
  const { data: clm, refresh: refreshClm } = useViewData(() => api.get('/api/ops/contracts/clm/status'))
  const [syncing, setSyncing] = useState(false)
  const [live, setLive] = useState(null)
  const toast = useToast()
  const syncNow = async () => {
    setSyncing(true)
    try { const r = await api.post('/api/ops/contracts/clm/sync'); setLive(r); toast(r.connected ? `همگام‌سازی موفق — ${r.files_total} پرونده از CLM` : r.error, r.connected ? 'grn' : 'amb'); refreshClm() }
    catch (e) { toast(e.message, 'amb') }
    setSyncing(false)
  }
  const testConn = async () => {
    try { const r = await api.post('/api/ops/contracts/clm/test'); toast(r.message, r.ok ? 'grn' : 'amb') }
    catch (e) { toast(e.message, 'amb') }
  }
  if (!data) return <Loading />
  const clmRows = (live?.connected ? live.mapped : null) || []
  const clmAlerts = (live?.connected ? live.alerts : null) || []
  return (
    <>
      <Panel title="🔗 اتصال به سامانه مدیریت قراردادها (CLM — پورت 8072)" sub={<Chip tone="vio">فصل ۸ SRS — اتصال واقعی</Chip>}
        action={<div style={{ display: 'flex', gap: 8 }}>
          <button className="okbtn sm" onClick={testConn}>تست اتصال</button>
          <button className="okbtn sm" disabled={syncing} onClick={syncNow}>{syncing ? 'در حال همگام‌سازی…' : 'همگام‌سازی زنده'}</button>
        </div>}>
        {clm && (
          <div className="wnote">آدرس: {clm.base_url} • آخرین همگام‌سازی موفق: <b>{clm.last_sync}</b> • پرونده‌های نگاشت‌شده: {fa(clm.synced_contracts)} — {clm.note}</div>
        )}
        {clmRows.map((m, i) => (
          <div className="clmcard" key={i}>
            <div className="c1"><b>{m.clm_file}</b><span>{m.title}</span><Chip tone={m.clm_status === 'فعال' ? 'grn' : 'vio'}>{m.clm_status}</Chip>
              <Chip tone={m.risk_level === 'بالا' || m.risk_level === 'بحرانی' ? 'amb' : 'sky'}>ریسک {m.risk_level}</Chip></div>
            <div className="stage8">{Array.from({ length: m.stages_total || 8 }).map((_, si) => (
              <span key={si} className={si < (m.stage_index || 0) ? 'done' : ''} />))}
            </div>
            <div className="c2">طرف: {m.counterparty} • مبلغ: {faMoney(m.amount_rial)} ریال • پایان: {m.end_date} • نسخه‌ها: {fa(m.versions || 0)} • تعهد معوق: {fa(m.obligations_overdue || 0)} • ↔ قرارداد محلی: {m.our_contract}</div>
            {m.drift && <div className="clmalert">⚖️ {m.drift}</div>}
          </div>
        ))}
        {clmAlerts.map((a, i) => (
          <div className={`clmalert ${a.level === 'بحرانی' ? 'crit' : ''}`} key={`al-${i}`}>
            {a.level === 'بحرانی' ? '🔴' : '🟡'} [{a.kind}] {a.title} — {a.detail} {a.due_date ? `(سررسید: ${a.due_date})` : ''}
          </div>
        ))}
        {live && !live.connected && <div className="clmalert crit">🔌 {live.error} — {live.note}</div>}
        {!live && !clm?.synced_contracts && <div className="wnote">هنوز همگام‌سازی زنده انجام نشده — با «تست اتصال» و سپس «همگام‌سازی زنده» وضعیت واقعی قراردادها را از CLM بگیرید.</div>}
      </Panel>
      <Panel title="📜 قراردادها — هشت مرحله CLM، فقط نسخه معتبر" sub={<Chip tone="vio">OPS-03</Chip>}>
      {data.rows.map((c) => (
        <div className="contractcard" key={c.code}>
          <div className="c1"><b>{c.code}</b><Chip tone="vio">{c.kind}</Chip><Chip tone="grn">نسخه {fa(c.version)}</Chip>
            {c.clm_code && c.clm_code !== '' && <Chip tone="sky">CLM: {c.clm_code}</Chip>}</div>
          <div className="cstages">
            {data.stages.map((s, i) => (
              <span key={s} className={`stage ${i <= c.stage_index ? 'done' : ''}`}>{s}</span>
            ))}
          </div>
          <div className="c2">طرف: {c.party} • اثر از {c.effective_date} • اقساط {fa(c.installments)} • ضمانت {faMoney(c.deposit_rial)} ریال • تمدید: {c.renew_due}</div>
          {c.drift_note !== '—' && <div className="c3">⚠️ اختلاف با قرارداد منبع: {c.drift_note} — برای رسیدگی مشخص شده است</div>}
        </div>
      ))}
    </Panel>
    </>
  )
}

function Procurement({ canEdit, toast }) {
  const { data, refresh } = useViewData(() => api.get('/api/ops/purchase-orders'))
  const { data: parties } = useViewData(() => api.get('/api/ops/parties'))
  const { data: mats } = useViewData(() => api.get('/api/ops/materials'))
  const [form, setForm] = useState({ party_code: 'PRT-12', material_code: 'MAT-21', qty: 500, unit_price_rial: 9500 })
  if (!data) return <Loading />
  const create = async () => {
    try {
      const r = await api.post('/api/ops/purchase-orders', {
        party_code: form.party_code, cycle_code: 'CYC-1405-A3',
        lines: [{ material_code: form.material_code, qty: Number(form.qty), unit_price_rial: Number(form.unit_price_rial) }],
      })
      toast(r.message, 'grn'); refresh()
    } catch (e) { toast(e.message, 'amb') }
  }
  return (
    <>
      <Panel title="🛒 سفارش‌های خرید — تطبیق سه‌طرفه پیش از پرداخت" sub={<Chip tone="vio">OPS-04</Chip>}>
        {canEdit && parties && mats && (
          <div className="inlineform wrap">
            <select value={form.party_code} onChange={(e) => setForm({ ...form, party_code: e.target.value })}>
              {parties.rows.map((p) => <option key={p.code} value={p.code}>{p.name}</option>)}
            </select>
            <select value={form.material_code} onChange={(e) => setForm({ ...form, material_code: e.target.value })}>
              {mats.rows.map((m) => <option key={m.code} value={m.code}>{m.name}</option>)}
            </select>
            <input type="number" value={form.qty} onChange={(e) => setForm({ ...form, qty: e.target.value })} title="مقدار" />
            <input type="number" value={form.unit_price_rial} onChange={(e) => setForm({ ...form, unit_price_rial: e.target.value })} title="قیمت واحد (ریال)" />
            <button className="okbtn" onClick={create}>درخواست خرید از برنامه تولید</button>
          </div>
        )}
        {data.rows.map((po) => (
          <div className="pocard" key={po.code}>
            <div className="p1"><b>{po.code}</b> — {po.party}<Chip tone={PO_ST[po.status] || 'vio'}>{po.status}</Chip>
              <Chip tone={po.three_way === 'تطبیق شده' ? 'grn' : 'amb'}>{po.three_way}</Chip></div>
            <Table headers={['کالا', 'مقدار', 'قیمت واحد', 'دریافت‌شده', 'مغایرت']}
              rows={po.lines.map((l, i) => (
                <tr key={i}><td>{l.desc}</td><td>{fa(l.qty)} {l.unit}</td><td>{faMoney(l.unit_price_rial)}</td>
                  <td>{fa(l.received_qty)}</td><td>{l.mismatch !== '—' ? <Chip tone="amb">{l.mismatch}</Chip> : '—'}</td></tr>
              ))} />
            <div className="p2">جمع: {faMoney(po.total_rial)} ریال • پرداخت‌شده: {faMoney(po.paid_rial)} • صورتحساب: {po.invoice_no} • 🕒 {po.freshness}</div>
          </div>
        ))}
      </Panel>
    </>
  )
}

function Inv() {
  const { data } = useViewData(() => api.get('/api/inventory/batches'))
  const toast = useToast()
  if (!data) return <Loading />
  const quarantine = async (code) => {
    try {
      const r = await api.post(`/api/inventory/batches/${code}/quarantine`, { qty_kg: 0, reason: 'بازبینی کیفیت از پنل عملیات', ref: 'OPS' })
      toast(r.message, 'amb')
    } catch (e) { toast(e.message, 'amb') }
  }
  return (
    <Panel title="📦 موجودی به تفکیک وضعیت — مرجع واحد" sub={<Chip tone="vio">OPS-07</Chip>}>
      <p className="wnote">{data.legend}</p>
      <Table headers={['بچ', 'محصول', 'فیزیکی', 'رزرو', 'قرنطینه', 'آزاد قابل فروش', 'مهلت فروش', '']}
        rows={data.rows.map((b) => (
          <tr key={b.code}><td>{b.code}</td><td>{b.product}</td><td>{fa(Number(b.physical_kg.toFixed(1)))}</td>
            <td>{fa(Number(b.reserved_kg.toFixed(1)))}</td>
            <td>{b.quarantine_kg > 0 ? <Chip tone="amb">{fa(Number(b.quarantine_kg.toFixed(1)))}</Chip> : '—'}</td>
            <td><b>{fa(Number(b.free_kg.toFixed(1)))}</b></td><td>{b.sell_by}</td>
            <td>{b.quarantine_kg === 0 && b.free_kg > 0 ? <button className="okbtn sm" onClick={() => quarantine(b.code)}>قرنطینه</button> : ''}</td></tr>
        ))} />
    </Panel>
  )
}

function Ledger() {
  const { data: tb } = useViewData(() => api.get('/api/finance/trial-balance'))
  const { data: jr } = useViewData(() => api.get('/api/finance/journal'))
  const { data: oi } = useViewData(() => api.get('/api/finance/open-items'))
  if (!tb || !jr || !oi) return <Loading />
  return (
    <>
      <Panel title="⚖️ تراز آزمایشی — از سندهای قطعی دفتر کل" sub={<Chip tone={tb.totals.balanced ? 'grn' : 'amb'}>{tb.totals.balanced ? 'متوازن ✓' : 'نامتوازن!'}</Chip>}>
        <Table headers={['حساب', 'نام', 'بدهکار', 'بستانکار', 'مانده']}
          rows={tb.rows.map((r) => (
            <tr key={r.code}><td>{r.code}</td><td>{r.name}</td><td>{faMoney(r.debit_rial)}</td>
              <td>{faMoney(r.credit_rial)}</td><td>{faMoney(r.balance_rial)}</td></tr>
          ))} />
        <div className="wnote">جمع بدهکار {faMoney(tb.totals.debit_rial)} = جمع بستانکار {faMoney(tb.totals.credit_rial)} — سند قطعی بازنویسی نمی‌شود (FIN-06)</div>
      </Panel>
      <Panel title="📚 اسناد دوطرفه اخیر" sub={<Chip tone="vio">ای‌دمپوتنت رویداد</Chip>}>
        <Table headers={['سند', 'رویداد', 'مرجع', 'مبلغ', 'دوره', 'وضعیت']}
          rows={jr.rows.slice(0, 12).map((e) => (
            <tr key={e.code}><td>{e.code}</td><td>{e.event_type}</td><td>{e.event_ref}</td>
              <td>{faMoney(e.total_rial)}</td><td>{e.period}</td>
              <td><Chip tone={e.status_fa === 'قطعی' ? 'grn' : 'amb'}>{e.status_fa}{e.reversed_by !== '—' ? ` ← ${e.reversed_by}` : ''}</Chip></td></tr>
          ))} />
      </Panel>
      <Panel title="💳 دریافتنی و پرداختنی باز" sub={<Chip tone="vio">FIN-03</Chip>}>
        <Table headers={['قلم', 'نوع', 'مرجع', 'مبلغ', 'تسویه‌شده', 'مانده باز', 'سررسید']}
          rows={oi.rows.map((r) => (
            <tr key={r.code}><td>{r.code}</td><td>{r.kind_fa}</td><td>{r.ref}</td>
              <td>{faMoney(r.amount_rial)}</td><td>{faMoney(r.settled_rial)}</td>
              <td><b>{faMoney(r.open_rial)}</b></td><td>{r.due_date}</td></tr>
          ))} />
      </Panel>
    </>
  )
}

function Payroll() {
  const { data: runs } = useViewData(() => api.get('/api/payroll/runs'))
  const { data: slips } = useViewData(() => api.get('/api/payroll/slips'))
  const { data: ms } = useViewData(() => api.get('/api/payroll/machine-services'))
  if (!runs) return <Loading />
  return (
    <>
      <Panel title="🧾 دوره‌های حقوق — مستقل از دوره حسابداری" sub={<Chip tone="vio">PAY-04</Chip>}>
        <Table headers={['دوره', 'وضعیت', 'ناخالص', 'کسور', 'خالص', 'فیش‌ها', 'نسخه قواعد']}
          rows={runs.rows.map((r) => (
            <tr key={r.code}><td>{r.code} ({r.period})</td><td><Chip tone={r.status_fa === 'پرداخت‌شده' ? 'grn' : 'amb'}>{r.status_fa}</Chip></td>
              <td>{faMoney(r.gross_rial)}</td><td>{faMoney(r.deductions_rial)}</td>
              <td><b>{faMoney(r.net_rial)}</b></td><td>{fa(r.slips)}</td><td>{fa(r.rules_version)}</td></tr>
          ))} />
      </Panel>
      {slips && (
        <Panel title="👤 فیش‌ها — دسترسی با مجوز و محدوده" sub={<Chip tone="grn">{slips.perms[0]}</Chip>}>
          <Table headers={['کارگر', 'ناخالص', 'کسور', 'خالص', 'وضعیت', 'دوره']}
            rows={slips.rows.slice(0, 10).map((s) => (
              <tr key={s.id}><td>{s.worker}</td><td>{faMoney(s.gross_rial)}</td><td>{faMoney(s.deductions_rial)}</td>
                <td>{faMoney(s.net_rial)}</td>
                <td><Chip tone={s.status_fa === 'پرداخت‌شده' ? 'grn' : s.status_fa === 'پرداخت جزئی' ? 'amb' : 'vio'}>{s.status_fa}</Chip></td>
                <td>{s.run}</td></tr>
            ))} />
        </Panel>
      )}
      {ms && (
        <Panel title="🚜 خدمات پیمانکار و ماشین‌آلات — جدا از حقوق کارکنان" sub={<Chip tone="vio">PAY-06</Chip>}>
          <Table headers={['کد', 'شرح', 'پیمانکار', 'ساعت', 'نرخ', 'جمع', 'وضعیت']}
            rows={ms.rows.map((s) => (
              <tr key={s.code}><td>{s.code}</td><td>{s.desc}</td><td>{s.party}</td><td>{fa(s.hours)}</td>
                <td>{faMoney(s.rate_rial)}</td><td>{faMoney(s.total_rial)}</td><td>{s.status}</td></tr>
            ))} />
        </Panel>
      )}
    </>
  )
}

function Channels() {
  const { data: ch } = useViewData(() => api.get('/api/channels'))
  const { data: ls } = useViewData(() => api.get('/api/channels/listings'))
  if (!ch) return <Loading />
  return (
    <>
      <Panel title="🏬 کانال‌های فروش — یک مرجع رزرو، مهلت و کارمزد مستقل" sub={<Chip tone="vio">فصل ۵</Chip>}>
        <Table headers={['کد', 'کانال', 'نوع', 'کارمزد', 'مهلت رزرو', 'منتشرشده']}
          rows={ch.rows.map((c) => (
            <tr key={c.code}><td>{c.code}</td><td>{c.name}</td><td>{c.kind}</td>
              <td>{fa(c.commission_pct)}٪</td><td><Chip tone="vio">{fa(c.reserve_ttl_hours)} ساعت</Chip></td>
              <td>{fa(c.listings)}</td></tr>
          ))} />
        <div className="wnote">{ch.rule}</div>
      </Panel>
      {ls && (
        <Panel title="🏷️ انتشار محصولات در کانال‌ها — بدون موجودی جداگانه" sub={<Chip tone="vio">حاشیه پس از کارمزد</Chip>}>
          <Table headers={['محصول', 'کانال', 'قیمت', 'خالص پس از کارمزد', 'آزاد', 'سهمیه']}
            rows={ls.rows.map((l) => (
              <tr key={l.id}><td>{l.product}</td><td>{l.channel}</td><td>{faMoney(l.price_rial)}</td>
                <td><b>{faMoney(l.net_rial)}</b></td><td>{fa(Number(l.free_kg.toFixed(1)))}</td><td>{l.quota_kg}</td></tr>
            ))} />
        </Panel>
      )}
    </>
  )
}

function Events() {
  const { data } = useViewData(() => api.get('/api/integration-events'))
  if (!data) return <Loading />
  const st = { pending: 'amb', sent: 'grn', failed: 'amb', done: 'grn', duplicate: 'vio' }
  return (
    <Panel title="🔗 صف رویدادهای یکپارچه‌سازی — شفاف، بدون موفقیت جعلی" sub={<Chip tone="vio">فصل ۸</Chip>}>
      <div className="wnote">آداپتورها: {data.adapters.map((a) => `${a.service}:${fa(a.port)}`).join(' • ')} — آدرس عملیاتی پس از تأیید قرارداد API از پیکربندی می‌آید (HTTPS الزامی)</div>
      <Table headers={['جهت', 'سرویس', 'نوع', 'وضعیت', 'تلاش', 'آخرین خطا']}
        rows={data.rows.map((e) => (
          <tr key={e.id}><td>{e.dir_fa}</td><td>{e.service}</td><td>{e.type}</td>
            <td><Chip tone={st[e.status] || 'vio'}>{e.status}</Chip></td><td>{fa(e.attempts)}</td>
            <td>{e.last_error !== '—' ? <span className="errtext">{e.last_error}</span> : '—'}</td></tr>
        ))} />
    </Panel>
  )
}
