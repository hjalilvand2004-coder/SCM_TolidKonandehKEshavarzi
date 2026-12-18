/* e2e مرورگر بسته پرتیبل واقعی — لاگین، میز کار، عملیات؛ شمارش خطاهای کنسول */
const { chromium } = require('playwright')

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8011'

;(async () => {
  const browser = await chromium.launch()
  const page = await browser.newPage({ viewport: { width: 1366, height: 860 } })
  const errors = []
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 120)) })
  page.on('pageerror', (e) => errors.push('PAGEERROR: ' + String(e.message).slice(0, 120)))

  await page.goto(BASE + '/', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(600)
  await page.screenshot({ path: '/tmp/e2e-1-landing.png' })

  // ورود → صفحه لاگین
  await page.getByRole('button', { name: /ورود/ }).first().click()
  await page.waitForTimeout(500)
  await page.screenshot({ path: '/tmp/e2e-2-login.png' })

  // چیپ تولیدکننده (پرکردن خودکار) + ورود
  await page.getByText('تولیدکننده', { exact: false }).first().click()
  await page.waitForTimeout(300)
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.waitForTimeout(1200)
  await page.screenshot({ path: '/tmp/e2e-3-dashboard.png' })

  // میز کار
  await page.getByRole('button', { name: /میز کار/ }).first().click()
  await page.waitForTimeout(1800)
  await page.screenshot({ path: '/tmp/e2e-4-workdesk.png', fullPage: true })

  // عملیات و فروش (تب‌ها)
  await page.getByRole('button', { name: /عملیات/ }).first().click()
  await page.waitForTimeout(1200)
  await page.screenshot({ path: '/tmp/e2e-5-ops.png' })
  for (const t of ['انبار و بچ‌ها', 'کانال‌های فروش', 'خرید و تأمین']) {
    const el = page.getByRole('button', { name: new RegExp(t) }).first()
    if (await el.count()) { await el.click(); await page.waitForTimeout(900) }
  }
  await page.screenshot({ path: '/tmp/e2e-6-ops-tabs.png' })

  console.log('console errors:', errors.length)
  errors.slice(0, 6).forEach((e) => console.log('  ⚠', e))
  await browser.close()
  process.exit(errors.length === 0 ? 0 : 2)
})().catch((e) => { console.error('E2E FAIL:', e.message); process.exit(1) })
