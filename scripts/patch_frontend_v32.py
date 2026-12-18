# -*- coding: utf-8 -*-
"""patch_frontend_v32.py — api.put + AdminDash: import هوک‌ها و کارت «پیش‌فرض تم سامانه»"""
import io, os

F = os.path.join(os.path.dirname(__file__), "..", "frontend", "src")

# ۱) api.js — متد PUT
p = os.path.join(F, "api.js")
s = io.open(p, encoding="utf-8").read()
old = "export const api = {\n  get: (p) => request(p),\n  post: (p, body) => request(p, { method: 'POST', body }),\n}"
new = old.replace("post: (p, body) => request(p, { method: 'POST', body }),",
                  "post: (p, body) => request(p, { method: 'POST', body }),\n  put: (p, body) => request(p, { method: 'PUT', body }),")
assert old in s; s = s.replace(old, new)
io.open(p, "w", encoding="utf-8").write(s)

# ۲) AdminDash.jsx — import هوک‌ها (رفع باگ پنهان useState بدون import) + کارت تم
p = os.path.join(F, "dashboards", "AdminDash.jsx")
s = io.open(p, encoding="utf-8").read()
old = "/* داشبورد مدیر سامانه — پنل، کاربران، یکپارچه‌سازی، لاگ */\nimport { api } from '../api.js'"
new = ("/* داشبورد مدیر سامانه — پنل، کاربران، یکپارچه‌سازی، لاگ، پیش‌فرض تم */\n"
       "import { useEffect, useState } from 'react'\nimport { api } from '../api.js'")
assert old in s; s = s.replace(old, new)

# کارت تم بعد از healthrow در Home
old2 = """      <div className="grid2b">
        <Panel title="صف خروجی پیام‌ها (Outbox)" sub={<Chip tone="grn">همه ارسال شد ✅</Chip>}>"""
new2 = """      <ThemeCard />
      <div className="grid2b">
        <Panel title="صف خروجی پیام‌ها (Outbox)" sub={<Chip tone="grn">همه ارسال شد ✅</Chip>}>"""
assert old2 in s; s = s.replace(old2, new2)

# تعریف ThemeCard پیش از Users
old3 = "function Users() {"
new3 = """function ThemeCard() {
  const toast = useToast()
  const [t, setT] = useState(null)
  const [saving, setSaving] = useState(false)
  useEffect(() => { api.get('/api/admin/settings/theme').then(setT).catch(() => {}) }, [])
  if (!t) return null
  const save = async () => {
    setSaving(true)
    try {
      const r = await api.put('/api/admin/settings/theme', { mode: t.mode, palette: t.palette })
      toast(r.message || 'ثبت شد', 'ok')
    } catch (e) { toast(e.message || 'خطا در ثبت', 'warn') } finally { setSaving(false) }
  }
  return (
    <Panel title="پیش‌فرض تم سامانه (شب/روز + طیف رنگی)" sub={<Chip tone="vio">نسخه ۳٫۲</Chip>}>
      <div className="themecard">
        <div className="trow">
          <select value={t.mode} onChange={(e) => setT({ ...t, mode: e.target.value })} aria-label="حالت پیش‌فرض">
            {Object.entries(t.modes || { dark: 'شب', light: 'روز' }).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select value={t.palette} onChange={(e) => setT({ ...t, palette: e.target.value })} aria-label="طیف رنگی پیش‌فرض">
            {Object.entries(t.palettes || {}).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <button className="okbtn" disabled={saving} onClick={save}>💾 ذخیره پیش‌فرض برای همه</button>
        </div>
        <div className="hint">این پیش‌فرض برای کاربرانی اعمال می‌شود که هنوز تم شخصی انتخاب نکرده‌اند؛ انتخاب شخصی هر کاربر از نوار بالا بر آن مقدم است. کنتراست متن و پس‌زمینه در هر ۶ طیف × ۲ حالت با استاندارد WCAG (حداقل ۴٫۵:۱ برای متن) به‌صورت خودکار تأیید می‌شود.</div>
      </div>
    </Panel>
  )
}

function Users() {"""
assert old3 in s; s = s.replace(old3, new3, 1)
io.open(p, "w", encoding="utf-8").write(s)
print("✅ api.put + AdminDash (هوک‌ها + ThemeCard) اعمال شد")
