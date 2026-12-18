# -*- coding: utf-8 -*-
"""patch_css_v32.py — وصله CSS نسخه ۳٫۲: توکن onGrad، تاکید نقش‌ها در روز، استایل انتخاب‌گر پالت"""
import io, os, re

CSS = os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "styles.css")
s = io.open(CSS, encoding="utf-8").read()

# ۱) متن روی گرادیان‌ها → توکن onGrad (تضاد تضمین‌شده در هر پالت)
GRAD_RULES = [
    (".btn.grad{background:var(--grad);color:#fff", ".btn.grad{background:var(--grad);color:var(--onGrad,#fff)"),
    (".navcard a.nl.active{background:var(--grad);color:#fff", ".navcard a.nl.active{background:var(--grad);color:var(--onGrad,#fff)"),
    (".apprail .ri.on{background:var(--gradVio);color:#fff", ".apprail .ri.on{background:var(--gradVio);color:var(--onGrad,#fff)"),
    (".lgtabs button.on{background:var(--grad);color:#fff", ".lgtabs button.on{background:var(--grad);color:var(--onGrad,#fff)"),
    (".smenu button.si.on{background:var(--accG,var(--gradVio));color:#fff", ".smenu button.si.on{background:var(--accG,var(--gradVio));color:var(--onGrad,#fff)"),
    ("table.dt .okbtn:hover{background:var(--gradGrn);color:#fff", "table.dt .okbtn:hover{background:var(--gradGrn);color:var(--onGrad,#fff)"),
    (".tabs button.on{background:var(--accG,var(--grad));color:#fff", ".tabs button.on{background:var(--accG,var(--grad));color:var(--onGrad,#fff)"),
    ("html.light-theme .si.on .lbl{color:#fff}", "html.light-theme .si.on .lbl{color:var(--onGrad,#fff)}"),
    ("html.light-theme .okbtn{background:var(--grad);color:#fff}", "html.light-theme .okbtn{background:var(--grad);color:var(--onGrad,#fff)}"),
    (".cmd-head{background:var(--grad);color:#fff", ".cmd-head{background:var(--grad);color:var(--onGrad,#fff)"),
    (".cmd-msg.agent .cmd-av{background:var(--grad);color:#fff}", ".cmd-msg.agent .cmd-av{background:var(--grad);color:var(--onGrad,#fff)}"),
    (".cmd-msg.user .cmd-bubble{background:var(--grad);color:#fff", ".cmd-msg.user .cmd-bubble{background:var(--grad);color:var(--onGrad,#fff)"),
    (".cmd-confirm .go{background:var(--grad);color:#fff", ".cmd-confirm .go{background:var(--grad);color:var(--onGrad,#fff)"),
    (".cmd-send{border:none;border-radius:12px;padding:9px 14px;cursor:pointer;color:#fff", ".cmd-send{border:none;border-radius:12px;padding:9px 14px;cursor:pointer;color:var(--onGrad,#fff)"),
    (".booktab.on{background:var(--grad);color:#fff", ".booktab.on{background:var(--grad);color:var(--onGrad,#fff)"),
    (".optab.on{ background:linear-gradient(135deg,#7c3aed,#a78bfa); color:#fff;", ".optab.on{ background:var(--gradVio); color:var(--onGrad,#fff);"),
    ("background:linear-gradient(135deg,var(--ra1,#a78bfa),var(--ra2,#7c3aed));color:#fff", "background:linear-gradient(135deg,var(--ra1,#a78bfa),var(--ra2,#7c3aed));color:var(--onGrad,#fff)"),
    ("background:linear-gradient(135deg,var(--ra1),var(--ra2));display:grid;place-items:center;font-size:.72rem;color:#fff}", "background:linear-gradient(135deg,var(--ra1),var(--ra2));display:grid;place-items:center;font-size:.72rem;color:var(--onGrad,#fff)}"),
    ("background:var(--gradPink);color:#fff;font-size:.7rem", "background:var(--gradPink);color:var(--onGrad,#fff);font-size:.7rem"),
]
missed = []
for old, new in GRAD_RULES:
    if old in s:
        s = s.replace(old, new)
    else:
        missed.append(old[:60])
if missed:
    print("⚠️ پیدا نشد:", missed)

# ۲) پیش‌فرض onGrad در پایه (شب: مرکب تیره — روز: سفید) + تاکیدهای تیره نقش‌ها در تم روز
old_root = "--r:22px; --sh:0 8px 32px rgba(167,139,250,.30); --shCard:0 8px 24px rgba(0,0,0,.30);"
new_root = ("--onGrad:#2b1150;\n"
            "  --r:22px; --sh:0 8px 32px rgba(167,139,250,.30); --shCard:0 8px 24px rgba(0,0,0,.30);")
