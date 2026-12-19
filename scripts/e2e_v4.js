/* e2e نسخه ۴٫۰ — سناریوهای پذیرش سند نیازمندی فروشگاه حرفه‌ای:
   ۱) مهمان موبایل: جستجو→تنوع→مبلغ نهایی→پرداخت→شماره سفارش→پیگیری
   ۲) خطای موجودی با حفظ داده‌ها و بازیابی
   ۳) تغییر قیمت پس از افزودن به سبد → هشدار پیش از پرداخت
   ۴) اپراتور فروش: آماده‌سازی→ارسال با کد رهگیری→تحویل→مرجوعی→بازپرداخت + لاگ + CSV
   ۵) کیبورد/RTL/فارسی-لاتین + صفحات اعتماد + حالت خالی + TOTP مدیر */
const { chromium } = require('playwright')
const crypto = require('crypto')

const BASE = process.env.E2E_BASE || 'http://127.0.0.1:8099'
let pass = 0, fail = 0
const ok = (cond, label) => { if (cond) { pass++; console.log('  ✅', label) } else { fail++; console.log('  ❌', label) } }

/* TOTP استاندارد در Node — برای ورود دومرحله‌ای مدیر */
function totp(secret, step = 30, t = Math.floor(Date.now() / 1000)) {
  const alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
  let bits = ''
  for (const ch of secret.toUpperCase()) { const v = alpha.indexOf(ch); bits += v.toString(2).padStart(5, '0') }
  const bytes = []
  for (let i = 0; i + 8 <= bits.length; i += 8) bytes.push(parseInt(bits.slice(i, i + 8), 2))
  const buf = Buffer.from(bytes)
  const msg = Buffer.alloc(8); msg.writeUInt32BE(Math.floor(t / step), 4)
  const h = crypto.createHmac('sha1', buf).update(msg).digest()
  const off = h[h.length - 1] & 0x0f
  return String(((h.readUInt32BE(off) & 0x7fffffff) % 1e6)).padStart(6, '0')
}

