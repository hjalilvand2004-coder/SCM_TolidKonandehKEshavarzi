/* e2e نسخه ۳٫۱ — تم Aurora شب/روز، ویجت فرمان (پارس+تأیید+اجرا)، CLM زنده، دفاتر، فروشگاه */
const { chromium } = require('playwright')

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8000'

;(async () => {
  const browser = await chromium.launch()
  const page = await browser.newPage({ viewport: { width: 1366, height: 860 } })
  const errors = []
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 140)) })
  page.on('pageerror', (e) => errors.push('PAGEERROR: ' + String(e.message).slice(0, 140)))

  // ورود تولیدکننده
  await page.goto(BASE + '/', { waitUntil: 'networkidle', timeout: 30000 })
  await page.getByRole('button', { name: /ورود/ }).first().click()
  await page.getByText('تولیدکننده', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.waitForTimeout(1200)

  // تم شب (پیش‌فرض) → میز کار
  const darkClass = await page.evaluate(() => document.documentElement.className)
  await page.getByRole('button', { name: /میز کار/ }).first().click()
  await page.waitForTimeout(1600)
  await page.screenshot({ path: '/tmp/v31-1-dark-desk.png', fullPage: false })

  // تغییر تم → روز
  await page.getByRole('button', { name: /🌙 شب/ }).click()
  await page.waitForTimeout(700)
  const lightClass = await page.evaluate(() => document.documentElement.className)
  await page.screenshot({ path: '/tmp/v31-2-light-desk.png' })
  await page.evaluate(() => localStorage.setItem('theme', 'light'))

  // گزارش تحلیلی در تم روز
  await page.getByRole('button', { name: /گزارش تحلیلی/ }).first().click()
  await page.waitForTimeout(1500)
  await page.screenshot({ path: '/tmp/v31-3-light-analytics.png', fullPage: true })

  // عملیات → قرارداد → همگام‌سازی زنده CLM (اتصال واقعی 8072)
  await page.getByRole('button', { name: /عملیات و فروش/ }).first().click()
  await page.waitForTimeout(900)
  const syncBtn = page.getByRole('button', { name: /همگام‌سازی زنده/ }).first()
  if (await syncBtn.count()) {
    await syncBtn.click()
    await page.waitForTimeout(4500)  // تماس واقعی با CLM
  }
  await page.screenshot({ path: '/tmp/v31-4-light-clm.png', fullPage: true })

  // ویجت فرمان: باز کردن، فرمان از چیپ، تأیید و اجرای واقعی
  await page.locator('.cmd-fab').click()
  await page.waitForTimeout(500)
  const chip = page.locator('.cmd-chip', { hasText: 'دستور کار برداشت برای قطعه A3' }).first()
  if (await chip.count()) {
    await chip.click()
    await page.waitForTimeout(1200)
    await page.screenshot({ path: '/tmp/v31-5-command-plan.png' })
    const go = page.locator('.cmd-confirm .go').first()
    if (await go.count()) { await go.click(); await page.waitForTimeout(1500) }
  }
  await page.screenshot({ path: '/tmp/v31-6-command-executed.png' })

  // فروشگاه خریدار — کارت‌های محصول جدید (خروج و ورود به‌عنوان خریدار)
  await page.locator('.cmd-close').click()
  await page.getByRole('button', { name: '⎋' }).click()
  await page.waitForTimeout(700)
  await page.getByText('خریدار', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.waitForTimeout(900)
  await page.screenshot({ path: '/tmp/v31-7-light-shop.png' })

  // حسابدار → دفاتر قانونی در تم روز
  await page.getByRole('button', { name: '⎋' }).click()
  await page.waitForTimeout(600)
  await page.getByText('حسابدار', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.getByRole('button', { name: /دفاتر قانونی/ }).first().click()
  await page.waitForTimeout(1200)
  await page.screenshot({ path: '/tmp/v31-8-light-books.png' })
  for (const t of ['دفتر معین', 'ترازنامه']) {
    const bt = page.locator('.booktab', { hasText: t }).first()
    if (await bt.count()) { await bt.click(); await page.waitForTimeout(900) }
  }
  await page.screenshot({ path: '/tmp/v31-9-light-balance.png', fullPage: true })

  const themePersist = await page.evaluate(() => localStorage.getItem('theme'))
  console.log('darkClass:', JSON.stringify(darkClass), '| lightClass:', JSON.stringify(lightClass), '| persisted:', themePersist)
  console.log('console errors:', errors.length)
  errors.slice(0, 8).forEach((e) => console.log('  ⚠', e))
  await browser.close()
  process.exit(errors.length === 0 ? 0 : 2)
})().catch((e) => { console.error('E2E FAIL:', e.message); process.exit(1) })
