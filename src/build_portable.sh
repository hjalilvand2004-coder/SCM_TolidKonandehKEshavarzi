#!/bin/bash
# build_portable.sh — مونتاژ اپ تک‌فایلی کشتیار۳۶۰ نسخه ۲٫۰ (مسیرهای نسبی)
set -e
cd "$(dirname "$0")"
OUT="../Keshtyar360-Portable.html"
cat a_head.html b_fonts.css c_style.css d_landing.html e_login.html f_app1.html f_app2.html f_app3.html g_js.html > "$OUT"
echo "built: $(wc -c < "$OUT") bytes"