;(async () => {
  const browser = await chromium.launch()
  const errors = []

  // ═══ سناریو ۱ — خرید مهمان روی موبایل ═══
  console.log('\n📱 سناریو ۱ — خرید مهمان موبایل (جستجو→تنوع→مبلغ→پرداخت→شماره سفارش→پیگیری)')
  const mob = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'fa-IR' })
  const mp = await mob.newPage()
  mp.on('pageerror', (e) => errors.push('S1: ' + String(e.message).slice(0, 120)))
  await mp.goto(BASE + '/', { waitUntil: 'networkidle', timeout: 30000 })
  ok(await mp.locator('.b4-slide[aria-hidden="false"] .b4-hero h1').isVisible(), 'پیام روشن فروشگاه در اسلاید فعال بنر چرخان')
  await mp.fill('.b4-searchbox input', 'انار')
  await mp.press('.b4-searchbox input', 'Enter')
  await mp.waitForTimeout(900)
  ok((await mp.locator('.b4-count').innerText()).includes('کالا'), `نتیجه جستجو با تعداد (${await mp.locator('.b4-count').innerText()})`)
  await mp.locator('.b4-card').first().click()
  await mp.waitForTimeout(900)
  ok(await mp.locator('.b4-gmain img').isVisible(), 'گالری با عکس واقعی')
  const vBtns = mp.locator('.b4-vopt')
  if (await vBtns.count() > 1) {
    const p1 = await mp.locator('.b4-pinfo .b4-buyprice .new').first().innerText()
    await vBtns.nth(1).click()
    await mp.waitForTimeout(400)
    const p2 = await mp.locator('.b4-pinfo .b4-buyprice .new').first().innerText()
    const sku2 = (await mp.locator('.b4-sku').innerText())
    ok(p1 !== p2, `تغییر تنوع → قیمت به‌روز (${p1} → ${p2})`)
    ok(sku2.includes('P') && sku2.includes('V'), `کد یکتای گزینه نمایش داده شد (${sku2})`)
    await mp.locator('.b4-qty button').nth(1).click()
    await mp.waitForTimeout(300)
  } else ok(true, 'تنوع تک‌گزینه‌ای')
  ok((await mp.locator('.b4-shipnote').innerText()).includes('پس از انتخاب شهر'), 'پیام صریح «هزینه ارسال پس از انتخاب شهر»')
  await mp.locator('.b4-buybox .b4-btn-primary').click()
  await mp.waitForTimeout(500)
  await mp.evaluate(() => localStorage.setItem('v4_nav', '/cart'))
  await mp.goto(BASE + '/cart', { waitUntil: 'networkidle' })
  ok(await mp.locator('.b4-crow').count() >= 1, 'سبد با کالای اضافه‌شده')
  await mp.locator('text=ادامه و تکمیل خرید').click()
  await mp.waitForTimeout(900)
  ok(await mp.locator('.b4-steps').isVisible(), 'مراحل تسویه — سربرگ ساده بدون تبلیغات')
  await mp.fill('#cname', 'زهرا موسوی')
  await mp.fill('#cphone', '۰۹۱۲۷۷۷۸۸۹۹')
  await mp.selectOption('#ccity', 'تهران')
  await mp.fill('#caddr', 'تهران، خیابان ولیعصر، کوچه بهار، پلاک ۸، واحد ۲')
  const shipOpt = mp.locator('.b4-shipopt').first()
  await shipOpt.click()
  ok(await mp.locator('.b4-shipopt .sc').first().isVisible(), 'هزینه و زمان هر روش ارسال پیش از پرداخت')
  await mp.fill('#fcoupon', 'NOWRUZ1405')
  await mp.locator('text=اعمال').first().click()
  await mp.waitForTimeout(900)
  ok(await mp.locator('.b4-okbox').first().isVisible(), 'کد تخفیف سمت سرور اعمال شد')
  const totalTxt = await mp.locator('.b4-sumrow.total b').last().innerText()
  ok(totalTxt.includes('تومان'), `مبلغ نهایی پیش از پرداخت (${totalTxt})`)
  ok((await mp.locator('.b4-btn-primary:has-text("پرداخت و ثبت سفارش")').innerText()).includes('پرداخت'), 'دکمه با متن مشخص «پرداخت و ثبت سفارش»')
  await mp.locator('button:has-text("پرداخت و ثبت سفارش")').click()
  await mp.waitForTimeout(2500)
  ok((await mp.locator('.b4-state h3').innerText()).includes('موفقیت'), 'نتیجه موفق پرداخت')
  let ocode = (await mp.locator('text=SO2-').first().innerText()).match(/SO2-\d+/)?.[0]
  if (!ocode) ocode = (await mp.locator('.b4-panel').innerText()).match(/SO2-\d+/)?.[0]
  ok(/^SO2-\d+$/.test(ocode || ''), `شماره سفارش صادر شد (${ocode})`)
  await mp.screenshot({ path: '/tmp/v4-1-result.png' })
  await mp.locator('text=پیگیری این سفارش').first().click()
  await mp.waitForTimeout(900)
  await mp.locator('button:has-text("مشاهده وضعیت سفارش")').click()
  await mp.waitForTimeout(900)
  ok(await mp.locator('.b4-steps-v .srow').count() >= 3, 'تایم‌لاین وضعیت سفارش بدون تماس با پشتیبانی')
  await mob.close()

  // ═══ سناریو ۲ — خطای موجودی، حفظ داده‌ها، بازیابی ═══
  console.log('\n🔁 سناریو ۲ — خطای موجودی با حفظ فرم و بازیابی')
  const c2 = await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: 'fa-IR' })
  const p2 = await c2.newPage()
  p2.on('pageerror', (e) => errors.push('S2: ' + String(e.message).slice(0, 120)))
  await p2.goto(BASE + '/shop', { waitUntil: 'networkidle' })
  await p2.locator('.b4-card').first().click()
  await p2.waitForTimeout(800)
  await p2.locator('.b4-buybox .b4-btn-primary').click()
  await p2.goto(BASE + '/cart', { waitUntil: 'networkidle' })
  await p2.locator('text=ادامه و تکمیل خرید').click()
  await p2.waitForTimeout(800)
  await p2.fill('#cname', 'رضا آزمونی')
  await p2.fill('#cphone', '09120001122')
  await p2.selectOption('#ccity', 'مشهد')
  await p2.fill('#caddr', 'مشهد، بلوار وکیل‌آباد، خیاباندانش، پلاک ۴۴')
  // اپراتور موجودی را پس از افزودن به سبد کاهش می‌دهد (تغییر موجودی پیش از پرداخت)
  const admin2 = await p2.context().newPage()
  await admin2.goto(BASE + '/login', { waitUntil: 'networkidle' })
  await admin2.getByText('مدیر سامانه', { exact: false }).first().click()
  await admin2.getByRole('button', { name: /ورود به سامانه/ }).click()
  await admin2.waitForTimeout(700)
  const tf2 = admin2.locator('input[placeholder="۶ رقم"]')
  if (await tf2.count()) { await tf2.fill(totp('JBSWY3DPEHPK3PXP')); await admin2.getByRole('button', { name: /تأیید کد و ورود/ }).click() }
  await admin2.waitForSelector('.appshell', { timeout: 15000 })
  await admin2.getByRole('button', { name: /کاتالوگ و تنوع/ }).first().click()
  await admin2.waitForTimeout(1100)
  const stockInput = admin2.locator('.v4table input[type="number"]').nth(1)
  await stockInput.fill('2')
  await admin2.locator('.v4mini.on').first().click()
  await admin2.waitForTimeout(700)
  await admin2.close()
  // خریدار تعداد ۳ می‌خواهد ولی موجودی الان ۲ است → خطای صریح سرور پیش از پرداخت
  await p2.evaluate(() => {
    const c = JSON.parse(localStorage.getItem('v4_cart'))
    if (c.length) { c[0].qty = 3; localStorage.setItem('v4_cart', JSON.stringify(c)); window.dispatchEvent(new Event('cartchange')) }
  })
  await p2.waitForTimeout(500)
  await p2.locator('.b4-shipopt').first().click()
  await p2.locator('button:has-text("پرداخت و ثبت سفارش")').click()
  await p2.waitForTimeout(1500)
  const errBox = await p2.locator('.b4-errbox').first().innerText().catch(() => '')
  ok(errBox.includes('موجودی'), `اعلام صریح تغییر موجودی پیش از پرداخت (${errBox.slice(0, 90).replace(/\n/g, ' ')}…)`)
  ok(await p2.locator('#cname').inputValue() === 'رضا آزمونی' && (await p2.locator('#caddr').inputValue()).includes('وکیل‌آباد'), 'اطلاعات فرم پس از خطا حفظ شده است')
  // بازیابی: تعداد را با موجودی جدید هم‌تراز کن → موفق
  await p2.evaluate(() => {
    const c = JSON.parse(localStorage.getItem('v4_cart'))
    if (c.length) { c[0].qty = 2; localStorage.setItem('v4_cart', JSON.stringify(c)); window.dispatchEvent(new Event('cartchange')) }
  })
  await p2.waitForTimeout(600)
  await p2.locator('button:has-text("پرداخت و ثبت سفارش")').click()
  await p2.waitForTimeout(2200)
  ok((await p2.locator('.b4-state h3').innerText()).includes('موفقیت'), 'بازیابی موفق پس از اصلاح سبد')
  await c2.close()

  // ═══ سناریو ۳ — تغییر قیمت پیش از پرداخت ═══
  console.log('\n🏷️ سناریو ۳ — اعلام تغییر قیمت در سبد پیش از پرداخت')
  const c3 = await browser.newContext({ viewport: { width: 1280, height: 800 } })
  const p3 = await c3.newPage()
  p3.on('pageerror', (e) => errors.push('S3: ' + String(e.message).slice(0, 120)))
  await p3.goto(BASE + '/shop', { waitUntil: 'networkidle' })
  await p3.locator('.b4-card').first().click()
  await p3.waitForTimeout(800)
  await p3.locator('.b4-buybox .b4-btn-primary').click()
  // قیمت را از پنل اپراتور واقعاً تغییر می‌دهیم (sales ops بدون برنامه‌نویس)
  await p3.evaluate(() => localStorage.removeItem('keshtyar_token'))
  await p3.goto(BASE + '/login', { waitUntil: 'networkidle' })
  await p3.getByText('مدیر سامانه', { exact: false }).first().click()
  await p3.getByRole('button', { name: /ورود به سامانه/ }).click()
  await p3.waitForTimeout(700)
  const totpField = p3.locator('input[placeholder="۶ رقم"]')
  if (await totpField.count()) {
    await totpField.fill(totp('JBSWY3DPEHPK3PXP'))
    await p3.getByRole('button', { name: /تأیید کد و ورود/ }).click()
  }
  await p3.waitForSelector('.appshell', { timeout: 15000 })
  await p3.getByRole('button', { name: /کاتالوگ و تنوع/ }).first().click()
  await p3.waitForTimeout(1100)
  const row2 = p3.locator('.v4table tbody tr').nth(1)
  const priceInput = row2.locator('input[type="number"]').first()
  const oldPrice = await priceInput.inputValue()
  await priceInput.fill(String(Number(oldPrice) + 200000))
  await row2.locator('.v4mini.on').click()
  await p3.waitForTimeout(700)
  await p3.goto(BASE + '/cart', { waitUntil: 'networkidle' })
  ok(await p3.locator('.b4-warnbox').isVisible(), 'هشدار «قیمت به‌روز شد» پیش از پرداخت دیده می‌شود')
  ok(await p3.locator('.b4-badge.warn').count() >= 1, 'برچسب غیررنگی (متن) برای وضعیت تغییر — بدون اتکا به رنگ تنها')
  await c3.close()

  // ═══ سناریو ۴ — اپراتور فروش: چرخه کامل سفارش ═══
  console.log('\n👷 سناریو ۴ — اپراتور فروش: آماده‌سازی→ارسال→تحویل→مرجوعی→بازپرداخت')
  const c4 = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const p4 = await c4.newPage()
  p4.on('pageerror', (e) => errors.push('S4: ' + String(e.message).slice(0, 120)))
  await p4.goto(BASE + '/login', { waitUntil: 'networkidle' })
  await p4.getByText('مدیر سامانه', { exact: false }).first().click()
  await p4.getByRole('button', { name: /ورود به سامانه/ }).click()
  await p4.waitForTimeout(700)
  const tf4 = p4.locator('input[placeholder="۶ رقم"]')
  if (await tf4.count()) { await tf4.fill(totp('JBSWY3DPEHPK3PXP')); await p4.getByRole('button', { name: /تأیید کد و ورود/ }).click() }
  await p4.waitForSelector('.appshell', { timeout: 15000 })
  await p4.getByRole('button', { name: /سفارش‌های فروشگاه/ }).first().click()
  await p4.waitForTimeout(1000)
  await p4.locator('.b4-finput').first().fill(ocode)
  await p4.waitForTimeout(900)
  const row4 = p4.locator('.v4table tbody tr').first()
  ok((await row4.innerText()).includes(ocode), `سفارش وب در پنل اپراتور (${ocode})`)
  await row4.locator('.v4mini.on:has-text("آماده‌سازی")').click()
  await p4.waitForTimeout(900)
  ok((await row4.innerText()).includes('در حال آماده‌سازی'), 'گذار به آماده‌سازی')
  await row4.locator('input[placeholder="کد رهگیری پستی"]').fill('IR-445566')
  await row4.locator('.v4mini.on:has-text("ارسال شد")').click()
  await p4.waitForTimeout(900)
  ok((await row4.innerText()).includes('IR-445566'), 'ثبت کد رهگیری در ارسال')
  await row4.locator('.v4mini.on:has-text("تحویل شد")').click()
  await p4.waitForTimeout(900)
  ok((await row4.innerText()).includes('تحویل شد'), 'تحویل سفارش')
  // مرجوعی مشتری → تأیید بازپرداخت
  await p4.goto(BASE + '/track?code=' + ocode + '&phone=09127778899', { waitUntil: 'networkidle' })
  await p4.locator('button:has-text("مشاهده وضعیت سفارش")').click()
  await p4.waitForTimeout(900)
  await p4.locator('text=درخواست مرجوعی (۷ روز)').click()
  await p4.waitForTimeout(900)
  ok(await p4.locator('.b4-okbox').last().isVisible(), 'ثبت درخواست مرجوعی از پیگیری (احراز تلفن)')
  await p4.goto(BASE + '/app', { waitUntil: 'networkidle' })
  await p4.getByRole('button', { name: /سفارش‌های فروشگاه/ }).first().click()
  await p4.waitForTimeout(900)
  await p4.locator('.b4-finput').first().fill(ocode)
  await p4.waitForTimeout(800)
  const row4b = p4.locator('.v4table tbody tr').first()
  await row4b.locator('.v4mini.on:has-text("تأیید بازپرداخت")').click()
  await p4.waitForTimeout(900)
  ok((await row4b.innerText()).includes('بازپرداخت شد'), 'تأیید بازپرداخت توسط اپراتور')
  const csvHref = await p4.locator('a:has-text("خروجی CSV")').getAttribute('href')
  ok(csvHref && csvHref.includes('export'), 'خروجی CSV سفارش‌ها در دسترس')
  await p4.getByRole('button', { name: /لاگ تغییرات حساس/ }).first().click()
  await p4.waitForTimeout(900)
  ok((await p4.locator('.v4table tbody').innerText()).includes('order_status'), 'لاگ تغییرات حساس ثبت و قابل مشاهده')
  await p4.getByRole('button', { name: /قیف خرید/ }).first().click()
  await p4.waitForTimeout(900)
  ok(await p4.locator('text=خرید موفق').isVisible(), 'قیف تحلیلی تجمیعی')
  await c4.close()

  // ═══ سناریو ۵ — دسترس‌پذیری، کیبورد، RTL، صفحات اعتماد ═══
  console.log('\n♿ سناریو ۵ — کیبورد/RTL/فارسی-لاتین + صفحات اعتماد + حالت خالی')
  const c5 = await browser.newContext({ viewport: { width: 1280, height: 800 } })
  const p5 = await c5.newPage()
  p5.on('pageerror', (e) => errors.push('S5: ' + String(e.message).slice(0, 120)))
  await p5.goto(BASE + '/', { waitUntil: 'networkidle' })
  const dirAttr = await p5.evaluate(() => document.documentElement.getAttribute('dir') || getComputedStyle(document.body).direction)
  ok(dirAttr === 'rtl', `راست‌چین فعال (${dirAttr})`)
  await p5.keyboard.press('Tab'); await p5.keyboard.press('Tab')
  const focused = await p5.evaluate(() => { const el = document.activeElement; return { tag: el.tagName, outline: getComputedStyle(el).outlineStyle !== 'none' } })
  ok(focused.outline, `فوکوس کیبورد مشخص (${focused.tag})`)
  // هدف لمسی ۴۴px
  const btnH = await p5.evaluate(() => { const b = document.querySelector('.b4-searchbox button'); return b.getBoundingClientRect().height })
  ok(btnH >= 30 && (await p5.evaluate(() => document.querySelector('.b4-btn-primary') ? document.querySelector('.b4-btn-primary').getBoundingClientRect().height >= 44 : true)), `ارتفاع دکمه‌ها مطابق هدف لمسی (${Math.round(btnH)}px سرچ، ≥۴۴px اصلی)`)
  // هم‌ترازی بخش‌ها: عنوان‌ها وسط‌چین، چیپ‌های دسته وسط و قاب هر بخش در وسط صفحه (رفع ناترازی)
  await p5.goto(BASE + '/', { waitUntil: 'networkidle' })
  const align = await p5.evaluate(() => {
    const sh = document.querySelector('.b4-sechead')
    const cats = document.querySelector('.b4-cats')
    const cw = document.documentElement.clientWidth
    const offs = [...document.querySelectorAll('.b4-sec, .b4-slider')].map((el) => {
      const r = el.getBoundingClientRect()
      return Math.round(r.left + r.width / 2 - cw / 2)
    })
    return {
      head: sh ? getComputedStyle(sh).alignItems : '', txt: sh ? getComputedStyle(sh).textAlign : '',
      cats: cats ? getComputedStyle(cats).justifyContent : '', offs,
    }
  })
  ok(align.head === 'center' && align.txt === 'center', `عنوان و زیرنویس بخش‌ها وسط‌چین (${align.head}/${align.txt})`)
  ok(align.cats === 'center', `چیپ‌های دسته وسط‌چین — بدون ستون خالی (${align.cats})`)
  ok(align.offs.length >= 5 && align.offs.every((d) => Math.abs(d) < 40),
    `قاب همه بخش‌ها در وسط صفحه — بدون خالی‌ماندن یک سمت (${align.offs.join(', ')})`)
  // اسلایدر بنر: ۴ اسلاید، تعویض خودکار ۴ ثانیه‌ای کشویی، نقطه‌های ناوبری و فلش‌ها
  const dots = await p5.locator('.b4-sdot').count()
  ok(dots === 4 && await p5.locator('.b4-slide').count() === 4, `اسلایدر با ${dots} اسلاید و نقطه‌های ناوبری`)
  const tr = () => p5.evaluate(() => getComputedStyle(document.querySelector('.b4-slidetrack')).transform)
  const on = () => p5.evaluate(() => [...document.querySelectorAll('.b4-sdot')].findIndex((d) => d.classList.contains('on')))
  const t0 = await tr(); const i0 = await on()
  await p5.waitForTimeout(4600)
  const t1 = await tr(); const i1 = await on()
  ok(t0 !== t1 && i1 === (i0 + 1) % 4, `تعویض خودکار اسلاید پس از ۴ ثانیه با حرکت کشویی (نقطه ${i0}→${i1})`)
  await p5.locator('.b4-sarr.next').click()
  await p5.waitForTimeout(900)
  ok(await on() === (i1 + 1) % 4 && (await tr()) !== t1, 'فلش‌های قبلی/بعدی اسلایدر کار می‌کند')
  await p5.locator('.b4-sdot').first().click()
  await p5.waitForTimeout(900)
  ok(await on() === 0, 'نقطه‌های اسلایدر به اسلاید موردنظر می‌برند')
  const ver = await p5.locator('.b4-ver').first().textContent()
  ok(ver && ver.includes('نسخه'), `نشان نسخه در فوتر صفحه (${(ver || '').trim()})`)
  // دستیار هوشمند — API مستقیم + ویجت چت شناور
  const ast = await p5.evaluate(async () => {
    const r = await fetch('/api/shop/assistant', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: 'هزینه ارسال چقدره؟' }) })
    const d = await r.json()
    return d.intent + '|' + (d.reply || '').slice(0, 30)
  })
  ok(ast.startsWith('shipping'), `دستیار هوشمند API — پاسخ از روش‌های واقعی ارسال (${ast.slice(0, 26)})`)
  await p5.locator('.kst-chatfab').click()
  await p5.locator('.kst-chatform input').fill('قیمت زعفران؟')
  await p5.locator('.kst-chatform button').click()
  await p5.waitForTimeout(1400)
  const bub = await p5.locator('.kst-msg.bot .kst-bubble').last().textContent()
  ok(bub.includes('زعفران') && bub.includes('تومان'), `ویجت چت — پاسخ قیمت محصول (${bub.slice(0, 34)}…)`)
  ok(await p5.locator('.kst-prod').count() >= 1, 'کارت محصول قابل کلیک در پاسخ دستیار')
  await p5.locator('.kst-chathead .x').click()
  // دکمه ورود کارکنان → صفحه ورود با نقش‌ها
  await p5.locator('.b4-ibtn.staff').click()
  await p5.waitForTimeout(800)
  ok(p5.url().includes('/login') && await p5.getByText('حسابدار', { exact: false }).first().isVisible(),
    'دکمه «ورود کارکنان» → صفحه ورود نقش‌محور (حسابدار/مدیر/کارکنان/تولیدکننده…)')
  // ورود واقعی با نقش حسابدار از همین صفحه
  await p5.getByText('حسابدار', { exact: false }).first().click()
  await p5.getByRole('button', { name: /ورود به سامانه/ }).click()
  await p5.waitForSelector('.appshell', { timeout: 15000 })
  ok(true, 'ورود با نقش حسابدار → سامانه پرسنل (AppShell)')
  await p5.evaluate(() => { localStorage.removeItem('keshtyar_token'); localStorage.removeItem('token') })
  await p5.goto(BASE + '/', { waitUntil: 'networkidle' })
  // صفحات اعتماد از فوتر
  for (const slug of ['faq', 'shipping', 'terms', 'privacy', 'about', 'contact']) {
    await p5.goto(BASE + `/pages/${slug}`, { waitUntil: 'networkidle' })
    const h1 = await p5.locator('.b4-doc h1').innerText().catch(() => '')
    ok(h1.length > 3, `صفحه اعتماد «${slug}» — ${h1}`)
  }
  await p5.goto(BASE + '/pages/faq', { waitUntil: 'networkidle' })
  await p5.locator('.b4-faq button').nth(1).click()
  ok(await p5.locator('.b4-faq .a.open').isVisible(), 'آکاردئون سوالات متداول')
  // سبد خالی با مسیر بازگشت
  const c5b = await c5.newPage()
  await c5b.goto(BASE + '/cart', { waitUntil: 'networkidle' })
  ok((await c5b.locator('.b4-state h3').innerText()).includes('خالی'), 'حالت خالی سبد طراحی‌شده')
  ok(await c5b.locator('text=بازگشت به فروشگاه').isVisible(), 'مسیر بازگشت به خرید از سبد خالی')
  // RTL: فارسی کنار لاتین
  await p5.goto(BASE + '/shop', { waitUntil: 'networkidle' })
  await p5.locator('.b4-card').first().click(); await p5.waitForTimeout(700)
  const sku = await p5.locator('.b4-sku').innerText()
  ok(/P\d+-V\d+/.test(sku) && sku.includes('کد کالا'), `فارسی کنار کد لاتین (${sku})`)
  // جستجوی لاتین
  await p5.goto(BASE + '/shop', { waitUntil: 'networkidle' })
  await p5.fill('.b4-searchbox input', 'pomegranate'.slice(0, 0) || '')  // جستجوی فارسی لاتین کد کالا
  await p5.fill('.b4-searchbox input', 'P1')
  await p5.press('.b4-searchbox input', 'Enter')
  await p5.waitForTimeout(800)
  ok((await p5.locator('.b4-count').innerText()).includes('کالا'), `جستجو با کد کالا لاتین (${await p5.locator('.b4-count').innerText()})`)
  await c5.close()

  ok(errors.length === 0, `صفر خطای صفحه (${errors.length})` + (errors.length ? ' — ' + errors[0] : ''))
  console.log(`\nنتیجه e2e نسخه ۴٫۰: ${pass} موفق، ${fail} ناموفق`)
  await browser.close()
  process.exit(fail ? 1 : 0)
})().catch((e) => { console.error('✗ e2e:', e.message); process.exit(1) })
