/* e2e نسخه ۳٫۳ — ویترین عمومی، فروشگاه دیجیتال، سبد/تسویه خریدار، درخواست بدون حساب، مدیریت محتوا، ورود پرسنل */
const { chromium } = require('playwright')

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8074'
let pass = 0, fail = 0
const ok = (cond, label) => { if (cond) { pass++; console.log('  ✅', label) } else { fail++; console.log('  ❌', label) } }

;(async () => {
  // ریست قطعی محتوا به پیش‌فرض (بدون وابستگی به اجرای قبلی)
  const adm = await fetch(BASE + '/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'admin', password: 'Keshtyar@1405' }) }).then(r => r.json())
  await fetch(BASE + '/api/admin/shop-content', { method: 'PUT', headers: { 'Content-Type': 'application/json',
    Authorization: 'Bearer ' + adm.access_token }, body: JSON.stringify({ content: { hero_badge: 'فروش آنلاین مستقیم از باغ — بدون واسطه',
    banners: [
      { title: 'انار و انگور تازه برداشت', sub: 'امروز از باغ، فردا روی میز شما', cta: 'خرید میوه تازه' },
      { title: 'زعفران و خشکبار ممتاز', sub: 'بسته‌بندی هدیه', cta: 'مشاهده' },
      { title: 'آب‌انار طبیعی ۱۰۰٪', sub: 'بدون شکر افزوده', cta: 'سفارش دهید' },
    ], about_title: 'مجموعه کشت و صنعت کشتیار', about_body: 'از زمین تا سفره با رهگیری بچ.', stats: [['۱۲', 'قطعه باغ']], contact: { phone: '۰۲۱-۹۱۰۰۰۰۰۰', address: 'زرین‌دشت', hours: '۸ تا ۱۸', instagram: '@keshtyar360' } } }) })

  const browser = await chromium.launch()
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 860 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('pageerror', (e) => errors.push(String(e.message).slice(0, 140)))

  // ۱) ویترین عمومی — مسیر برجسته فروشگاه
  await page.goto(BASE + '/', { waitUntil: 'networkidle', timeout: 30000 })
  ok(await page.locator('.sf-shopbtn').first().isVisible(), 'دکمه برجسته «ورود به فروشگاه» در هدر')
  ok(await page.locator('.sf-cta').first().isVisible(), 'CTA فروشگاه در هیرو')
  ok(await page.locator('.sf-staff').first().isVisible(), 'لینک ورود پرسنل جدا در هدر')
  await page.waitForTimeout(600)
  ok(await page.locator('.sf-card').count() >= 4, `کارت محصول واقعی در ویترین (${await page.locator('.sf-card').count()})`)
  ok((await page.locator('.sf-herotxt h1').innerText()).includes('انار'), 'محتوای مدیر در هیرو (بنر اصلی)')
  await page.screenshot({ path: '/tmp/v33-1-storefront.png' })

  // ۲) ورود به فروشگاه + جستجو + کارت محصول
  await page.locator('.sf-shopbtn').first().click()
  await page.waitForTimeout(900)
  ok(page.url().endsWith('/shop'), 'مسیر /shop فعال است')
  ok(await page.locator('.sf-cat').count() >= 3, 'چیپ دسته‌ها در فروشگاه')
  await page.screenshot({ path: '/tmp/v33-2-shop.png' })

  // ۳) افزودن به سبد از مودال محصول و تسویه با ورود خریدار درجا
  await page.locator('.sf-card').first().click()
  await page.waitForTimeout(400)
  ok(await page.locator('.shp-dialog').isVisible(), 'مودال جزئیات محصول')
  await page.locator('.sf-cta.wide').click()
  await page.waitForTimeout(300)
  await page.locator('.sf-cartbtn').first().click()
  await page.waitForTimeout(400)
  await page.locator('.cartd .sf-cta.wide').click()
  await page.waitForTimeout(400)
  ok(await page.locator('.shp-dialog.login').isVisible(), 'ورود خریدار درجا برای تسویه')
  await page.locator('.shp-dialog.login .sf-cta').click()
  await page.waitForTimeout(2200)
  ok(await page.locator('.shp-dialog.done').isVisible(), 'پرداخت و ثبت سفارش موفق')
  const ocode = (await page.locator('.shp-code').innerText()).trim()
  ok(/^SO-\d+/.test(ocode), `کد سفارش صادر شد (${ocode})`)
  await page.locator('.shp-brow .sf-cta').click()
  await page.waitForTimeout(700)
  ok(await page.locator('.shp-track').isVisible(), 'پیگیری سفارش از ویترین عمومی')
  await page.screenshot({ path: '/tmp/v33-3-order.png' })
  await page.locator('.shp-x').first().click()

  // ۴) درخواست خرید بدون حساب
  await page.evaluate(() => localStorage.removeItem('keshtyar_token'))
  await page.reload({ waitUntil: 'networkidle' })
  await page.waitForTimeout(600)
  await page.locator('.sf-card').first().click()
  await page.waitForTimeout(300)
  await page.locator('.shp-ghost').click()
  await page.waitForTimeout(300)
  await page.locator('.shp-inp').nth(0).fill('بازدیدکننده آزمون')
  await page.locator('.shp-inp').nth(1).fill('۰۹۱۲۰۰۰۰۰۰۰')
  await page.locator('.shp-dialog.login .sf-cta').click()
  await page.waitForTimeout(900)
  ok((await page.locator('.shp-dialog.login').innerText()).includes('INQ'), 'درخواست خرید بدون حساب ثبت شد (INQ)')

  // ۵) ورود پرسنل صفحه جدا + مدیریت محتوا
  await page.goto(BASE + '/login', { waitUntil: 'networkidle' })
  ok(await page.locator('.lgcard').isVisible(), 'صفحه ورود پرسنل جدا (/login)')
  await page.getByText('مدیر سامانه', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.getByRole('button', { name: /وب‌سایت و فروشگاه/ }).first().click()
  await page.waitForTimeout(1200)
  ok(await page.locator('.webcard').first().isVisible(), 'کارت مدیریت محتوای وب‌سایت')
  await page.locator('.webcard input').first().fill('فروش ویژه پاییز — مستقیم از باغ')
  await page.locator('.webcard .okbtn').click()
  await page.waitForTimeout(900)
  const meta = await page.evaluate(async () => (await fetch('/api/shop/content')).json())
  ok(meta.hero_badge === 'فروش ویژه پاییز — مستقیم از باغ', 'محتوای ویرایش‌شده در ویترین عمومی منتشر شد')
  await page.screenshot({ path: '/tmp/v33-4-admin-web.png' })

  ok(errors.length === 0, `بدون خطای صفحه (${errors.length})` + (errors.length ? ' — ' + errors[0] : ''))
  console.log(`\nنتیجه e2e فروشگاه ۳٫۳: ${pass} موفق، ${fail} ناموفق`)
  await browser.close()
  process.exit(fail ? 1 : 0)
})().catch((e) => { console.error('✗ e2e:', e.message); process.exit(1) })
