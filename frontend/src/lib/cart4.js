/* کتابخانه خرید نسخه ۴ — سبد فقط شناسه تنوع + تعداد نگه می‌دارد (قیمت همیشه از سرور)،
   اسنپ‌شات قیمت برای هشدار تغییر، ذخیره پیش‌نویس تسویه، شناسه نشست ناشناس برای تحلیل تجمیعی */
const CART_KEY = 'v4_cart'
const DRAFT_KEY = 'v4_checkout_draft'
const SESS_KEY = 'v4_session'

export function session() {
  let s = localStorage.getItem(SESS_KEY)
  if (!s) { s = 'S' + Math.random().toString(36).slice(2, 12); localStorage.setItem(SESS_KEY, s) }
  return s
}

export const getCart = () => { try { return JSON.parse(localStorage.getItem(CART_KEY) || '[]') } catch { return [] } }
export const saveCart = (items) => { localStorage.setItem(CART_KEY, JSON.stringify(items)); window.dispatchEvent(new Event('cartchange')) }
export const cartCount = () => getCart().reduce((s, x) => s + x.qty, 0)
export const addToCart = (variant, qty = 1) => {
  const items = getCart()
  const found = items.find((x) => x.variant_id === variant.id)
  if (found) found.qty = Math.min(99, found.qty + qty)
  else items.push({ variant_id: variant.id, qty, snap: { price_rial: variant.price_rial, name: variant.name, label: variant.label } })
  saveCart(items)
}
export const setQty = (variantId, qty) => {
  let items = getCart().filter((x) => x.variant_id !== variantId)
  if (qty > 0) {
    const old = getCart().find((x) => x.variant_id === variantId)
    items.push({ variant_id: variantId, qty: Math.min(99, qty), snap: old?.snap })
    items.sort((a, b) => a.variant_id - b.variant_id)
  }
  saveCart(items)
}
export const clearCart = () => saveCart([])

/* اسنپ‌شات قیمت را پس از دیدن کارت سبد به‌روز می‌کند تا هشدار فقط برای تغییر واقعی جدید بیاید */
export const refreshSnap = (variantId, price_rial) => {
  const items = getCart()
  const it = items.find((x) => x.variant_id === variantId)
  if (it?.snap) { it.snap.price_rial = price_rial; saveCart(items) }
}

export const getDraft = () => { try { return JSON.parse(localStorage.getItem(DRAFT_KEY) || '{}') } catch { return {} } }
export const saveDraft = (patch) => localStorage.setItem(DRAFT_KEY, JSON.stringify({ ...getDraft(), ...patch }))
export const clearDraft = () => localStorage.removeItem(DRAFT_KEY)

/* تومن — همه نمایش‌های سایت به تومان یکدست‌اند (ریال داخلی ÷۱۰) */
export const toman = (rial) => `${Number(Math.round((rial || 0) / 10)).toLocaleString('fa-IR')} تومان`
export const fa = (n) => Number(n).toLocaleString('fa-IR')

/* SEO: عنوان و توضیح یکتای هر صفحه + canonical */
export function setSEO(title, description, canonicalPath) {
  document.title = title
  let m = document.querySelector('meta[name="description"]')
  if (!m) { m = document.createElement('meta'); m.name = 'description'; document.head.appendChild(m) }
  m.content = description || ''
  let c = document.querySelector('link[rel="canonical"]')
  if (!c) { c = document.createElement('link'); c.rel = 'canonical'; document.head.appendChild(c) }
  c.href = location.origin + (canonicalPath || location.pathname)
  const ld = document.getElementById('ld-json')
  if (ld) ld.remove()
}
export function setJSONLD(obj) {
  let ld = document.getElementById('ld-json')
  if (!ld) { ld = document.createElement('script'); ld.id = 'ld-json'; ld.type = 'application/ld+json'; document.head.appendChild(ld) }
  ld.textContent = JSON.stringify(obj)
}