assert old_root in s; s = s.replace(old_root, new_root)

old_lt = "html.light-theme{\n  --bg:#eef2f7; --bg2:#e2e8f0; --bg3:#cbd5e1;"
new_lt = ("html.light-theme{\n  --onGrad:#ffffff;\n"
          "  --bg:#eef2f7; --bg2:#e2e8f0; --bg3:#cbd5e1;")
assert old_lt in s; s = s.replace(old_lt, new_lt)

old_roles = "html.light-theme .loginbox,html.light-theme .rolecard{background:rgba(255,255,255,.85);border-color:rgba(15,23,42,.12)}"
new_roles = (old_roles + "\n\n"
             "/* تاکیدهای نقش‌ها در تم روز — تیره‌تر تا متن سفید دکمه‌ها کنتراست داشته باشد (WCAG ≥۴٫۵) */\n"
             "html.light-theme body[data-role=\"admin\"]{--acc1:#7c3aed;--acc2:#5b21b6}\n"
             "html.light-theme body[data-role=\"producer\"]{--acc1:#059669;--acc2:#047857}\n"
             "html.light-theme body[data-role=\"supervisor\"]{--acc1:#0284c7;--acc2:#0369a1}\n"
             "html.light-theme body[data-role=\"worker\"]{--acc1:#0d9488;--acc2:#0f766e}\n"
             "html.light-theme body[data-role=\"accountant\"]{--acc1:#d97706;--acc2:#b45309}\n"
             "html.light-theme body[data-role=\"buyer\"]{--acc1:#db2777;--acc2:#be185d}")
assert old_roles in s; s = s.replace(old_roles, new_roles)

# ۳) استایل انتخاب‌گر تم و پالت (نسخه ۳٫۲)
s += """
/* ─── انتخاب‌گر تم و طیف رنگی نسخه ۳٫۲ — در دسترس همه نقش‌ها ─── */
.themewrap{position:relative}
.theme-toggle{position:relative;z-index:2}
.themepop{position:absolute;top:calc(100% + 10px);left:0;z-index:60;width:264px;border-radius:18px;
  background:var(--bg2);border:1px solid var(--line);box-shadow:0 18px 50px rgba(0,0,0,.45);
  padding:14px;display:none;animation:popin .22s cubic-bezier(.34,1.56,.64,1)}
.themepop.open{display:block}
@keyframes popin{from{opacity:0;transform:translateY(-8px) scale(.96)}to{opacity:1;transform:none}}
html.light-theme .themepop{background:#fff;box-shadow:0 18px 50px rgba(15,23,42,.22)}
.themepop h5{font-size:.72rem;color:var(--mut);margin-bottom:8px;font-weight:700}
.segmode{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:12px}
.segmode button{padding:8px;border-radius:11px;border:1px solid var(--line);background:var(--glass);
  color:var(--mut);font-size:.8rem;font-weight:700;transition:.25s}
.segmode button.on{background:var(--grad);color:var(--onGrad,#fff);border-color:transparent}
.palgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.palgrid button{position:relative;border-radius:13px;padding:9px 4px;border:1px solid var(--line);
  background:var(--glass);display:flex;flex-direction:column;align-items:center;gap:6px;transition:.25s}
.palgrid button:hover{border-color:var(--vio);transform:translateY(-2px)}
.palgrid button.on{border-color:var(--vio);box-shadow:0 0 0 3px color-mix(in srgb,var(--vio) 25%,transparent)}
.palgrid .sw{width:26px;height:26px;border-radius:50%;box-shadow:inset 0 0 0 2px rgba(255,255,255,.35)}
.palgrid .pn{font-size:.68rem;color:var(--mut);font-weight:700}
.palgrid button.on .pn{color:var(--txt)}
.palgrid .tick{position:absolute;top:4px;left:6px;font-size:.62rem;color:var(--vio);font-weight:900}

/* کارت «پیش‌فرض تم سامانه» مدیر */
.themecard{display:flex;flex-direction:column;gap:12px}
.themecard .trow{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.themecard select{padding:9px 12px;border-radius:11px;background:var(--glass);border:1px solid var(--line);
  color:var(--txt);font-family:var(--f);font-size:.85rem;min-width:170px}
.themecard .hint{font-size:.75rem;color:var(--mut2);line-height:1.8}
"""

io.open(CSS, "w", encoding="utf-8").write(s)
import subprocess
print("✅ patch_css_v32 اعمال شد — missed:", missed or "هیچ")
