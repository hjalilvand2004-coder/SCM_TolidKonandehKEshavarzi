# -*- coding: utf-8 -*-
"""gen_palettes.py — مولد طیف‌های رنگی کشتیار۳۶۰ نسخه ۳٫۲ + نگهبان کنتراست WCAG
تک‌منبعِ حقیقت: تعریف پالت‌ها فقط همین‌جاست؛ CSS بین نشانگرها در styles.css بازتولید می‌شود.
قبل از نوشتن، کنتراست هر جفت متن/پس‌زمینه با فرمول WCAG محاسبه و در صورت نقض آستانه، بیلد متوقف می‌شود.
اجرا: python3 scripts/gen_palettes.py
"""
import re, sys, os

CSS = os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "styles.css")

# ───────────────────────── تعریف پالت‌ها (شب + روز) ─────────────────────────
# هر پالت: توکن‌های کروماتیک. متن‌ها طوری انتخاب شده‌اند که با نگهبان زیر تأیید شوند.
PALETTES = {
    "aurora": {  # بنفش‌صورتی کهکشانی — پیش‌فرض
        "fa": "شفق قطبی",
        "dark": dict(bg="#050514", bg2="#0f0c29", bg3="#1a1342", txt="#f8fafc", mut="#cbd5e1", mut2="#94a3b8",
                     vio="#a78bfa", pink="#ec4899", pink2="#f472b6", sky="#38bdf8", grn="#34d399",
                     amb="#fbbf24", teal="#2dd4bf", onGrad="#2b1150", shadow="#a78bfa"),
        "light": dict(bg="#eef2f7", bg2="#e2e8f0", bg3="#cbd5e1", txt="#0f172a", mut="#334155", mut2="#64748b",
                      vio="#7c3aed", pink="#be185d", pink2="#be185d", sky="#0284c7", grn="#059669",
                      amb="#d97706", teal="#0d9488", onGrad="#ffffff", shadow="#7c3aed"),
    },
    "ocean": {  # آبی اقیانوسی
        "fa": "اقیانوس",
        "dark": dict(bg="#030d1a", bg2="#061527", bg3="#0a2138", txt="#eff6ff", mut="#b8cfe6", mut2="#8aa9c7",
                     vio="#4fc3f7", pink="#6366f1", pink2="#818cf8", sky="#22d3ee", grn="#34d399",
                     amb="#fbbf24", teal="#2dd4bf", onGrad="#0b1e3a", shadow="#4fc3f7"),
        "light": dict(bg="#e9f3fb", bg2="#d8e8f5", bg3="#bfd8ec", txt="#0b1a2b", mut="#33526e", mut2="#527290",
                      vio="#0369a1", pink="#4338ca", pink2="#4f46e5", sky="#0891b2", grn="#047857",
                      amb="#b45309", teal="#0f766e", onGrad="#ffffff", shadow="#0369a1"),
    },
    "emerald": {  # سبز زمردی
        "fa": "زمرد",
        "dark": dict(bg="#04120b", bg2="#082418", bg3="#0d3221", txt="#ecfdf5", mut="#b7dcc8", mut2="#8ab8a0",
                     vio="#4ade80", pink="#22c55e", pink2="#a3e635", sky="#34d399", grn="#34d399",
                     amb="#facc15", teal="#5eead4", onGrad="#0c2b1a", shadow="#4ade80"),
        "light": dict(bg="#eaf7ef", bg2="#dbf0e3", bg3="#c2e3cf", txt="#0a2012", mut="#2f5341", mut2="#5d7f6c",
                      vio="#15803d", pink="#166534", pink2="#4d7c0f", sky="#0d9488", grn="#15803d",
                      amb="#a16207", teal="#0f766e", onGrad="#ffffff", shadow="#15803d"),
    },
    "sunset": {  # کهربایی غروب
        "fa": "غروب",
        "dark": dict(bg="#160804", bg2="#240f07", bg3="#331a0d", txt="#fff7ed", mut="#f4d9bc", mut2="#d0a67f",
                     vio="#fb923c", pink="#f97316", pink2="#fbbf24", sky="#fdba74", grn="#a3e635",
                     amb="#fbbf24", teal="#5eead4", onGrad="#3a1606", shadow="#fb923c"),
        "light": dict(bg="#fdf2e4", bg2="#f7e3cc", bg3="#ecd0ab", txt="#231106", mut="#5e4326", mut2="#8a6a44",
                      vio="#c2410c", pink="#9a3412", pink2="#a16207", sky="#ea580c", grn="#15803d",
                      amb="#a16207", teal="#0f766e", onGrad="#ffffff", shadow="#c2410c"),
    },
    "rose": {  # رزگلد
        "fa": "رزگلد",
        "dark": dict(bg="#14060e", bg2="#200c18", bg3="#2f1523", txt="#fdf2f8", mut="#ecc9d9", mut2="#c792a9",
                     vio="#f472b6", pink="#ec4899", pink2="#fb7185", sky="#e879f9", grn="#4ade80",
                     amb="#fbbf24", teal="#f0abfc", onGrad="#360d22", shadow="#f472b6"),
        "light": dict(bg="#fbeff3", bg2="#f4dde5", bg3="#e7c3cf", txt="#210a14", mut="#5e2c40", mut2="#8e5a70",
                      vio="#be185d", pink="#a21caf", pink2="#be123c", sky="#a21caf", grn="#047857",
                      amb="#b45309", teal="#be185d", onGrad="#ffffff", shadow="#be185d"),
    },
    "mono": {  # فولادی/نقره‌ای مینیمال
        "fa": "فولادی",
        "dark": dict(bg="#0a0e13", bg2="#10161d", bg3="#18202b", txt="#f1f5f9", mut="#c2cddb", mut2="#90a0b5",
                     vio="#9fb6cf", pink="#8fa3bf", pink2="#c3d2e3", sky="#a9c4de", grn="#94c9ae",
                     amb="#d9c58f", teal="#9fd0c9", onGrad="#0d141c", shadow="#9fb6cf"),
        "light": dict(bg="#f0f3f7", bg2="#e3e8ee", bg3="#cfdae6", txt="#101820", mut="#3c4c5e", mut2="#64778c",
                      vio="#46586e", pink="#3f5165", pink2="#5b6f86", sky="#46586e", grn="#3e6e52",
                      amb="#8a6a1f", teal="#3d6e66", onGrad="#ffffff", shadow="#46586e"),
    },
}
ORDER = ["aurora", "ocean", "emerald", "sunset", "rose", "mono"]

