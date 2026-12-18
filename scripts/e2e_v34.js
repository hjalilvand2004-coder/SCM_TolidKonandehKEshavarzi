/* e2e نسخه ۳٫۳٫۱ — ساختار دقیق دیجی‌کالا: تیکر، هدر، ناوبری، هیرو، سرویس‌ها، شگفت‌انگیز با تایمر،
   بنرها، کاروسل‌ها، دایره‌ها، صفحه محصول (گالری/جعبه خرید/تب‌ها)، صفحه سبد (خالی/کالا)، تسویه، درخواست بدون حساب، محتوای مدیر */
const { chromium } = require('playwright')

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8090'
let pass = 0, fail = 0
const ok = (cond, label) => { if (cond) { pass++; console.log('  ✅', label) } else { fail++; console.log('  ❌', label) } }

;(async () => {
  const browser = await chromium.launch()
  const ctx = await browser.newContext({ viewport: { width: 1500, height: 950 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('pageerror', (e) => errors.push(String(e.message).slice(0, 140)))

  // ۱) صفحه اصلی — ساختار دیجی‌کالا
  await page.goto(BASE + '/', { waitUntil: 'networkidle', timeout: 30000 })
  ok(await page.locator('.dk-ticker').isVisible(), 'نوار کمپین بالای سایت (تیکر)')
  ok(await page.locator('.dk-logo .dk-word').isVisible(), 'لوگو «کشتیارکالا» با لبخند قرمز')
  ok(await page.locator('.dk-search input').isVisible(), 'جستجوی گرد وسط هدر')
  ok((await page.locator('.dk-loginbtn').innerText()).includes('ورود'), 'دکمه «ورود | ثبت‌نام»')
  ok(await page.locator('.dk-navcat').isVisible(), 'ناوبری «دسته‌بندی کالاها»')
  ok(await page.locator('.dk-city').isVisible(), 'انتخاب شهر ارسال')
  ok(await page.locator('.dk-hero').isVisible(), 'هیرو کمپین تمام‌عرض تیره')
  ok(await page.locator('.dk-services .dk-serv').count() >= 6, `ردیف سرویس‌های دایره‌ای (${await page.locator('.dk-services .dk-serv').count()})`)
  ok(await page.locator('.dk-amazing').isVisible(), 'پنل شگفت‌انگیز قرمز')
  const t1 = await page.locator('.dk-amtimer').innerText()
  await page.waitForTimeout(1200)
  ok(await page.locator('.dk-amtimer').innerText() !== t1, `تایمر شمارشی زنده (${t1})`)
  ok(await page.locator('.dk-amcard').count() >= 2, `کارت‌های شگفت‌انگیز با درصد (${await page.locator('.dk-amcard').count()})`)
  ok((await page.locator('.dk-amcard .dk-badge').first().innerText()).includes('٪'), 'درصد تخفیف واقعی روی شگفت‌انگیز')
  ok(await page.locator('.dk-banners .dk-banner').count() === 4, 'چهار بنر کمپین')
  ok(await page.locator('.dk-section').count() >= 3, `کاروسل‌های دسته (${await page.locator('.dk-section').count()})`)
  ok((await page.locator('.dk-pcard .dk-prices').first().innerText()).includes('تومان'), 'قیمت تومانی با خط‌خورده')
  ok(await page.locator('.dk-circles .dk-circle').count() >= 3, 'دایره دسته‌ها')
  ok(await page.locator('.dk-chatbtn').isVisible(), 'حباب پشتیبانی شناور')
  ok(await page.locator('.dk-footer').isVisible(), 'فوتر ستونی + نوار اعتماد')
  await page.screenshot({ path: '/tmp/dk-1-home.png', fullPage: false })

  // ۲) صفحه محصول — گالری، جعبه خرید، تب‌ها
  await page.locator('.dk-pcard').first().click()
  await page.waitForTimeout(900)
  ok(await page.locator('.dk-bigimg').isVisible(), 'گالری بزرگ محصول')
  ok(await page.locator('.dk-thumbs .dk-thumb').count() === 4, 'چهار بندانگشتی گالری')
  ok(await page.locator('.dk-buybox').isVisible(), 'جعبه خرید چسبان (فروشنده + ضمانت‌ها)')
  ok((await page.locator('.dk-ctabuy').innerText()).includes('افزودن به سبد'), 'CTA قرمز «افزودن به سبد خرید»')
  ok(await page.locator('.dk-features .dk-feature').count() === 3, 'جعبه ویژگی‌ها سه‌تایی')
  await page.locator('.dk-tab', { hasText: 'مشخصات' }).click()
  ok(await page.locator('.dk-spec').isVisible(), 'تب مشخصات با جدول')
  await page.locator('.dk-tab', { hasText: 'معرفی' }).click()
  ok(await page.locator('.dk-crumb').isVisible(), 'مسیر راهنما (breadcrumb)')
  await page.screenshot({ path: '/tmp/dk-2-product.png' })

  // ۳) افزودن به سبد → صفحه سبد → تسویه با ورود درجا
  await page.locator('.dk-ctabuy').click()
  await page.waitForTimeout(400)
  await page.locator('.dk-cartbtn').click()
  await page.waitForTimeout(700)
  ok(await page.locator('.dk-cartmain h2').innerText() === 'سبد خرید', 'صفحه سبد خرید جدا (/shop/cart)')
  ok(await page.locator('.dk-citem').count() >= 1, `کالای اضافه‌شده در سبد (${await page.locator('.dk-citem').count()})`)
  ok((await page.locator('.dk-sumcard .row.total').innerText()).includes('تومان'), 'کارت جمع سبد با قیمت')
  ok(await page.locator('.dk-shipping').isVisible(), 'نوار ارسال رایگان')
  await page.screenshot({ path: '/tmp/dk-3-cart.png' })
  await page.locator('.dk-sumcard .dk-ctabuy').click()
  await page.waitForTimeout(500)
  ok(await page.locator('.shp-dialog.login').isVisible(), 'ورود خریدار درجا برای ثبت سفارش')
  await page.locator('.shp-dialog.login .dk-ctabuy').click()
  await page.waitForTimeout(2400)
  ok(await page.locator('.shp-dialog.done').isVisible(), 'سفارش با موفقیت ثبت شد')
  const ocode = (await page.locator('.shp-code').innerText()).trim()
  ok(/^SO-\d+/.test(ocode), `کد پیگیری صادر شد (${ocode})`)
  await page.locator('.shp-x').first().click()
  await page.waitForTimeout(300)

  // ۴) سبد خالی + بازدیدهای اخیر
  ok((await page.locator('.dk-cartmain').innerText()).includes('خالی'), 'حالت خالی سبد بعد از خرید')
  ok((await page.locator('.dk-section').innerText()).includes('بازدیدهای اخیر'), 'کاروسل «بازدیدهای اخیر شما»')
  await page.screenshot({ path: '/tmp/dk-4-empty.png' })

  // ۵) درخواست خرید بدون حساب از صفحه محصول
  await page.goto(BASE + '/shop', { waitUntil: 'networkidle' })
  ok(await page.locator('.dk-filters').isVisible(), 'فیلتر دسته کنار فهرست کالاها')
  await page.locator('.dk-pcard').first().click()
  await page.waitForTimeout(700)
  await page.locator('.dk-pghost').click()
  await page.waitForTimeout(300)
  await page.locator('.shp-inp').nth(0).fill('بازدیدکننده دیجی')
  await page.locator('.shp-inp').nth(1).fill('۰۹۱۲۰۰۰۰۰۰۰')
  await page.locator('.shp-dialog.login .dk-ctabuy').click()
  await page.waitForTimeout(900)
  ok((await page.locator('.shp-dialog.login').innerText()).includes('INQ'), 'درخواست خرید بدون حساب (INQ)')

  // ۶) مدیر: ذخیره محتوای جدید → انتشار فوری
  await page.evaluate(() => localStorage.removeItem('keshtyar_token'))
  await page.goto(BASE + '/login', { waitUntil: 'networkidle' })
  await page.getByText('مدیر سامانه', { exact: false }).first().click()
  await page.getByRole('button', { name: /ورود به سامانه/ }).click()
  await page.waitForSelector('.appshell', { timeout: 15000 })
  await page.getByRole('button', { name: /وب‌سایت و فروشگاه/ }).first().click()
  await page.waitForTimeout(1100)
  ok(await page.locator('.webcard').first().isVisible(), 'فرم محتوای وب‌سایت در پنل مدیر')
  await page.locator('.webcard input').first().fill('🎉 ویژه نوروز: ارسال رایگان برای همه سفارش‌ها — تا پایان هفته')
  await page.getByRole('button', { name: /ذخیره و انتشار/ }).click()
  await page.waitForTimeout(900)
  await page.goto(BASE + '/', { waitUntil: 'networkidle' })
  ok((await page.locator('.dk-ticker').innerText()).includes('نوروز'), 'محتوای ویرایش‌شده فوراً در ویترین منتشر شد')

  ok(errors.length === 0, `بدون خطای صفحه (${errors.length})` + (errors.length ? ' — ' + errors[0] : ''))
  console.log(`\nنتیجه e2e دیجی‌کالایی ۳٫۳٫۱: ${pass} موفق، ${fail} ناموفق`)
  await browser.close()
  process.exit(fail ? 1 : 0)
})().catch((e) => { console.error('✗ e2e:', e.message); process.exit(1) })
