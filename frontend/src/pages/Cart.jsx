/* سبد خرید نسخه ۴ — تغییر تعداد و حذف، قیمت واحد و جمع از سرور (همیشه قیمت لحظه‌ای)،
   هشدار واضح تغییر قیمت/موجودی پیش از پرداخت، کد تخفیف با اعتبارسنجی سمت سرور،
   حالت خالی با مسیر بازگشت به خرید */
import { useEffect, useState } from 'react'
import { navigate } from '../router.js'
import { api } from '../api.js'
import { getCart, setQty, toman, fa, setSEO } from '../lib/cart4.js'
import { Header, Footer, Loading, Empty } from '../lib/ui4.jsx'

export default function Cart() {
  const [items, setItems] = useState(getCart())
  const [prods, setProds] = useState(null)
  const [coupon, setCoupon] = useState('')
  const [couponMsg, setCouponMsg] = useState(null) // {ok, text}
  const [discount, setDiscount] = useState(0)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    setSEO('سبد خرید | فروشگاه کشتیار', 'مرور و ویرایش سبد خرید — قیمت‌های لحظه‌ای و کد تخفیف', '/cart')
    api.get('/api/shop/products').then(setProds).catch(() => setProds([]))
    const on = () => setItems(getCart())
    window.addEventListener('cartchange', on)
    return () => window.removeEventListener('cartchange', on)
  }, [])

  const refresh = () => setItems(getCart())
  /* اتصال سبد به داده سرور: قیمت واحد فعلی + هشدار تغییر نسبت به اسنپ‌شات لحظه افزودن */
  const rows = items.map((x) => {
    let v, p
    for (const pp of (prods?.products || [])) for (const vv of (pp.variants || [])) if (vv.id === x.variant_id) { v = vv; p = pp }
    return { ...x, v, p, changed: v && x.snap && x.snap.price_rial !== v.price_rial }
  }).filter((x) => x.v && x.p)
  const subtotal = rows.reduce((s, x) => s + x.v.price_rial * x.qty, 0)
  const hasChange = rows.some((x) => x.changed)
  /* هشدار تغییر قیمت تا لحظه پرداخت می‌ماند — اسنپ‌شات فقط با خرید دوباره کارت به‌روز می‌شود */

  const applyCoupon = async () => {
    if (!coupon.trim()) return
    setBusy(true); setCouponMsg(null)
    try {
      const r = await api.post('/api/shop/coupon/validate', {
        code: coupon.trim(), subtotal_rial: subtotal,
        items: rows.map((x) => ({ product_id: x.p.id, line_total_rial: x.v.price_rial * x.qty })),
      })
      setDiscount(r.discount_rial)
      setCouponMsg({ ok: true, text: r.message })
    } catch (e) {
      setDiscount(0)
      setCouponMsg({ ok: false, text: e.message || 'کد تخفیف اعمال نشد' })
    } finally { setBusy(false) }
  }

  if (prods === null) return <div className="sf-root"><Header simple /><div className="sf-wrap"><Loading /></div></div>

  return (
    <div className="sf-root">
      <Header simple />
      <div className="sf-wrap">
        <nav className="b4-crumb" aria-label="مسیر">
          <button onClick={() => navigate('/')}>خانه</button> / <button onClick={() => navigate('/shop')}>فروشگاه</button> / <span>سبد خرید</span>
        </nav>
        {rows.length === 0 ? (
          <div className="b4-panel">
            <Empty em="🛒" title="سبد خرید شما خالی است"
              sub="می‌توانید از محصولات تازه برداشت باغ، سفارش خود را بسازید."
              ctaLabel="بازگشت به فروشگاه و شروع خرید" onCta={() => navigate('/shop')} />
          </div>
        ) : (
          <div className="b4-layout2" style={{ marginTop: 8 }}>
            <div className="b4-panel">
              <h2>سبد خرید ({fa(rows.reduce((s, x) => s + x.qty, 0))} کالا)</h2>
              {hasChange && (
                <div className="b4-warnbox" role="alert">
                  <span aria-hidden="true">ℹ️</span>
                  قیمت یکی از کالاها از زمان افزودن به سبد تغییر کرده است — قیمت‌های زیر قیمت به‌روز است و در پرداخت همان مبلغ اعمال می‌شود.
                </div>
              )}
              {rows.map((x) => (
                <div className="b4-crow" key={x.variant_id}>
                  <div className="b4-cimg" onClick={() => navigate(`/shop/product/${x.p.id}`)} style={{ cursor: 'pointer' }}>
                    <img src={x.p.images?.[0]?.url || '/img/pomegranate-box.jpg'} alt={x.p.images?.[0]?.alt || x.p.name} width="168" height="168" loading="lazy" />
                  </div>
                  <div className="b4-cinfo">
                    <b>{x.p.name}</b>
                    <span className="var">{x.v.label} · کد: <bdi dir="ltr">{x.v.sku}</bdi></span>
                    {x.changed && <div style={{ marginTop: 6 }}><span className="b4-badge warn">قیمت به‌روز شد</span></div>}
                    <div className="b4-pricebox" style={{ marginTop: 6 }}>
                      <span className="b4-price-new" style={{ fontSize: '.92rem' }}>{toman(x.v.price_rial)}</span>
                      <span className="b4-price-unit"> واحد</span>
                    </div>
                  </div>
                  <div className="b4-cside">
                    <div className="b4-qty">
                      <button onClick={() => { setQty(x.variant_id, x.qty - 1); refresh() }} aria-label="کاهش تعداد">−</button>
                      <b>{fa(x.qty)}</b>
                      <button onClick={() => { if (x.qty < x.v.stock_kg) { setQty(x.variant_id, x.qty + 1); refresh() } }} aria-label="افزایش تعداد" disabled={x.qty >= x.v.stock_kg}>+</button>
                    </div>
                    <b style={{ fontSize: '.95rem' }}>{toman(x.v.price_rial * x.qty)}</b>
                    <button className="b4-btn b4-btn-danger" style={{ minHeight: 34, fontSize: '.75rem', padding: '4px 12px' }}
                      onClick={() => { setQty(x.variant_id, 0); refresh() }}>حذف</button>
                  </div>
                </div>
              ))}
            </div>

            <div className="b4-panel">
              <h2>خلاصه سفارش</h2>
              <div className="b4-field">
                <label htmlFor="coupon">کد تخفیف</label>
                <div className="b4-coupon">
                  <input id="coupon" value={coupon} onChange={(e) => setCoupon(e.target.value)} placeholder="مثلاً NOWRUZ1405" aria-invalid={couponMsg && !couponMsg.ok} />
                  <button className="b4-btn b4-btn-ghost" style={{ minHeight: 44 }} disabled={busy} onClick={applyCoupon}>{busy ? '…' : 'اعمال'}</button>
                </div>
                {couponMsg && <div className={couponMsg.ok ? 'b4-okbox' : 'b4-errbox'} role="status" style={{ marginTop: 8 }}>{couponMsg.ok ? '✓ ' : '⚠️ '}{couponMsg.text}</div>}
                <div className="fhint">کد تخفیف در تکمیل خرید هم قابل اعمال است؛ بهترین تخفیف محاسبه می‌شود.</div>
              </div>
              <div className="b4-sumrow"><span>جمع کالاها</span><span>{toman(subtotal)}</span></div>
              {discount > 0 && <div className="b4-sumrow" style={{ color: 'var(--b-danger)' }}><span>تخفیف کد</span><span>− {toman(discount)}</span></div>}
              <div className="b4-sumrow" style={{ fontSize: '.8rem' }}><span>هزینه ارسال</span><span>پس از انتخاب شهر و روش، در تکمیل خرید اعلام می‌شود</span></div>
              <div className="b4-sumrow total"><span>مبلغ قابل پرداخت (بدون ارسال)</span><b>{toman(subtotal - discount)}</b></div>
              <button className="b4-btn b4-btn-primary" style={{ width: '100%', marginTop: 12 }}
                onClick={() => navigate(discount > 0 ? `/checkout?coupon=${encodeURIComponent(coupon.trim())}` : '/checkout')}>
                ادامه و تکمیل خرید ←
              </button>
            </div>
          </div>
        )}
      </div>
      <Footer content={{}} />
    </div>
  )
}
