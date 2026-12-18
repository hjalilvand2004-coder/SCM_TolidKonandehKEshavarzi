/* تکمیل خرید نسخه ۴ — سربرگ ساده بدون تبلیغات، خرید مهمان، فرم با برچسب دائمی و خطای کنار فیلد،
   انتخاب روش ارسال با هزینه و زمان تقریبی پیش از پرداخت، مرور نهایی سفارش، دکمه «پرداخت و ثبت سفارش»؛
   اطلاعات واردشده پس از خطا یا بازگشت حفظ می‌شود (پیش‌نویس در حافظه مرورگر) */
import { useEffect, useMemo, useState } from 'react'
import { navigate } from '../router.js'
import { api, setToken, getToken } from '../api.js'
import { getCart, clearCart, getDraft, saveDraft, clearDraft, toman, fa, setSEO, session } from '../lib/cart4.js'
import { Header, Footer, Loading, ErrorBox, event } from '../lib/ui4.jsx'

const CITIES = ['زرین‌دشت', 'مشهد', 'تهران', 'اصفهان', 'شیراز', 'تبریز', 'کرمان', 'اهواز', 'سایر شهرها']

export default function Checkout() {
  const params = useMemo(() => new URLSearchParams(window.location.search), [])
  const [items, setItems] = useState(getCart())
  /* گوش دادن زنده به سبد — اگر در تب دیگری تغییر کند، مرور نهایی به‌روز می‌ماند */
  useEffect(() => {
    const on = () => setItems(getCart())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])
  const [prods, setProds] = useState(null)
  const [methods, setMethods] = useState([])
  const [mid, setMid] = useState(null)
  const draft = getDraft()
  const [f, setF] = useState({
    name: draft.name || '', phone: draft.phone || '', city: draft.city || '', address: draft.address || '',
    postal_code: draft.postal_code || '', note: draft.note || '',
  })
  const [coupon, setCoupon] = useState(params.get('coupon') || draft.coupon || '')
  const [couponMsg, setCouponMsg] = useState(null)
  const [discount, setDiscount] = useState(0)
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [serverErr, setServerErr] = useState('')

  useEffect(() => { setSEO('تکمیل خرید | فروشگاه کشتیار', 'اطلاعات ارسال، روش ارسال و مرور نهایی سفارش — هزینه نهایی پیش از پرداخت', '/checkout') }, [])
  useEffect(() => {
    api.get('/api/shop/products').then(setProds).catch(() => setProds([]))
    api.get('/api/shop/shipping').then((d) => { setMethods(d.methods); if (d.methods.length) setMid((m) => m ?? d.methods[0].id) }).catch(() => {})
    event('begin_checkout')
  }, [])
  useEffect(() => { saveDraft({ ...f, coupon }) }, [f, coupon])  // پیش‌نویس برای برگشت از خطا

  const rows = items.map((x) => {
    let v, p
    for (const pp of (prods?.products || [])) for (const vv of (pp.variants || [])) if (vv.id === x.variant_id) { v = vv; p = pp }
    return { ...x, v, p }
  }).filter((x) => x.v && x.p)
  const subtotal = rows.reduce((s, x) => s + x.v.price_rial * x.qty, 0)
  const method = methods.find((m) => m.id === mid)
  const ship = method ? (method.free_over_rial && subtotal - discount >= method.free_over_rial ? 0 : method.cost_rial) : null
  const total = subtotal - discount + (ship ?? 0)

  const validate = () => {
    const e = {}
    if (!f.name.trim() || f.name.trim().length < 3) e.name = 'نام و نام خانوادگی را کامل وارد کنید'
    const ph = f.phone.replace(/[۰-۹]/g, (d) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/\D/g, '')
    if (ph.length !== 11 || !ph.startsWith('09')) e.phone = 'شماره موبایل ۱۱ رقمی و با ۰۹ شروع شود (مثلاً ۰۹۱۲۳۴۵۶۷۸۹)'
    if (!f.city) e.city = 'شهر را انتخاب کنید'
    if (!f.address.trim() || f.address.trim().length < 10) e.address = 'نشانی کامل پستی را وارد کنید'
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const revalidateCoupon = async (sub) => {
    if (!coupon.trim()) { setDiscount(0); return 0 }
    try {
      const r = await api.post('/api/shop/coupon/validate', {
        code: coupon.trim(), subtotal_rial: sub,
        items: rows.map((x) => ({ product_id: x.p.id, line_total_rial: x.v.price_rial * x.qty })),
      })
      setDiscount(r.discount_rial)
      setCouponMsg({ ok: true, text: r.message })
      return r.discount_rial
    } catch (e) {
      setDiscount(0)
      setCouponMsg({ ok: false, text: e.message })
      return 0
    }
  }
  useEffect(() => { if (subtotal > 0) revalidateCoupon(subtotal) }, [subtotal])  // eslint-disable-line

  const pay = async () => {
    setServerErr('')
    if (!validate()) { document.querySelector('[aria-invalid="true"]')?.focus(); return }
    setBusy(true)
    try {
      const r = await api.post('/api/shop/checkout', {
        items: rows.map((x) => ({ variant_id: x.variant_id, qty: x.qty })),
        name: f.name.trim(), phone: f.phone.trim(), city: f.city, address: f.address.trim(),
        postal_code: f.postal_code.trim(), note: f.note.trim(),
        shipping_method_id: mid, coupon_code: coupon.trim(),
        idempotency_key: 'web-' + session() + '-' + Date.now(),
        session: session(),
      })
      clearCart()
      clearDraft()
      sessionStorage.setItem('v4_result', JSON.stringify({ order: r, form: f })); navigate('/order/result')
    } catch (e) {
      setServerErr(e.message || 'ثبت سفارش ناموفق بود')
      setBusy(false)
    }
  }

  if (prods === null) return <div className="sf-root"><Header simple /><div className="sf-wrap"><Loading /></div></div>
  if (!rows.length) return (
    <div className="sf-root"><Header simple />
      <div className="sf-wrap"><div className="b4-state" style={{ paddingTop: 60 }}>
        <span className="em">🛒</span><h3>سبد خرید خالی است</h3>
        <p>برای تکمیل خرید، ابتدا کالا به سبد اضافه کنید.</p>
        <button className="b4-btn b4-btn-primary" onClick={() => navigate('/shop')}>مشاهده محصولات</button>
      </div></div>
    </div>
  )

  return (
    <div className="sf-root">
      {/* سربرگ ساده بدون تبلیغات */}
      <Header simple />
      <div className="sf-wrap">
        <div className="b4-steps" aria-label="مراحل خرید">
          <span className="b4-step done"><span className="n">✓</span> سبد</span>
          <span className="b4-step on"><span className="n">۲</span> اطلاعات و ارسال</span>
          <span className="b4-step"><span className="n">۳</span> پرداخت</span>
        </div>
        {serverErr && <ErrorBox message={`ثبت سفارش ناموفق بود: ${serverErr} — اطلاعات شما ذخیره مانده است؛ پس از اصلاح، دوباره «پرداخت و ثبت سفارش» را بزنید. اگر وجه کسر شده باشد، به‌صورت خودکار تا ۷۲ ساعت برمی‌گردد.`} />}

        <div className="b4-layout2">
          <div>
            {/* ۱ — اطلاعات تماس و آدرس */}
            <div className="b4-panel" style={{ marginBottom: 16 }}>
              <h2>اطلاعات تماس و آدرس تحویل</h2>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: 0 }}>
                <div className="b4-field">
                  <label htmlFor="cname">نام و نام خانوادگی <span className="req" aria-hidden="true">*</span></label>
                  <input id="cname" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })}
                    aria-invalid={!!errors.name} aria-describedby={errors.name ? 'e-name' : undefined} />
                  {errors.name && <div className="ferr" id="e-name">{errors.name}</div>}
                </div>
                <div className="b4-field">
                  <label htmlFor="cphone">شماره موبایل (برای پیگیری سفارش) <span aria-hidden="true">*</span></label>
                  <input id="cphone" inputMode="tel" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })}
                    placeholder="۰۹۱۲۳۴۵۶۷۸۹" aria-invalid={!!errors.phone} aria-describedby={errors.phone ? 'e-phone' : undefined} />
                  {errors.phone && <div className="ferr" id="e-phone">{errors.phone}</div>}
                  <div className="fhint">با همین شماره، وضعیت سفارش را در صفحه «پیگیری سفارش» می‌بینید — بدون تماس با پشتیبانی.</div>
                </div>
                <div className="b4-field">
                  <label htmlFor="ccity">شهر <span aria-hidden="true">*</span></label>
                  <select id="ccity" value={f.city} onChange={(e) => setF({ ...f, city: e.target.value })} aria-invalid={!!errors.city}>
                    <option value="">انتخاب شهر…</option>
                    {CITIES.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                  {errors.city && <div className="ferr">{errors.city}</div>}
                </div>
                <div className="b4-field">
                  <label htmlFor="caddr">نشانی کامل پستی <span aria-hidden="true">*</span></label>
                  <textarea id="caddr" value={f.address} onChange={(e) => setF({ ...f, address: e.target.value })}
                    placeholder="خیابان، کوچه، پلاک، واحد" aria-invalid={!!errors.address} />
                  {errors.address && <div className="ferr">{errors.address}</div>}
                </div>
                <div className="b4-field">
                  <label htmlFor="cpost">کد پستی (اختیاری)</label>
                  <input id="cpost" inputMode="numeric" value={f.postal_code} onChange={(e) => setF({ ...f, postal_code: e.target.value })} />
                </div>
                <div className="b4-field">
                  <label htmlFor="cnote">توضیح سفارش (اختیاری)</label>
                  <input id="cnote" value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} placeholder="مثلاً بسته‌بندی هدیه" />
                </div>
              </div>
            </div>

            {/* ۲ — روش ارسال با هزینه و زمان پیش از پرداخت */}
            <div className="b4-panel">
              <h2>روش ارسال</h2>
              {methods.map((m) => {
                const free = m.free_over_rial && subtotal - discount >= m.free_over_rial
                return (
                  <label className={`b4-shipopt ${mid === m.id ? 'on' : ''}`} key={m.id}>
                    <input type="radio" name="ship" checked={mid === m.id} onChange={() => setMid(m.id)} aria-label={`${m.name} — ${free ? 'رایگان' : toman(m.cost_rial)}`} />
                    <span className="si"><b>{m.name}</b><span>زمان تقریبی تحویل: {m.eta_fa}{free ? ' · ارسال رایگان برای این سفارش' : ''}</span></span>
                    <span className={`sc ${free ? 'free' : ''}`}>{free ? 'رایگان' : toman(m.cost_rial)}</span>
                  </label>
                )
              })}
              {!methods.length && <div className="b4-warnbox">روش‌های ارسال در حال بارگذاری است…</div>}
            </div>
          </div>

          {/* ۳ — مرور نهایی + هزینه نهایی پیش از پرداخت */}
          <div className="b4-panel" style={{ position: 'sticky', top: 84 }}>
            <h2>مرور نهایی سفارش</h2>
            {rows.map((x) => (
              <div className="b4-sumrow" key={x.variant_id} style={{ alignItems: 'flex-start' }}>
                <span style={{ maxWidth: '65%', lineHeight: 1.9 }}>{x.p.name} <span style={{ fontSize: '.74rem' }}>({x.v.label}) × {fa(x.qty)}</span></span>
                <span>{toman(x.v.price_rial * x.qty)}</span>
              </div>
            ))}
            <div className="b4-field" style={{ marginTop: 12 }}>
              <label htmlFor="fcoupon">کد تخفیف</label>
              <div className="b4-coupon">
                <input id="fcoupon" value={coupon} onChange={(e) => setCoupon(e.target.value)} />
                <button type="button" className="b4-btn b4-btn-ghost" style={{ minHeight: 44 }} onClick={() => revalidateCoupon(subtotal)}>اعمال</button>
              </div>
              {couponMsg && <div className={couponMsg.ok ? 'b4-okbox' : 'b4-errbox'} role="status" style={{ marginTop: 8 }}>{couponMsg.ok ? '✓ ' : '⚠️ '}{couponMsg.text}</div>}
            </div>
            <div className="b4-sumrow"><span>جمع کالاها</span><span>{toman(subtotal)}</span></div>
            {discount > 0 && <div className="b4-sumrow" style={{ color: 'var(--b-danger)' }}><span>تخفیف</span><span>− {toman(discount)}</span></div>}
            <div className="b4-sumrow"><span>هزینه ارسال</span><span>{ship === null ? '—' : ship === 0 ? 'رایگان' : toman(ship)}</span></div>
            <div className="b4-sumrow total"><span>مبلغ نهایی قابل پرداخت</span><b>{toman(total)}</b></div>
            <div className="fhint" style={{ marginBottom: 12 }}>این مبلغ نهایی است؛ در درگاه مبلغ دیگری از شما کسر نمی‌شود. پرداخت امن — اطلاعات کارت ذخیره نمی‌شود.</div>
            <button className="b4-btn b4-btn-primary loading-available" style={{ width: '100%', fontSize: '1rem' }}
              disabled={busy || !methods.length} onClick={pay} aria-busy={busy}>
              {busy ? 'در حال پردازش پرداخت…' : `پرداخت و ثبت سفارش — ${toman(total)}`}
            </button>
            <p style={{ fontSize: '.74rem', color: 'var(--b-ink2)', textAlign: 'center', lineHeight: 2, margin: '8px 0 0' }}>
              با ثبت سفارش، <a href="/pages/terms" style={{ color: 'var(--b-action)' }} onClick={(e) => { e.preventDefault(); navigate('/pages/terms') }}>شرایط خرید، ارسال و مرجوعی</a> را می‌پذیرید.
            </p>
          </div>
        </div>
      </div>
      <Footer content={{}} />
    </div>
  )
}
