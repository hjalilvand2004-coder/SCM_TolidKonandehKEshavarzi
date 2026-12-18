# -*- coding: utf-8 -*-
"""patch_dk_css_v331.py — طراحی دقیق دیجی‌کالایی: تیکر، هدر، شگفت‌انگیز با تایمر، کارت محصول، صفحه محصول، سبد"""
import io, os

CSS = os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "styles.css")
s = io.open(CSS, encoding="utf-8").read()

s += """
/* ═════════════ طراحی دیجی‌کالایی نسخه ۳٫۳٫۱ — دقیقاً مطابق ساختار مرجع ═════════════ */
.sf-root{ background:#f6f7f9; color:#23254e }
.dk-ticker{ background:linear-gradient(90deg,#3b3a24,#6d5a1b,#3b3a24); color:#fff; text-align:center;
  font-size:.82rem; padding:9px 12px; letter-spacing:.2px }
.dk-ticker b{ margin:0 6px; font-weight:800; font-size:.95rem }

/* هدر سفید */
.dk-header{ position:sticky; top:0; z-index:60; background:#fff; box-shadow:0 1px 8px rgba(35,37,78,.08) }
.dk-headin{ display:flex; align-items:center; gap:14px; padding:14px 0 10px }
.dk-logo{ display:flex; align-items:center; gap:8px; flex-shrink:0; cursor:pointer }
.dk-word{ font-size:1.5rem; font-weight:900; color:#23254e }
.dk-smile{ width:44px; height:24px }
.dk-search{ flex:1; max-width:560px; margin:0 auto; display:flex; align-items:center; background:#f0f0f1;
  border-radius:14px; padding:0 14px; height:44px; transition:.2s; border:1px solid transparent }
.dk-search:focus-within{ background:#fff; border-color:#ef4056; box-shadow:0 0 0 3px rgba(239,64,86,.12) }
.dk-search input{ flex:1; border:none; background:none; outline:none; font-family:inherit; font-size:.86rem; color:#23254e }
.dk-search input::placeholder{ color:#a1a3a8 }
.dk-search .mg{ color:#a1a3a8; font-size:1rem }
.dk-headacts{ display:flex; align-items:center; gap:12px; flex-shrink:0 }
.dk-bell{ border:none; background:none; font-size:1.15rem; cursor:pointer; color:#23254e; padding:6px }
.dk-loginbtn{ display:flex; align-items:center; gap:8px; border:1px solid #d7d8db; background:#fff; color:#23254e;
  border-radius:10px; padding:9px 14px; font-family:inherit; font-size:.85rem; font-weight:700; cursor:pointer; transition:.2s }
.dk-loginbtn:hover{ border-color:#ef4056; color:#ef4056 }
.dk-cartbtn{ position:relative; border:none; background:none; font-size:1.3rem; cursor:pointer; padding:4px }
.dk-cartbtn .dk-bn{ position:absolute; top:-4px; left:-8px; background:#ef4056; color:#fff; font-size:.62rem; font-weight:800;
  min-width:18px; height:18px; border-radius:99px; display:grid; place-items:center; padding:0 4px; font-style:normal }

/* ناوبری دسته‌ها */
.dk-nav{ display:flex; align-items:center; gap:4px; padding:4px 0 10px; flex-wrap:wrap }
.dk-navcat{ display:flex; align-items:center; gap:7px; font-size:.88rem; font-weight:800; color:#23254e;
  background:none; border:none; cursor:pointer; padding:7px 10px; border-radius:9px }
.dk-navcat:hover{ color:#ef4056 }
.dk-navlink{ font-size:.82rem; color:#6b6e85; background:none; border:none; cursor:pointer; padding:7px 11px;
  border-radius:9px; display:flex; align-items:center; gap:6px; font-family:inherit }
.dk-navlink:hover{ color:#ef4056; background:#f6f7f9 }
.dk-navlink.hot{ color:#f9a825; font-weight:700 }
.dk-city{ margin-right:auto; display:flex; align-items:center; gap:7px; font-size:.82rem; color:#19bfda;
  background:none; border:1px solid #e3f6fa; padding:7px 12px; border-radius:10px; cursor:pointer; font-family:inherit }

/* هیرو کمپین تمام‌عرض */
.dk-hero{ background:radial-gradient(1200px 400px at 70% 20%, #10343f 0%, #071720 55%, #04121a 100%);
  border-radius:20px; overflow:hidden; position:relative; min-height:300px; display:flex; align-items:center }
.dk-heroin{ position:relative; z-index:2; width:100%; display:grid; grid-template-columns:1fr 1fr; align-items:center; padding:30px 44px }
.dk-herotxt h2{ color:#fff; font-size:clamp(1.4rem,3vw,2.2rem); font-weight:900; margin:0 0 10px; line-height:1.7 }
.dk-herotxt p{ color:#bcd8e2; font-size:.95rem; margin:0 0 6px }
.dk-herotxt .dk-sub2{ color:#f9a825; font-weight:800; font-size:.9rem; margin-bottom:18px }
.dk-herobtn{ background:#fff; color:#071720; border:none; border-radius:12px; padding:12px 26px; font-weight:800;
  font-family:inherit; font-size:.95rem; cursor:pointer; box-shadow:0 8px 24px rgba(255,255,255,.25) }
.dk-heroart{ position:relative; height:240px }
.dk-hcube{ position:absolute; width:74px; height:74px; background:linear-gradient(145deg,#c88a4a,#a5653a);
  border-radius:12px; box-shadow:0 14px 26px rgba(0,0,0,.5), inset 0 2px 8px rgba(255,255,255,.25);
  display:grid; place-items:center; font-size:2rem; animation:sffloat 6s ease-in-out infinite }
.dk-hcube::after{ content:'😊'; position:absolute; font-size:1rem; opacity:.9 }
.dk-glow{ position:absolute; inset:auto 20% -40px 20%; height:120px; background:radial-gradient(closest-side,#19bdc8,transparent);
  filter:blur(40px); opacity:.5 }

/* سرویس‌های دایره‌ای */
.dk-services{ display:flex; gap:0; justify-content:space-between; flex-wrap:wrap; background:#fff; border-radius:20px;
  padding:22px 30px; margin:18px 0 }
.dk-serv{ display:flex; flex-direction:column; align-items:center; gap:9px; width:92px; cursor:pointer; border:none; background:none; font-family:inherit }
.dk-servic{ width:62px; height:62px; border-radius:50%; display:grid; place-items:center; font-size:1.55rem;
  background:#f0f0f1; transition:.2s }
.dk-serv:hover .dk-servic{ transform:translateY(-4px); box-shadow:0 10px 20px rgba(35,37,78,.14) }
.dk-serv span{ font-size:.72rem; color:#23254e; font-weight:600; text-align:center }

/* شگفت‌انگیز */
.dk-amazing{ background:#fff; border-radius:20px; overflow:hidden; margin:18px 0; display:flex }
.dk-ampanel{ flex-shrink:0; width:180px; background:linear-gradient(180deg,#ef4056,#d93848); color:#fff; display:flex;
  flex-direction:column; align-items:center; justify-content:center; gap:12px; padding:20px; cursor:pointer }
.dk-ampct{ font-size:3rem } .dk-amttl{ font-size:1.15rem; font-weight:900 } .dk-amall{ font-size:.8rem; opacity:.9 }
.dk-amtimer{ background:rgba(255,255,255,.18); border-radius:12px; padding:7px 14px; font-size:1.05rem; font-weight:800;
  letter-spacing:2px; direction:ltr; font-variant-numeric:tabular-nums }
.dk-amscroll{ flex:1; display:flex; gap:0; overflow-x:auto; padding:10px; scrollbar-width:none }
.dk-amscroll::-webkit-scrollbar{ display:none }
.dk-amcard{ min-width:172px; border-left:1px solid #f0f0f1; padding:12px; display:flex; flex-direction:column; align-items:center;
  gap:8px; cursor:pointer; transition:.2s; position:relative }
.dk-amcard:hover{ transform:translateY(-3px) }
.dk-amtile{ width:110px; height:110px; border-radius:14px; display:grid; place-items:center; font-size:2.6rem }
.dk-amcard h4{ font-size:.78rem; color:#23254e; text-align:center; line-height:1.9; min-height:2.9em; margin:0 }
.dk-amprices{ text-align:center }
.dk-amprices .dk-old{ color:#a1a3a8; font-size:.78rem; text-decoration:line-through }
.dk-amprices .dk-new{ color:#ef4056; font-size:.92rem; font-weight:800 }
.dk-amcard .dk-badge{ position:absolute; top:8px; right:8px }

/* بنرهای کمپین */
.dk-banners{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:18px 0 }
.dk-banner{ border:none; border-radius:16px; padding:22px 18px; text-align:right; cursor:pointer; font-family:inherit;
  display:flex; flex-direction:column; gap:7px; transition:.25s; color:#fff; min-height:118px }
.dk-banner:nth-child(1){ background:linear-gradient(135deg,#0f6e56,#0a8f6a) }
.dk-banner:nth-child(2){ background:linear-gradient(135deg,#7a1f2b,#a32b3a) }
.dk-banner:nth-child(3){ background:linear-gradient(135deg,#5b3a8f,#7d54b8) }
.dk-banner:nth-child(4){ background:linear-gradient(135deg,#8a5a10,#b07718) }
.dk-banner:hover{ transform:translateY(-3px); box-shadow:0 12px 26px rgba(35,37,78,.18) }
.dk-banner b{ font-size:.98rem } .dk-banner span{ font-size:.78rem; opacity:.92 }
.dk-banner .dk-bcta{ font-size:.8rem; font-weight:800; margin-top:auto }

/* بخش کاروسل محصول */
.dk-section{ background:#fff; border-radius:20px; padding:18px 22px; margin:18px 0 }
.dk-sechead{ display:flex; align-items:baseline; justify-content:space-between; margin-bottom:4px }
.dk-sechead h3{ font-size:1.1rem; font-weight:900; color:#23254e; margin:0 }
.dk-sechead .dk-sub{ font-size:.78rem; color:#a1a3a8 }
.dk-seeall{ font-size:.85rem; color:#19bfda; background:none; border:none; cursor:pointer; font-family:inherit; font-weight:700 }
.dk-row{ display:flex; gap:0; overflow-x:auto; padding:6px 0; scrollbar-width:none }
.dk-row::-webkit-scrollbar{ display:none }
.dk-pcard{ min-width:196px; border-left:1px solid #f0f0f1; padding:14px; cursor:pointer; transition:.2s; position:relative }
.dk-pcard:hover{ transform:translateY(-3px) }
.dk-tile{ height:150px; border-radius:14px; display:grid; place-items:center; font-size:3.2rem; position:relative; margin-bottom:10px }
.dk-tile .dk-em{ filter:drop-shadow(0 8px 14px rgba(35,37,78,.18)) }
.dk-pcard h4{ font-size:.82rem; color:#23254e; line-height:2; min-height:3.2em; margin:0 0 6px; display:-webkit-box;
  -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden }
.dk-meta{ display:flex; align-items:center; gap:7px; margin-bottom:10px; flex-wrap:wrap }
.dk-grade{ display:flex; align-items:center; gap:3px; font-size:.7rem; color:#f9a825; font-weight:800;
  background:#fff8e6; padding:3px 8px; border-radius:8px }
.dk-bcc{ font-size:.66rem; color:#a1a3a8; direction:ltr }
.dk-badge{ background:#ef4056; color:#fff; font-size:.72rem; font-weight:800; padding:3px 9px; border-radius:99px }
.dk-prices{ display:flex; align-items:center; justify-content:space-between; gap:8px }
.dk-old{ color:#a1a3a8; font-size:.78rem; text-decoration:line-through }
.dk-new{ color:#23254e; font-size:.92rem; font-weight:800 }
.dk-new.disc{ color:#ef4056 }
.dk-quick{ position:absolute; bottom:12px; left:12px; width:34px; height:34px; border-radius:10px; border:none;
  background:#ef4056; color:#fff; font-size:1.1rem; cursor:pointer; opacity:0; transition:.2s; box-shadow:0 6px 14px rgba(239,64,86,.4) }
.dk-pcard:hover .dk-quick{ opacity:1 }
.dk-low{ position:absolute; top:10px; right:10px; background:#f9a825; color:#4a3200; font-size:.66rem; font-weight:800; padding:3px 9px; border-radius:99px }
.dk-out{ position:absolute; inset:0; background:rgba(255,255,255,.75); display:grid; place-items:center;
  color:#a1a3a8; font-weight:800; border-radius:14px }

/* دایره دسته‌ها */
.dk-circles{ display:flex; gap:26px; justify-content:space-between; flex-wrap:wrap; background:#fff; border-radius:20px; padding:24px 30px; margin:18px 0 }
.dk-circle{ display:flex; flex-direction:column; align-items:center; gap:10px; border:none; background:none; cursor:pointer; font-family:inherit }
.dk-circleic{ width:92px; height:92px; border-radius:50%; display:grid; place-items:center; font-size:2.5rem;
  background:linear-gradient(145deg,#f6f7f9,#eef0f3); border:1px solid #eceef1; transition:.25s }
.dk-circle:hover .dk-circleic{ transform:scale(1.07); box-shadow:0 12px 24px rgba(35,37,78,.14) }
.dk-circle span{ font-size:.76rem; color:#23254e; font-weight:700 }

/* درباره ما و فوتر */
.dk-about{ background:#fff; border-radius:20px; padding:26px 30px; margin:18px 0 }
.dk-aboutp{ color:#3f4064; line-height:2.2; font-size:.92rem; text-align:justify }
.dk-stats{ display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:12px; margin-top:20px }
.dk-stat{ background:#f6f7f9; border-radius:14px; text-align:center; padding:16px 10px }
.dk-stat b{ display:block; font-size:1.5rem; font-weight:900; color:#ef4056 }
.dk-stat span{ font-size:.76rem; color:#6b6e85 }
.dk-why{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:12px; margin-top:16px }
.dk-whyi{ display:flex; gap:11px; background:#f6f7f9; border-radius:14px; padding:14px }
.dk-whyic{ font-size:1.6rem } .dk-whyi h4{ margin:0 0 5px; font-size:.86rem; color:#23254e } .dk-whyi p{ margin:0; font-size:.74rem; color:#6b6e85; line-height:1.9 }
.dk-footer{ background:#fff; border-radius:20px 20px 0 0; margin-top:24px; padding:28px 30px 0 }
.dk-footin{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:22px; padding-bottom:20px }
.dk-footer h4{ font-size:.92rem; color:#23254e; margin:0 0 12px }
.dk-footer ul{ list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:9px }
.dk-footer li, .dk-footer a{ font-size:.8rem; color:#6b6e85; text-decoration:none }
.dk-footer a:hover{ color:#ef4056 }
.dk-trust{ display:flex; gap:18px; flex-wrap:wrap; border-top:1px solid #f0f0f1; padding:16px 0; color:#a1a3a8; font-size:.74rem }
.dk-copy{ border-top:1px solid #f0f0f1; padding:14px 0 20px; color:#a1a3a8; font-size:.74rem; text-align:center }

/* پشتیبانی شناور */
.dk-chat{ position:fixed; bottom:22px; right:22px; z-index:90 }
.dk-chatbtn{ width:56px; height:56px; border-radius:50%; border:none; background:#19bfda; color:#fff; font-size:1.4rem;
  cursor:pointer; box-shadow:0 10px 24px rgba(25,191,218,.45); transition:.2s }
.dk-chatbtn:hover{ transform:scale(1.08) }
.dk-chatpop{ position:fixed; bottom:88px; right:22px; z-index:90; background:#fff; border-radius:16px; box-shadow:0 16px 40px rgba(35,37,78,.25);
  padding:18px; width:250px; animation:shpin .2s }
.dk-chatpop h4{ margin:0 0 10px; font-size:.92rem; color:#23254e }
.dk-chatpop p{ margin:0 0 8px; font-size:.8rem; color:#6b6e85; line-height:2 }

/* ───── صفحه فهرست /shop ───── */
.dk-crumb{ display:flex; align-items:center; gap:8px; font-size:.78rem; color:#a1a3a8; padding:16px 0 8px; flex-wrap:wrap }
.dk-crumb button{ background:none; border:none; color:#6b6e85; cursor:pointer; font-family:inherit; font-size:.78rem }
.dk-crumb button:hover{ color:#ef4056 }
.dk-listing{ display:grid; grid-template-columns:250px 1fr; gap:16px; align-items:start }
.dk-filters{ background:#fff; border-radius:16px; padding:18px; position:sticky; top:118px }
.dk-filters h4{ margin:0 0 12px; font-size:.92rem; color:#23254e }
.dk-fcat{ display:flex; align-items:center; gap:9px; padding:9px 10px; border-radius:10px; cursor:pointer;
  font-size:.84rem; color:#3f4064; border:none; background:none; width:100%; text-align:right; font-family:inherit }
.dk-fcat:hover{ background:#f6f7f9 } .dk-fcat.on{ background:#fff0f1; color:#ef4056; font-weight:800 }
.dk-fsort{ width:100%; padding:10px; border-radius:10px; border:1px solid #e0e0e2; font-family:inherit; font-size:.84rem; margin-top:14px; background:#fff; color:#23254e }
.dk-grid2{ display:grid; grid-template-columns:repeat(auto-fill,minmax(210px,1fr)); gap:12px }
.dk-grid2 .dk-pcard{ border:1px solid #f0f0f1; border-radius:16px; background:#fff; min-width:0 }
.dk-count{ font-size:.8rem; color:#a1a3a8; padding:10px 2px }

/* ───── صفحه محصول ───── */
.dk-product{ display:grid; grid-template-columns:300px 1fr 340px; gap:20px; align-items:start }
.dk-gallery{ background:#fff; border-radius:16px; padding:20px; position:sticky; top:118px; text-align:center }
.dk-bigimg{ height:260px; border-radius:14px; display:grid; place-items:center; font-size:5.5rem; margin-bottom:12px }
.dk-thumbs{ display:flex; gap:8px; justify-content:center; flex-wrap:wrap }
.dk-thumb{ width:52px; height:52px; border-radius:10px; display:grid; place-items:center; font-size:1.5rem;
  border:2px solid #e0e0e2; cursor:pointer; background:#fff; transition:.15s }
.dk-thumb.on{ border-color:#ef4056 }
.dk-dkp{ font-size:.68rem; color:#a1a3a8; margin-top:10px; direction:ltr }
.dk-pinfo{ background:#fff; border-radius:16px; padding:22px 26px }
.dk-pinfo h1{ font-size:1.2rem; font-weight:900; color:#23254e; margin:0 0 12px; line-height:2 }
.dk-chips{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px }
.dk-chip{ font-size:.72rem; background:#f6f7f9; color:#3f4064; padding:5px 11px; border-radius:99px }
.dk-features{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin:16px 0 }
.dk-feature{ background:#f6f7f9; border-radius:12px; padding:12px; text-align:center }
.dk-feature .k{ font-size:.7rem; color:#a1a3a8; display:block; margin-bottom:5px }
.dk-feature .v{ font-size:.82rem; color:#23254e; font-weight:700 }
.dk-tabs{ display:flex; gap:4px; border-bottom:2px solid #f0f0f1; margin:22px 0 16px }
.dk-tab{ border:none; background:none; font-family:inherit; font-size:.88rem; color:#6b6e85; padding:11px 16px; cursor:pointer; border-bottom:2px solid transparent; margin-bottom:-2px }
.dk-tab.on{ color:#ef4056; border-color:#ef4056; font-weight:800 }
.dk-desc{ color:#3f4064; line-height:2.3; font-size:.9rem; text-align:justify }
.dk-spec{ width:100%; border-collapse:collapse }
.dk-spec td{ padding:12px 8px; font-size:.84rem; border-bottom:1px solid #f0f0f1 }
.dk-spec td:first-child{ color:#a1a3a8; width:45% } .dk-spec td:last-child{ color:#23254e; font-weight:600 }
.dk-buybox{ background:#fff; border-radius:16px; padding:20px; position:sticky; top:118px }
.dk-seller{ display:flex; align-items:center; justify-content:space-between; padding-bottom:14px; border-bottom:1px solid #f0f0f1; margin-bottom:14px }
.dk-seller b{ font-size:.9rem; color:#23254e } .dk-seller .sat{ color:#0e7a46; font-size:.72rem; font-weight:700 }
.dk-buyprice{ text-align:left; margin-bottom:14px }
.dk-buyprice .dk-old{ display:block; text-align:left } .dk-buyprice .dk-new{ font-size:1.35rem }
.dk-ctabuy{ width:100%; padding:14px; border:none; border-radius:12px; background:#ef4056; color:#fff; font-weight:800;
  font-family:inherit; font-size:.95rem; cursor:pointer; box-shadow:0 8px 20px rgba(239,64,86,.35); transition:.2s }
.dk-ctabuy:hover{ transform:translateY(-2px) } .dk-ctabuy:disabled{ background:#e0e0e2; color:#a1a3a8; cursor:not-allowed; box-shadow:none }
.dk-guarantee{ display:flex; align-items:center; gap:9px; font-size:.76rem; color:#6b6e85; padding:9px 0; border-bottom:1px dashed #f0f0f1 }
.dk-guarantee:last-child{ border:none }
.dk-pghost{ width:100%; margin-top:10px; padding:11px; border-radius:12px; border:1px dashed #c9ccd3; background:none;
  cursor:pointer; font-family:inherit; font-size:.8rem; color:#3f4064; font-weight:700 }
.dk-pghost:hover{ border-color:#ef4056; color:#ef4056 }

/* ───── صفحه سبد ───── */
.dk-cartpage{ display:grid; grid-template-columns:1fr 300px; gap:16px; align-items:start }
.dk-cartmain{ background:#fff; border-radius:20px; padding:24px 28px; min-height:300px }
.dk-cartmain h2{ font-size:1.1rem; font-weight:900; color:#23254e; margin:0 0 18px }
.dk-empty{ text-align:center; padding:40px 0 }
.dk-empty .em{ font-size:4.5rem; display:block; margin-bottom:14px }
.dk-empty p{ color:#23254e; font-weight:800; font-size:1rem; margin:0 }
.dk-citem{ display:flex; align-items:center; gap:14px; padding:16px 0; border-bottom:1px solid #f0f0f1 }
.dk-citem:last-child{ border:none }
.dk-ctile{ width:96px; height:96px; border-radius:12px; display:grid; place-items:center; font-size:2.4rem; flex-shrink:0; cursor:pointer }
.dk-cn{ flex:1 } .dk-cn b{ display:block; font-size:.88rem; color:#23254e; margin-bottom:7px } .dk-cn .dk-new{ font-size:.88rem }
.dk-sumcard{ background:#fff; border-radius:16px; padding:20px; position:sticky; top:118px }
.dk-sumcard .row{ display:flex; justify-content:space-between; font-size:.86rem; color:#3f4064; padding:9px 0 }
.dk-sumcard .total{ border-top:1px solid #f0f0f1; margin-top:8px; font-weight:900; color:#23254e; font-size:1rem }
.dk-sumcard .total b{ color:#ef4056 }
.dk-shipping{ display:flex; align-items:center; gap:8px; background:#e8f6ee; color:#0e7a46; border-radius:12px;
  padding:11px 14px; font-size:.78rem; font-weight:700; margin:14px 0 }

/* واکنش‌گرایی دیجی‌کالایی */
@media (max-width:1024px){
  .dk-product{ grid-template-columns:1fr }
  .dk-gallery,.dk-buybox{ position:static }
  .dk-listing{ grid-template-columns:1fr }
  .dk-filters{ position:static }
  .dk-banners{ grid-template-columns:repeat(2,1fr) }
}
@media (max-width:768px){
  .dk-heroin{ grid-template-columns:1fr; padding:24px }
  .dk-heroart{ display:none }
  .dk-ampanel{ width:130px } .dk-ampct{ font-size:2.2rem }
  .dk-cartpage{ grid-template-columns:1fr }
  .dk-sumcard{ position:static }
  .dk-services{ gap:14px; justify-content:center }
  .dk-headin{ flex-wrap:wrap }
  .dk-search{ order:5; min-width:100% }
  .dk-city{ display:none }
}
@media (max-width:640px){
  .dk-banners{ grid-template-columns:1fr 1fr }
  .dk-features{ grid-template-columns:1fr }
  .dk-circles{ gap:14px; justify-content:center }
  .dk-circleic{ width:70px; height:70px; font-size:1.9rem }
}
"""
io.open(CSS, "w", encoding="utf-8").write(s)
print("✅ CSS دیجی‌کالایی اعمال شد")
