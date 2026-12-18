# -*- coding: utf-8 -*-
"""patch_admin_v33.py — منوی «وب‌سایت و فروشگاه» + فرم محتوای مدیر + فهرست درخواست‌ها + زیرعنوان ورود پرسنل"""
import io, os

F = os.path.join(os.path.dirname(__file__), "..", "frontend", "src")

# ۱) AppShell — آیتم منوی مدیر
p = os.path.join(F, "components", "AppShell.jsx")
s = io.open(p, encoding="utf-8").read()
old = "['users', 'کاربران و نقش‌ها', '👥'], ['integ', 'یکپارچه‌سازی', '🔗'], ['logs', 'لاگ رویدادها', '📜']] }"
new = "['users', 'کاربران و نقش‌ها', '👥'], ['integ', 'یکپارچه‌سازی', '🔗'], ['logs', 'لاگ رویدادها', '📜'], ['web', 'وب‌سایت و فروشگاه', '🌐']] }"
assert old in s; s = s.replace(old, new)
io.open(p, "w", encoding="utf-8").write(s)

# ۲) AdminDash — ویو web + کامپوننت WebContent
p = os.path.join(F, "dashboards", "AdminDash.jsx")
s = io.open(p, encoding="utf-8").read()
old = """function AdminDash({ view }) {
  if (view === 'users') return <Users />
  if (view === 'integ') return <Integ />
  if (view === 'logs') return <Logs />
  return <Home />
}"""
new = """function AdminDash({ view }) {
  if (view === 'users') return <Users />
  if (view === 'integ') return <Integ />
  if (view === 'logs') return <Logs />
  if (view === 'web') return <WebContent />
  return <Home />
}"""
assert old in s; s = s.replace(old, new)

