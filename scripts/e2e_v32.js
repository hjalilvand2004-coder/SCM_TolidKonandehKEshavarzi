/* e2e نسخه ۳٫۲ — انتخاب‌گر طیف رنگی: پیش‌فرض مدیر → انتخاب شخصی → ماندگاری → کارت پیش‌فرض تم مدیر */
const { chromium } = require('playwright')

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8041'
let pass = 0, fail = 0
const ok = (cond, label) => { if (cond) { pass++; console.log('  ✅', label) } else { fail++; console.log('  ❌', label) } }

;(async () => {
  // ریست قطعی پیش‌فرض تم پیش از تست (بدون وابستگی به اجرای قبلی)
  const adm = await fetch(BASE + '/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'admin', password: 'Keshtyar@1405' }) }).then(r => r.json())
  await fetch(BASE + '/api/admin/settings/theme', { method: 'PUT', headers: { 'Content-Type': 'application/json',
    Authorization: 'Bearer ' + adm.access_token }, body: JSON.stringify({ mode: 'light', palette: 'emerald' }) })

  const browser = await chromium.launch()
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 860 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('pageerror', (e) => errors.push(String(e.message).slice(0, 140)))

  await page.goto(BASE + '/', { waitUntil: 'networkidle', timeout: 30000 })
  await page.getByRole('button', { name: /ورود/ }).first().click()
  await page.getByText('تولیدکننده', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.waitForTimeout(1500)

  // ۱) کاربر بدون انتخاب شخصی → پیش‌فرض مدیر (در این بانک: روز/زمرد)
  const pal0 = await page.evaluate(() => document.documentElement.dataset.palette)
  const mode0 = await page.evaluate(() => document.documentElement.className)
  ok(pal0 === 'emerald', `پیش‌فرض مدیر اعمال شد → palette=${pal0}`)
  ok(mode0.includes('light-theme'), 'حالت روز از پیش‌فرض مدیر')

  // ۲) انتخاب طیف «غروب» از پنل + برگشت به شب
  await page.locator('.theme-toggle').click()
  await page.waitForTimeout(400)
  ok(await page.locator('.themepop.open').isVisible(), 'پنل انتخاب تم باز شد')
  await page.screenshot({ path: '/tmp/v32-1-picker.png' })
  await page.locator('.palgrid button', { hasText: 'غروب' }).click()
  await page.waitForTimeout(300)
  const pal1 = await page.evaluate(() => document.documentElement.dataset.palette)
  ok(pal1 === 'sunset', `طیف غروب اعمال شد → palette=${pal1}`)
  await page.locator('.segmode button', { hasText: 'شب' }).click()
  await page.waitForTimeout(300)
  const mode1 = await page.evaluate(() => document.documentElement.className)
  ok(!mode1.includes('light-theme'), 'بازگشت به حالت شب')
  await page.screenshot({ path: '/tmp/v32-2-sunset-dark.png' })

  // ۳) ماندگاری پس از بارگذاری مجدد
  await page.reload({ waitUntil: 'networkidle' })
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.waitForTimeout(1200)
  const pal2 = await page.evaluate(() => document.documentElement.dataset.palette)
  const chosen = await page.evaluate(() => localStorage.getItem('keshtyar_theme_chosen'))
  ok(pal2 === 'sunset', `انتخاب شخصی ماندگار شد → ${pal2}`)
  ok(chosen === '1', 'پرچم «انتخاب شخصی» ثبت شد (بر پیش‌فرض مدیر مقدم)')

  // ۴) خروج → ورود مدیر → کارت «پیش‌فرض تم سامانه» + تغییر پیش‌فرض به رزگلد/شب
  await page.locator('.usercard .out').click()
  await page.waitForTimeout(600)
  await page.goto(BASE + '/', { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: /ورود/ }).first().click()
  await page.getByText('مدیر سامانه', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.waitForTimeout(1800)
  await page.getByRole('button', { name: /پنل مدیریت/ }).first().click()
  await page.waitForTimeout(1800)
  ok(await page.locator('.themecard').first().isVisible(), 'کارت پیش‌فرض تم در پنل مدیر')
  await page.locator('.themecard select').nth(0).selectOption('dark')
  await page.locator('.themecard select').nth(1).selectOption('rose')
  await page.locator('.themecard .okbtn').click()
  await page.waitForTimeout(800)
  const meta = await page.evaluate(async () => (await fetch('/api/meta/theme')).json())
  ok(meta.palette === 'rose' && meta.mode === 'dark', `پیش‌فرض جدید در meta → ${meta.mode}/${meta.palette}`)
  await page.screenshot({ path: '/tmp/v32-3-admin-themecard.png' })

  ok(errors.length === 0, `بدون خطای صفحه (${errors.length})` + (errors.length ? ' — ' + errors[0] : ''))
  console.log(`\nنتیجه e2e نسخه ۳٫۲: ${pass} موفق، ${fail} ناموفق`)
  await browser.close()
  process.exit(fail ? 1 : 0)
})().catch((e) => { console.error('✗ e2e:', e.message); process.exit(1) })
