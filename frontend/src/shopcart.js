/* سبد خرید مشترک ویترین/فروشگاه — در localStorage؛ پس از ورود خریدار به رزرو واقعی تبدیل می‌شود */
const KEY = 'keshtyar_cart'

export const getCart = () => {
  try { return JSON.parse(localStorage.getItem(KEY) || '[]') } catch { return [] }
}
export const setCart = (items) => {
  try { localStorage.setItem(KEY, JSON.stringify(items)) } catch { /* حالت خصوصی */ }
  window.dispatchEvent(new Event('cartchange'))
}
export const addToCart = (id, qty = 1) => {
  const items = getCart()
  const it = items.find((x) => x.id === id)
  if (it) it.qty = Math.min(9, it.qty + qty)
  else items.push({ id, qty: Math.min(9, qty) })
  setCart(items)
  return items.find((x) => x.id === id)?.qty
}
export const setQty = (id, qty) => {
  let items = getCart()
  if (qty <= 0) items = items.filter((x) => x.id !== id)
  else { const it = items.find((x) => x.id === id); if (it) it.qty = Math.min(9, qty) }
  setCart(items)
}
export const clearCart = () => setCart([])
export const cartCount = () => getCart().reduce((s, x) => s + x.qty, 0)
export const toman = (rial) => `${Number(rial / 10).toLocaleString('fa-IR')} تومان`