# ───────────────────────── محاسبه کنتراست WCAG ۲٫۱ ─────────────────────────
def _srgb(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lum(hexcol):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return 0.2126 * _srgb(r) + 0.7152 * _srgb(g) + 0.0722 * _srgb(b)

def ratio(a, b):
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)

def mix(top, base, alpha):
    """ترکیب آلفا رنگ top روی base (کارت‌های شیشه‌ای)."""
    t, b = top.lstrip("#"), base.lstrip("#")
    out = ""
    for i in (0, 2, 4):
        tv, bv = int(t[i:i+2], 16), int(b[i:i+2], 16)
        out += f"{round(tv * alpha + bv * (1 - alpha)):02x}"
    return "#" + out

def check(name, a, b, th):
    r = ratio(a, b)
    OK.append((name, a, b, r, r >= th))
    return r

OK, FAIL = [], []

# ───────────────────────── نگهبان: همه جفت‌ها برای ۱۲ ترکیب ─────────────────────────
for pk in ORDER:
    for mode in ("dark", "light"):
        p = PALETTES[pk][mode]
        tag = f"{pk}/{mode}"
        check(f"{tag} txt/bg", p["txt"], p["bg"], 4.5)
        check(f"{tag} txt/bg2", p["txt"], p["bg2"], 4.5)
        check(f"{tag} txt/bg3", p["txt"], p["bg3"], 4.5)
        check(f"{tag} mut/bg", p["mut"], p["bg"], 4.5)
        check(f"{tag} mut2/bg3", p["mut2"], p["bg3"], 3.0)
        check(f"{tag} vio متن تاکیدی/bg", p["vio"], p["bg"], 4.5)
        check(f"{tag} pink2 متن ثانویه/bg", p["pink2"], p["bg"], 4.2)
        check(f"{tag} onGrad/vio(دکمه)", p["onGrad"], p["vio"], 4.0)
        check(f"{tag} onGrad/pink2(دکمه)", p["onGrad"], p["pink2"], 4.0)
        # کارت شیشه‌ای: شیشه سفید ۶٪ (شب) یا سرمه‌ای ۴٪ (روز) روی bg
        glass = mix("#ffffff", p["bg"], .06) if mode == "dark" else mix("#0f172a", p["bg"], .04)
        check(f"{tag} txt/کارت", p["txt"], glass, 4.5)
        check(f"{tag} mut/کارت", p["mut"], glass, 4.0)

bad = [o for o in OK if not o[4]]
print(f"{'جفت':38} {'متن':9} {'پس‌زمینه':9} {'نسبت':>6}  وضعیت")
for name, a, b, r, ok in OK:
    print(f"{name:38} {a:9} {b:9} {r:6.2f}  {'✅' if ok else '❌'}")
if bad:
    print(f"\n✗ {len(bad)} جفت زیر آستانه — بیلد متوقف شد"); sys.exit(1)
print(f"\n✅ همه {len(OK)} جفت کنتراست WCAG پاس شد (آستانه متن ۴٫۵ / تاکیدی ۴٫۲ / دکمه ۴٫۰)")

# ───────────────────────── تولید CSS ─────────────────────────
def grad(p, a, b):
    return f"linear-gradient(135deg,{p[a]},{p[b]})"