webcomp = '''
const DEF_CONTENT = {
  hero_badge: "فروش آنلاین مستقیم از باغ — بدون واسطه",
  banners: [
    { title: "انار و انگور تازه برداشت", sub: "امروز از باغ، فردا روی میز شما", cta: "خرید میوه تازه" },
    { title: "زعفران و خشکبار ممتاز", sub: "بسته‌بندی هدیه و ارسال سریع", cta: "مشاهده محصولات" },
    { title: "آب‌انار طبیعی ۱۰۰٪", sub: "بدون شکر افزوده — از میوه خودِ باغ", cta: "سفارش دهید" },
  ],
  about_title: "مجموعه کشت و صنعت کشتیار",
  about_body: "ما در کشتیار از زمین تا سفره مسئولیت کامل کیفیت را بر عهده داریم...",
  stats: [["۱۲", "قطعه باغ در تولید"], ["۸۶۰", "تن برداشت در فصل"], ["۴٬۸۰۰", "خانوار مشتری"], ["۹۸٪", "رضایت تحویل"]],
  contact: { phone: "۰۲۱-۹۱۰۰۰۰۰۰", address: "خراسان، زرین‌دشت، مجتمع کشت و صنعت کشتیار", hours: "شنبه تا پنجشنبه ۸ تا ۱۸", instagram: "@keshtyar360" },
}

function WebContent() {
  const toast = useToast()
  const [c, setC] = useState(null)
  const [inqs, setInqs] = useState([])
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    api.get('/api/shop/content').then(setC).catch(() => setC(DEF_CONTENT))
    api.get('/api/admin/shop-inquiries').then((d) => setInqs(d.inquiries)).catch(() => {})
  }, [])
  if (!c) return <Loading />
  const save = async () => {
    setBusy(true)
    try {
      const r = await api.put('/api/admin/shop-content', { content: c })
      toast(r.message || 'ثبت شد', 'ok')
    } catch (e) { toast(e.message || 'خطا', 'warn') } finally { setBusy(false) }
  }
  const setB = (i, k, v) => { const b = [...c.banners]; b[i] = { ...b[i], [k]: v }; setC({ ...c, banners: b }) }
  return (
    <>
      <Panel title="محتوای وب‌سایت عمومی و فروشگاه" sub={<Chip tone="vio">نسخه ۳٫۳</Chip>}>
        <div className="webcard">
          <span className="wlbl">برچسب بالای هیرو (بخش برجسته فروشگاه)</span>
          <input value={c.hero_badge || ''} onChange={(e) => setC({ ...c, hero_badge: e.target.value })} />
          {c.banners.map((b, i) => (
            <div key={i} style={{ borderTop: '1px dashed var(--line)', paddingTop: 10, marginTop: 10 }}>
              <span className="wlbl">بنر {i === 0 ? 'اصلی هیرو (نمایش بزرگ)' : `${i + 1} (نوار بنرها)`}</span>
              <div className="wrow">
                <input value={b.title} onChange={(e) => setB(i, 'title', e.target.value)} placeholder="عنوان بنر" />
                <input value={b.sub} onChange={(e) => setB(i, 'sub', e.target.value)} placeholder="زیرعنوان" />
                <input value={b.cta} onChange={(e) => setB(i, 'cta', e.target.value)} placeholder="متن دکمه" />
              </div>
            </div>
          ))}
          <span className="wlbl">عنوان معرفی شرکت</span>
          <input value={c.about_title || ''} onChange={(e) => setC({ ...c, about_title: e.target.value })} />
          <span className="wlbl">متن معرفی شرکت (ویترین — بخش درباره ما)</span>
          <textarea value={c.about_body || ''} onChange={(e) => setC({ ...c, about_body: e.target.value })} />
          <span className="wlbl">آمار نمایشی (۴ مورد: مقدار و برچسب)</span>
          {(c.stats || []).map((st, i) => (
            <div className="wrow" key={i}>
              <input value={st[0]} onChange={(e) => { const s2 = [...c.stats]; s2[i] = [e.target.value, st[1]]; setC({ ...c, stats: s2 }) }} placeholder="عدد" />
              <input value={st[1]} onChange={(e) => { const s2 = [...c.stats]; s2[i] = [st[0], e.target.value]; setC({ ...c, stats: s2 }) }} placeholder="برچسب" />
            </div>
          ))}
          <span className="wlbl">اطلاعات تماس</span>
          <div className="wrow">
            <input value={c.contact?.phone || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, phone: e.target.value } })} placeholder="تلفن" />
            <input value={c.contact?.instagram || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, instagram: e.target.value } })} placeholder="اینستاگرام" />
            <input value={c.contact?.hours || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, hours: e.target.value } })} placeholder="ساعات کاری" />
          </div>
          <span className="wlbl">آدرس</span>
          <textarea value={c.contact?.address || ''} onChange={(e) => setC({ ...c, contact: { ...c.contact, address: e.target.value } })} />
          <button className="okbtn" style={{ marginTop: 14 }} disabled={busy} onClick={save}>💾 ذخیره و انتشار در وب‌سایت</button>
        </div>
      </Panel>
      <Panel title="درخواست‌های خرید بازدیدکنندگان (بدون حساب)" sub={<Chip tone="grn">{inqs.length.toLocaleString('fa-IR')} مورد</Chip>}>
        {inqs.length ? (
          <Table headers={['کد', 'نام', 'تلفن', 'محصول', 'تعداد', 'یادداشت', 'زمان']}
            rows={inqs.map((r, i) => (
              <tr key={i}><td><code>{r.code}</code></td><td>{r.name}</td><td>{r.phone || '—'}</td>
                <td>{r.product}</td><td>{r.qty.toLocaleString('fa-IR')}</td>
                <td className="p2">{r.note || '—'}</td><td className="p2">{r.ts}</td></tr>
            ))} />
        ) : <div className="empty">هنوز درخواستی ثبت نشده — از ویترین عمومی «سفارش بدون حساب» ثبت می‌شود</div>}
      </Panel>
    </>
  )
}

'''
old3 = "function ThemeCard() {"
assert old3 in s; s = s.replace(old3, webcomp + old3, 1)
io.open(p, "w", encoding="utf-8").write(s)

# ۳) Login.jsx — زیرعنوان صفحه ورود پرسنل
p = os.path.join(F, "pages", "Login.jsx")
s = io.open(p, encoding="utf-8").read()
s = s.replace("نقش خود را انتخاب کنید", "ورود پرسنل بک‌آفیس — نقش خود را انتخاب کنید")
io.open(p, "w", encoding="utf-8").write(s)
print("✅ AdminDash (WebContent) + AppShell menu + Login subtitle")
