/* حساب کاربری نسخه ۴ — تاریخچه خرید، جزئیات سفارش، وضعیت ارسال، مدیریت آدرس‌ها، درخواست مرجوعی/پشتیبانی
   + صفحات اعتماد: درباره ما، تماس، سوالات متداول، شرایط خرید، ارسال و مرجوعی، حریم خصوصی */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api, setToken, getToken } from '../api.js'
import { useAuth } from '../auth.jsx'
import { toman, fa, setSEO } from '../lib/cart4.js'
import { Header, Footer, Loading, Empty } from '../lib/ui4.jsx'

const ST_FA = { paid: 'پرداخت‌شده', preparing: 'در حال آماده‌سازی', shipped: 'ارسال شد', delivered: 'تحویل شد', cancelled: 'لغو شد', return_requested: 'درخواست مرجوعی', refund_approved: 'بازپرداخت شد', return_rejected: 'مرجوعی رد شد' }

export default function Account() {
  const { user } = useAuth()
  const [tab, setTab] = useState('orders')
  const [orders, setOrders] = useState(null)
  const [addrs, setAddrs] = useState(null)
  const [af, setAf] = useState({ title: '', city: '', address: '', postal_code: '' })
  const [msg, setMsg] = useState('')

  useEffect(() => { setSEO('حساب کاربری | فروشگاه کشتیار', 'تاریخچه سفارش‌ها، آدرس‌ها و درخواست‌های شما', '/account') }, [])

  const load = () => {
    if (!getToken()) return
    api.get('/api/buyer/orders').then((d) => setOrders(d.orders)).catch(() => setOrders([]))
    api.get('/api/buyer/addresses').then((d) => setAddrs(d.addresses)).catch(() => setAddrs([]))
  }
  useEffect(load, [user])

  const addAddress = async () => {
    setMsg('')
    try {
      await api.post('/api/buyer/addresses', { ...af, is_default: false })
      setAf({ title: '', city: '', address: '', postal_code: '' })
      load()
      setMsg('نشانی ذخیره شد ✓')
    } catch (e) { setMsg(e.message) }
  }
  const delAddress = async (id) => { await api.del(`/api/buyer/addresses/${id}`).catch(() => {}); load() }
  const requestReturn = async (code) => {
    setMsg('')
    try { const r = await api.post(`/api/buyer/orders/${code}/return-request`); setMsg(r.message + ' ✓'); load() }
    catch (e) { setMsg(e.message) }
  }

  const quickLogin = async () => {
    try {
      const d = await api.post('/api/auth/login', { username: 'buyer', password: 'Keshtyar@1405' })
      setToken(d.access_token)
    } catch { /* نمایش فرم دستی */ }
  }

  if (!getToken()) {
    return (
      <div className="sf-root"><Header simple />
        <div className="sf-wrap" style={{ maxWidth: 560 }}>
          <div className="b4-panel" style={{ marginTop: 24 }}>
            <Empty em="👤" title="برای دیدن حساب کاربری، وارد شوید"
              sub="تاریخچه سفارش‌ها، آدرس‌های ذخیره‌شده و درخواست‌های مرجوعی شما این‌جاست. خرید مهمان به حساب نیاز ندارد — فقط برای پیگیری، کد سفارش و تلفن کافی است." />
            <button className="b4-btn b4-btn-primary" style={{ width: '100%' }} onClick={quickLogin}>ورود با حساب نمونه خریدار (buyer)</button>
            <p style={{ fontSize: '.76rem', color: 'var(--b-ink2)', textAlign: 'center', marginTop: 8 }}>رمز نمونه: Keshtyar@1405 — در نسخه عملیاتی ورود با شماره موبایل و کد یکبارمصرف فعال می‌شود.</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="sf-root">
      <Header simple />
      <div className="sf-wrap">
        <nav className="b4-crumb"><button onClick={() => navigate('/')}>خانه</button> / <span>حساب کاربری</span></nav>
        <div className="b4-accnav">
          {[['orders', '🧾 سفارش‌های من'], ['addresses', '📍 آدرس‌های من']].map(([k, l]) => (
            <button key={k} className={`b4-btn ${tab === k ? 'b4-btn-primary' : 'b4-btn-quiet'}`} style={{ minHeight: 40 }} onClick={() => setTab(k)} aria-pressed={tab === k}>{l}</button>
          ))}
          <button className="b4-btn b4-btn-quiet" style={{ minHeight: 40 }} onClick={() => navigate('/track')}>📦 پیگیری با کد سفارش</button>
        </div>
        {msg && <div className="b4-okbox" role="status">{msg}</div>}

        {tab === 'orders' && (orders === null ? <Loading /> : orders.length === 0 ? (
          <div className="b4-panel"><Empty em="🧾" title="هنوز سفارشی ندارید" sub="اولین سفارش خود را از محصولات تازه باغ ثبت کنید." ctaLabel="مشاهده محصولات" onCta={() => navigate('/shop')} /></div>
        ) : (
          orders.map((o) => (
            <div className="b4-panel" style={{ marginBottom: 12 }} key={o.code}>
              <div className="b4-oitem" style={{ border: 'none', padding: 0 }}>
                <div className="oh">
                  <span className="ocode">{o.code}</span>
                  <span style={{
                    fontSize: '.78rem', fontWeight: 700, padding: '4px 12px', borderRadius: 99,
                    background: o.status === 'delivered' ? 'var(--b-ok-soft)' : o.status === 'return_requested' ? 'var(--b-warn-soft)' : 'var(--b-soft)',
                    color: o.status === 'delivered' ? 'var(--b-ok)' : o.status === 'return_requested' ? 'var(--b-warn)' : 'var(--b-ink2)',
                  }}>{ST_FA[o.status] || o.status}</span>
                  <b>{toman(o.total_rial)}</b>
                </div>
                <div className="oitems">{o.items}</div>
                <div style={{ display: 'flex', gap: 8, marginTop: 8, flexWrap: 'wrap' }}>
                  <button className="v4mini" onClick={() => navigate(`/track?code=${o.code}`)}>پیگیری</button>
                  {o.can_return && <button className="v4mini" onClick={() => requestReturn(o.code)}>درخواست مرجوعی</button>}
                </div>
              </div>
            </div>
          ))
        ))}

        {tab === 'addresses' && (addrs === null ? <Loading /> : (
          <div className="b4-layout2">
            <div>
              {addrs.length === 0 ? (
                <div className="b4-panel"><Empty em="📍" title="هنوز نشانی ثبت نکرده‌اید" sub="در تکمیل خرید، نشانی به‌صورت خودکار پیشنهاد ذخیره می‌شود." /></div>
              ) : addrs.map((a) => (
                <div className="b4-panel" style={{ marginBottom: 12 }} key={a.id}>
                  <b>{a.title} {a.city && `— ${a.city}`}</b>
                  <p style={{ color: 'var(--b-ink2)', fontSize: '.86rem', lineHeight: 2, margin: '6px 0' }}>{a.address}</p>
                  <button className="b4-btn b4-btn-danger" style={{ minHeight: 34, fontSize: '.75rem' }} onClick={() => delAddress(a.id)}>حذف</button>
                </div>
              ))}
            </div>
            <div className="b4-panel">
              <h2>نشانی جدید</h2>
              <div className="b4-field"><label htmlFor="atitle">عنوان</label><input id="atitle" value={af.title} onChange={(e) => setAf({ ...af, title: e.target.value })} placeholder="خانه / محل کار" /></div>
              <div className="b4-field"><label htmlFor="acity">شهر</label><input id="acity" value={af.city} onChange={(e) => setAf({ ...af, city: e.target.value })} /></div>
              <div className="b4-field"><label htmlFor="aaddr">نشانی</label><textarea id="aaddr" value={af.address} onChange={(e) => setAf({ ...af, address: e.target.value })} /></div>
              <div className="b4-field"><label htmlFor="apost">کد پستی</label><input id="apost" value={af.postal_code} onChange={(e) => setAf({ ...af, postal_code: e.target.value })} /></div>
              <button className="b4-btn b4-btn-primary" style={{ width: '100%' }} disabled={!af.address.trim()} onClick={addAddress}>ذخیره نشانی</button>
            </div>
          </div>
        ))}
      </div>
      <Footer content={{}} />
    </div>
  )
}

/* ─────────── صفحات اعتماد — درباره/تماس/سوالات/شرایط/ارسال/حریم ─────────── */
export function TrustPage({ slug }) {
  const [content, setContent] = useState(null)
  useEffect(() => {
    api.get('/api/shop/content').then(setContent).catch(() => setContent({}))
  }, [slug])
  useEffect(() => {
    const titles = { about: 'درباره ما', contact: 'تماس با ما', faq: 'سوالات متداول', terms: 'شرایط خرید و مرجوعی', shipping: 'شرایط ارسال', privacy: 'حریم خصوصی' }
    setSEO(`${titles[slug] || ''} | فروشگاه کشتیار`, titles[slug] || '', `/pages/${slug}`)
  }, [slug])
  if (!content) return <div className="sf-root"><Header simple /><div className="sf-wrap"><Loading /></div></div>
  const pages = content.pages || {}
  const TITLES = { about: 'درباره کشتیار', contact: 'تماس با ما', faq: 'سوالات متداول', terms: 'شرایط خرید، ارسال و مرجوعی', shipping: 'شرایط ارسال', privacy: 'سیاست حریم خصوصی' }

  return (
    <div className="sf-root">
      <Header simple />
      <div className="sf-wrap" style={{ maxWidth: 780, margin: '0 auto' }}>
        <nav className="b4-crumb"><button onClick={() => navigate('/')}>خانه</button> / <span>{TITLES[slug]}</span></nav>
        <div className="b4-doc">
          <h1>{TITLES[slug]}</h1>
          {slug === 'faq' ? (
            <FaqList faq={content.faq || []} />
          ) : slug === 'contact' ? (
            <>
              <p>{pages.contact_body}</p>
              <table className="b4-specs"><tbody>
                <tr><td>تلفن پشتیبانی</td><td>{content.contact?.phone}</td></tr>
                <tr><td>ساعات پاسخگویی</td><td>{content.contact?.hours}</td></tr>
                <tr><td>نشانی</td><td>{content.contact?.address}</td></tr>
                <tr><td>اینستاگرام</td><td>{content.contact?.instagram}</td></tr>
              </tbody></table>
            </>
          ) : (
            <p>{pages[slug]}</p>
          )}
        </div>
      </div>
      <Footer content={content} />
    </div>
  )
}

function FaqList({ faq }) {
  const [open, setOpen] = useState(0)
  return (
    <div>
      {faq.map((f, i) => (
        <div className="b4-faq" key={i}>
          <button onClick={() => setOpen(open === i ? -1 : i)} aria-expanded={open === i}>
            <span>{f.q}</span><span aria-hidden="true">{open === i ? '−' : '+'}</span>
          </button>
          {open === i && <div className="a open">{f.a}</div>}
        </div>
      ))}
    </div>
  )
}
