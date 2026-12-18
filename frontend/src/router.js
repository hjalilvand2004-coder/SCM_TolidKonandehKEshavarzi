/* مسیریابی سبک — URL واقعی برای ویترین، فروشگاه و صفحه ورود پرسنل */
export function navigate(to) {
  window.history.pushState({}, '', to)
  window.dispatchEvent(new PopStateEvent('popstate'))
}
