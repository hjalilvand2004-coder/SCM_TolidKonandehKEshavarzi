/* دفاتر قانونی حسابداری — روزنامه، معین، خاص، ترازنامه، ترازنامه مالیاتی (FIN-06/07) */
import { useState } from 'react'
import { api } from '../api.js'
import { Chip, Panel, Table, Loading, fa, faMoney, useViewData } from '../components/ui.jsx'

const BOOKS = [
  ['journal', '📔 دفتر روزنامه'],
  ['subsidiary', '📘 دفتر معین'],
  ['party', '🤝 دفتر خاص (طرف حساب)'],
  ['balance', '⚖️ ترازنامه'],
  ['tax', '🏛️ ترازنامه مالیاتی'],
]
const ACCS = [['111', 'دریافتنی از مشتریان'], ['211', 'پرداختنی به تأمین‌کنندگان'], ['101', 'بانک'], ['401', 'فروش محصول'], ['511', 'هزینه دستمزد']]
const PARTIES = [['PRT-11', 'شرکت زمین‌های ساوه'], ['PRT-12', 'شرکت کیمیا نهاده'], ['PRT-14', 'خدمات تراکتور استیل']]

export default function Books() {
  const [book, setBook] = useState('journal')
  const [acc, setAcc] = useState('111')
  const [party, setParty] = useState('PRT-12')
  return (
    <>
      <div className="booktabs">
        {BOOKS.map(([k, n]) => (
          <button key={k} className={`booktab ${book === k ? 'on' : ''}`} onClick={() => setBook(k)}>{n}</button>
        ))}
      </div>
      {book === 'journal' && <JournalBook />}
      {book === 'subsidiary' && <Subsidiary acc={acc} setAcc={setAcc} />}
      {book === 'party' && <PartyBook party={party} setParty={setParty} />}
      {book === 'balance' && <BalanceSheet />}
      {book === 'tax' && <TaxSheet />}
    </>
  )
}

function JournalBook() {
  const { data } = useViewData(() => api.get('/api/finance/journal-book'))
  if (!data) return <Loading />
  return (
    <Panel title="📔 دفتر روزنامه — ترتیب زمانی سندهای دوطرفه" sub={<Chip tone="vio">{data.period}</Chip>}
      action={<span className={`bsbadge ${data.totals.balanced ? 'ok' : 'bad'}`}>{data.totals.balanced ? 'متوازن ✓' : 'نامتوازن!'}</span>}>
      <Table headers={['سند', 'تاریخ', 'شرح', 'سطرهای بدهکار/بستانکار', 'جمع (ریال)', 'جمع تجمعی']}
        rows={data.rows.map((e) => (
          <tr key={e.code} className="ledgrow"><td>{e.code}</td><td>{e.posted_at}</td><td>{e.memo}</td>
            <td>{e.lines.map((l, i) => (
              <div key={i} style={{ fontSize: '.74rem', color: 'var(--mut)' }}>
                {l.account} — بدهکار {faMoney(l.debit)} / بستانکار {faMoney(l.credit)} <small>({l.dims})</small>
              </div>))}</td>
            <td><b>{faMoney(e.total)}</b></td><td>{faMoney(e.running)}</td></tr>
        ))} />
      <div className="wnote">{data.note} — جمع بدهکار {faMoney(data.totals.debit)} = جمع بستانکار {faMoney(data.totals.credit)}</div>
    </Panel>
  )
}

function Subsidiary({ acc, setAcc }) {
  const { data } = useViewData(() => api.get(`/api/finance/subsidiary-ledger?account=${acc}`))
  return (
    <Panel title="📘 دفتر معین — سطرهای یک حساب کل با طرف حساب" action={
      <select className="sel-mini" value={acc} onChange={(e) => setAcc(e.target.value)}>
        {ACCS.map(([c, n]) => <option key={c} value={c}>{c} — {n}</option>)}
      </select>}>
      {!data ? <Loading /> : (
        <>
          <Table headers={['سند', 'تاریخ', 'شرح', 'طرف حساب', 'بدهکار', 'بستانکار', 'مانده اجرایی']}
            rows={data.rows.map((r, i) => (
              <tr key={i} className="ledgrow"><td>{r.entry}</td><td>{r.date}</td><td>{r.memo}</td><td>{r.side}</td>
                <td>{faMoney(r.debit)}</td><td>{faMoney(r.credit)}</td><td><b>{faMoney(r.balance)}</b></td></tr>
            ))} />
          <div className="wnote">{data.name} — مانده پایانی: <b>{faMoney(data.closing)}</b> ریال ({data.note})</div>
        </>
      )}
    </Panel>
  )
}