def block_dark(pk):
    p = PALETTES[pk]["dark"]
    sh = re.sub(r"^#", "", p["shadow"])
    return (f'html[data-palette="{pk}"]{{\n'
            f'  --bg:{p["bg"]}; --bg2:{p["bg2"]}; --bg3:{p["bg3"]};\n'
            f'  --txt:{p["txt"]}; --mut:{p["mut"]}; --mut2:{p["mut2"]}; --onGrad:{p["onGrad"]};\n'
            f'  --vio:{p["vio"]}; --pink:{p["pink"]}; --pink2:{p["pink2"]}; --sky:{p["sky"]};'
            f' --grn:{p["grn"]}; --amb:{p["amb"]}; --teal:{p["teal"]};\n'
            f'  --grad:{grad(p,"vio","pink2")}; --gradVio:{grad(p,"vio","pink")}; --gradPink:{grad(p,"pink","pink2")};\n'
            f'  --gradGrn:{grad(p,"grn","teal")}; --gradSky:{grad(p,"sky","vio")}; --gradAmb:{grad(p,"amb","pink2")};'
            f' --gradTeal:{grad(p,"teal","grn")};\n'
            f'  --sh:0 8px 32px {p["shadow"]}4d; --shCard:0 8px 24px rgba(0,0,0,.32);\n'
            f'}}\n'
            f'html[data-palette="{pk}"] body{{background:radial-gradient(ellipse at top,var(--bg3),var(--bg) 60%)}}\n'
            f'html[data-palette="{pk}"] ::selection{{background:{p["vio"]}66}}\n'
            f'html[data-palette="{pk}"] ::-webkit-scrollbar-thumb{{background:{grad(p,"vio","pink")}}}\n'
            f'html[data-palette="{pk}"] .nebula.n2{{background:radial-gradient(circle,{p["pink2"]}6b,transparent 65%)}}\n'
            f'html[data-palette="{pk}"] .nebula.n3{{background:radial-gradient(circle,{p["vio"]}3d,transparent 65%)}}\n')

def block_light(pk):
    p = PALETTES[pk]["light"]
    return (f'html[data-palette="{pk}"].light-theme{{\n'
            f'  --bg:{p["bg"]}; --bg2:{p["bg2"]}; --bg3:{p["bg3"]};\n'
            f'  --txt:{p["txt"]}; --mut:{p["mut"]}; --mut2:{p["mut2"]}; --onGrad:{p["onGrad"]};\n'
            f'  --vio:{p["vio"]}; --pink:{p["pink"]}; --pink2:{p["pink2"]}; --sky:{p["sky"]};'
            f' --grn:{p["grn"]}; --amb:{p["amb"]}; --teal:{p["teal"]};\n'
            f'  --grad:{grad(p,"vio","pink2")}; --gradVio:{grad(p,"vio","pink")}; --gradPink:{grad(p,"pink","pink2")};\n'
            f'  --gradGrn:{grad(p,"grn","teal")}; --gradSky:{grad(p,"sky","vio")}; --gradAmb:{grad(p,"amb","pink2")};'
            f' --gradTeal:{grad(p,"teal","grn")};\n'
            f'  --sh:0 8px 32px {p["shadow"]}26;\n'
            f'}}\n'
            f'html[data-palette="{pk}"].light-theme body{{background:linear-gradient(180deg,{mix("#ffffff",p["bg"],.55)} 0%,{p["bg"]} 55%,{p["bg2"]} 100%)}}\n'
            f'html[data-palette="{pk}"].light-theme .plink{{border-color:{p["vio"]}66;color:{p["vio"]}}}\n'
            f'html[data-palette="{pk}"].light-theme .ownchip{{background:{p["vio"]}1a;color:{p["vio"]}}}\n')

def splice(marker, content):
    s = open(CSS, encoding="utf-8").read()
    pat = re.compile(r"(/\* ═══ " + marker + r":START ═══.*?\*/\n).*?(/\* ═══ " + marker + r":END ═══ \*/)", re.S)
    if not pat.search(s):
        print(f"✗ نشانگر {marker} در styles.css نیست"); sys.exit(1)
    open(CSS, "w", encoding="utf-8").write(pat.sub(lambda m: m.group(1) + content + m.group(2), s))

dark_css = "/* طیف‌های رنگی شب — ۶ پالت؛ هر کدام فقط توکن‌های کروماتیک را بازتعریف می‌کنند */\n"
dark_css += "\n".join(block_dark(pk) for pk in ORDER)
light_css = "/* طیف‌های رنگی روز — همان پالت‌ها با پس‌زمینه روشن و تاکیدی تیره‌تر (کنتراست تأییدشده) */\n"
light_css += "\n".join(block_light(pk) for pk in ORDER)
splice("PALETTES:DARK", dark_css)
splice("PALETTES:LIGHT", light_css)
print(f"✅ CSS پالت‌ها بازتولید شد ({len(ORDER)} پالت × شب/روز) → frontend/src/styles.css")
