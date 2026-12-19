/* پنجره دانلود اپلیکیشن نیتیو اندروید کشتیار۳۶۰ — لینک مستقیم به ریلیز رسمی گیت‌هاب.
   بازشدن با رویداد سراسری «open-app-download» از دکمه سربرگ و نوار بالای صفحه اصلی */
import { useEffect, useState } from 'react'

const REL = 'https://github.com/hjalilvand2004-coder/SCM_TolidKonandehKEshavarzi/releases'
const DL = REL + '/download/v1.0.0-android-app/Keshtyar360-AndroidApp-v1.0.0-source.zip'

export default function AppDownloadModal() {
  const [open, setOpen] = useState(false)
  useEffect(() => {
    const on = () => setOpen(true)
    window.addEventListener('open-app-download', on)
    return () => window.removeEventListener('open-app-download', on)
  }, [])
  if (!open) return null
  return (
    <div className="kst-appwrap" role="dialog" aria-modal="true" aria-label="دانلود اپلیکیشن کشتیار" onClick={() => setOpen(false)}>
      <div className="kst-appmodal" onClick={(e) => e.stopPropagation()}>
        <button className="kst-appx" onClick={() => setOpen(false)} aria-label="بستن پنجره دانلود">✕</button>
        <div className="kst-apphead" aria-hidden="true">📱</div>
        <h3>اپلیکیشن نیتیو کشتیار۳۶۰ برای اندروید</h3>
        <p className="s">نسخه ۱٫۰٫۰ — Kotlin و Jetpack Compose (متریال ۳) — بدون وب‌ویو، راست‌به‌چپ فارسی</p>
        <ul>
          <li>🏠 بنر چرخان خودکار، دسته‌ها و محصولات منتخب</li>
          <li>🛍️ فروشگاه با جستجوی زنده و فیلتر دسته</li>
          <li>🛒 سبد خرید با ذخیره محلی و مبلغ شفاف</li>
          <li>🚚 پیگیری سفارش با تایم‌لاین و کد رهگیری</li>
          <li>🌗 حالت تاریک سیستم و اسکلت بارگذاری</li>
        </ul>
        <a className="kst-appdl" href={DL} target="_blank" rel="noopener noreferrer">⬇️ دانلود بسته اپلیکیشن (سورس رسمی نسخه ۱٫۰٫۰)</a>
        <a className="kst-apppage" href={REL + '/tag/v1.0.0-android-app'} target="_blank" rel="noopener noreferrer">صفحه انتشار و راهنمای بیلد APK ↗</a>
        <p className="n">فایل نهایی APK با Android Studio ساخته می‌شود — راهنمای کامل فارسی (README-build.md) داخل همین بسته است.</p>
      </div>
    </div>
  )
}