function PartyBook({ party, setParty }) {
  const { data } = useViewData(() => api.get(`/api/finance/party-ledger?party=${party}`))
  return (
    <Panel title="🤝 دفتر خاص (طرف حساب) — همه حساب‌های یک طرف" action={
      <select className="sel-mini" value={party} onChange={(e) => setParty(e.target.value)}>
        {PARTIES.map(([c, n]) => <option key={c} value={c}>{n}</option>)}
      </select>}>
      {!data ? <Loading /> : (
        <>
          <Table headers={['سند', 'حساب', 'شرح', 'بدهکار', 'بستانکار', 'مانده']}
            rows={data.rows.map((r, i) => (
              <tr key={i} className="ledgrow"><td>{r.entry}</td><td>{r.account}</td><td>{r.memo}</td>
                <td>{faMoney(r.debit)}</td><td>{faMoney(r.credit)}</td><td><b>{faMoney(r.balance)}</b></td></tr>
            ))} />
          <Panel title="اقلام باز این طرف">
            {data.open_items.length === 0 ? <p className="wnote">اقلام بازی ندارد — همه تسویه شده</p> : (
              <Table headers={['قلم', 'نوع', 'مرجع', 'مانده باز']}
                rows={data.open_items.map((o) => (
                  <tr key={o.code}><td>{o.code}</td><td>{o.kind === 'receivable' ? 'دریافتنی' : 'پرداختنی'}</td>
                    <td>{o.ref}</td><td><b>{faMoney(o.open_rial)}</b></td></tr>
                ))} />
            )}
          </Panel>
        </>
      )}
    </Panel>
  )
}

function BalanceSheet() {
  const { data } = useViewData(() => api.get('/api/finance/balance-sheet'))
  if (!data) return <Loading />
  const T = data.totals
  const Sec = ({ title, items, total }) => (
    <div className="bscard">
      <h4>{title}</h4>
      <Table headers={['حساب', 'مانده (ریال)']}
        rows={items.map((x) => <tr key={x.code}><td>{x.name} <small style={{ color: 'var(--mut2)' }}>{x.code}</small></td>
          <td className="ledgrow">{faMoney(x.balance)}</td></tr>)} />
      <div className="bstotal"><span>جمع</span><span>{faMoney(total)}</span></div>
    </div>
  )
  return (
    <Panel title="⚖️ ترازنامه — از مانده حساب‌های قطعی" action={
      <span className={`bsbadge ${T.balanced ? 'ok' : 'bad'}`}>{T.balanced ? 'دارایی = بدهی + حقوق صاحبان ✓' : 'عدم توازن!'}</span>}>
      <div className="bssheet">
        <Sec title="دارایی‌ها" items={data.assets} total={T.assets} />
        <div style={{ display: 'grid', gap: 16 }}>
          <Sec title="بدهی‌ها" items={data.liabilities} total={T.liabilities} />
          <Sec title="حقوق صاحبان سهام" items={data.equity} total={T.equity} />
        </div>
      </div>
      <div className="wnote">{data.note} — سود (زیان) دوره: {faMoney(data.revenue_expense.profit)} ریال</div>
    </Panel>
  )
}

function TaxSheet() {
  const { data } = useViewData(() => api.get('/api/finance/tax-balance-sheet'))
  if (!data) return <Loading />
  return (
    <Panel title="🏛️ ترازنامه مالیاتی — پیش‌نویس با تعدیل‌های نسخه‌دار" sub={<Chip tone="amb">نیازمند تصویب مسئول مالی</Chip>}>
      <p className="wnote">{data.note}</p>
      <Table headers={['قلم تعدیل', 'مبلغ (ریال)', 'قاعده']}
        rows={data.adjustments.map((a, i) => (
          <tr key={i}><td>{a.item}</td><td><b>{faMoney(a.amount)}</b></td><td><small>{a.rule}</small></td></tr>
        ))} />
      <div className="wnote">مبنای ترازنامه پایه: دارایی {faMoney(data.base_totals.assets)} • بدهی {faMoney(data.base_totals.liabilities)} • حقوق صاحبان {faMoney(data.base_totals.equity)} ریال</div>
    </Panel>
  )
}
