/* گزارش‌های تحلیلی و هوشمند — مدیر سامانه و تولیدکننده (فصل ۶ و ۱۰ SRS) */
import { api } from '../api.js'
import { Chip, Kpi, Panel, BarChart, Donut, Loading, fa, faMoney, useViewData } from '../components/ui.jsx'

const TONES = { vio: 'vio', amb: 'amb', grn: 'grn', sky: 'sky', pink: 'pink' }
const PIE_COLORS = ['vio', 'pink', 'sky', 'grn', 'amb']

export default function Analytics() {
  const { data: ov } = useViewData(() => api.get('/api/analytics/overview'))
  const { data: cs } = useViewData(() => api.get('/api/analytics/cost-structure'))
  const { data: sb } = useViewData(() => api.get('/api/analytics/smart-brief'))
  if (!ov || !cs || !sb) return <Loading />
  const costStack = cs.rows.map((r) => ({ label: r.plot, value: r.total }))
  return (
    <>
      <div className="kpirow">{ov.kpis.map((k, i) => <Kpi key={i} {...k} />)}</div>
      <div className="grid2">
        <Panel title="📈 روند درآمد فروش قطعی" sub={<Chip tone="grn">از سندهای دفتر کل</Chip>}>
          {ov.weekly_revenue.length > 1
            ? <BarChart data={ov.weekly_revenue} />
            : <p className="wnote">هنوز داده هفتگی کافی نیست — اولین سند فروش قطعی: {faMoney((ov.weekly_revenue[0]?.value || 0) * 1_000_000)} ریال</p>}
        </Panel>
        <Panel title="🏬 سودآوری کانال‌ها — ناخالص، کارمزد، خالص" sub={<Chip tone="vio">پس از کارمزد کانال</Chip>}>
          {ov.channels.map((c, i) => (
            <div className="insight" key={i}>
              <div className="iicon">🏬</div>
              <div style={{ flex: 1 }}>
                <h5>{c.channel} — حاشیه {fa(c.margin_pct)}٪</h5>
                <p>ناخالص: {faMoney(c.gross)} • کارمزد: {faMoney(c.commission)} • خالص: <b>{faMoney(c.net)}</b> ریال</p>
              </div>
            </div>
          ))}
        </Panel>
      </div>
      <div className="grid2">
        <Panel title="🏆 محصولات برتر (هزار ریال فروش)" sub={<Chip tone="pink">از اقلام سفارش‌ها</Chip>}>
          <BarChart data={ov.top_products} />
        </Panel>
        <Panel title="🧱 ساختار هزینه به تفکیک قطعه" sub={<Chip tone="vio">نهاده + نیرو + ماشین + اجاره</Chip>}>
          <Donut slices={costStack.map((s, i) => ({ label: s.label, value: Math.max(s.value, 1), color: PIE_COLORS[i % 5] }))}
            center={`${fa(cs.total_million)} م`} sublabel="جمع هزینه (میلیون ریال)" />
          <TableLike rows={cs.rows} />
        </Panel>
      </div>
      <div className="grid2">
        <Panel title="📦 تفکیک موجودی انبار" sub={<Chip tone="sky">آزاد / رزرو / قرنطینه</Chip>}>
          <Donut slices={ov.inventory_split.map((s, i) => ({ label: s.label, value: Math.max(s.value, 1), color: PIE_COLORS[i] }))}
            center={fa(ov.inventory_split.reduce((a, b) => a + b.value, 0))} sublabel="کیلوگرم" />
        </Panel>
        <Panel title="👷 هزینه نیرو به تفکیک قطعه (میلیون ریال)" sub={<Chip tone="grn">کارکرد تأییدشده</Chip>}>
          <BarChart data={ov.labor_by_plot} />
        </Panel>
      </div>
      <Panel title="🔮 بصیرت‌های هوشمند سامانه — از وضعیت واقعی با اقدام پیشنهادی" sub={<Chip tone="vio">موتور قواعد</Chip>}>
        {sb.rows.map((r, i) => (
          <div className="insight" key={i}>
            <div className="iicon">{r.icon}</div>
            <div style={{ flex: 1 }}>
              <h5>{r.title}</h5>
              <p>{r.detail}</p>
              <div className="iaction">اقدام پیشنهادی: {r.action}</div>
            </div>
          </div>
        ))}
        <div className="wnote">{sb.note} • منبع: {sb.source} • 🕒 {sb.freshness}</div>
      </Panel>
    </>
  )
}

function TableLike({ rows }) {
  return (
    <table className="wtable" style={{ marginTop: 10 }}>
      <thead><tr><th>قطعه</th><th>نهاده</th><th>نیرو</th><th>ماشین</th><th>اجاره</th><th>جمع</th></tr></thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.plot}><td>{r.plot}</td><td>{fa(r["نهاده"])}</td><td>{fa(r["نیرو"])}</td>
            <td>{fa(r["ماشین"])}</td><td>{fa(r["اجاره"])}</td><td><b>{fa(r.total)}</b></td></tr>
        ))}
      </tbody>
    </table>
  )
}
