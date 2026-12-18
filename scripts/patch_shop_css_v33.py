# -*- coding: utf-8 -*-
"""patch_shop_css_v33.py — CSS ویترین و فروشگاه دیجیتال + کارت محتوای مدیر"""
import io, os

CSS = os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "styles.css")
s = io.open(CSS, encoding="utf-8").read()

s += """
/* ═════════ ویترین عمومی و فروشگاه دیجیتال نسخه ۳٫۳ — طراحی تجاری روشن مستقل از تم‌ها ═════════ */
.sf-root{ position:relative; z-index:5; min-height:100vh; background:#ffffff; color:#17181a;
  font-family:'Vazirmatn',Tahoma,sans-serif; direction:rtl; }
.sf-wrap{ max-width:1200px; margin:0 auto; padding:0 18px }
.sf-root h1,.sf-root h2,.sf-root h3,.sf-root h4{ line-height:1.5 }

/* هدر */
.sf-head{ position:sticky; top:0; z-index:50; background:#fff; border-bottom:1px solid #eee; box-shadow:0 2px 12px rgba(0,0,0,.06) }
.sf-headin{ display:flex; align-items:center; gap:16px; padding:10px 18px; flex-wrap:wrap }
.sf-logo{ display:flex; align-items:center; gap:10px; color:#17181a; text-decoration:none; flex-shrink:0 }
.sf-lg{ font-size:1.9rem; line-height:1 }
.sf-logo b{ font-size:1.05rem; display:block }
.sf-logo small{ font-size:.7rem; color:#8b8f94; display:block }
.sf-search{ flex:1; min-width:220px; display:flex; background:#f4f5f7; border-radius:12px; overflow:hidden; border:1.5px solid transparent; transition:.2s }
.sf-search:focus-within{ border-color:#ef394e; background:#fff }
.sf-search input{ flex:1; border:none; background:none; padding:11px 14px; font-family:inherit; font-size:.88rem; outline:none; color:#17181a }
.sf-search button{ border:none; background:none; padding:0 14px; font-size:1rem; cursor:pointer }
.sf-acts{ display:flex; align-items:center; gap:10px; flex-shrink:0 }
.sf-cartbtn{ position:relative; display:flex; align-items:center; gap:6px; padding:9px 14px; border-radius:12px;
  border:1px solid #e6e7eb; background:#fff; cursor:pointer; font-family:inherit; font-size:.85rem }
.sf-cartbtn:hover{ border-color:#ef394e; color:#ef394e }
.sf-ic{ font-size:1.05rem }
.sf-bn{ position:absolute; top:-7px; left:-7px; background:#ef394e; color:#fff; font-size:.66rem; font-weight:800;
  min-width:19px; height:19px; border-radius:99px; display:grid; place-items:center; padding:0 5px; font-style:normal }
.sf-shopbtn{ padding:11px 20px; border-radius:12px; border:none; cursor:pointer; font-family:inherit;
  background:linear-gradient(135deg,#ef394e,#d3222f); color:#fff; font-weight:800; font-size:.9rem;
  box-shadow:0 6px 18px rgba(239,57,78,.35); transition:.25s }
.sf-shopbtn:hover{ transform:translateY(-2px); box-shadow:0 10px 24px rgba(239,57,78,.45) }
.sf-shopbtn.back{ background:#17181a; box-shadow:none }
.sf-staff{ font-size:.78rem; color:#5f6672; text-decoration:none; padding:8px 10px; border-radius:9px; border:1px dashed #d5d9df }
.sf-staff:hover{ color:#ef394e; border-color:#ef394e }

/* هیرو */
.sf-hero{ background:linear-gradient(180deg,#fff7f2,#ffffff 70%) }
.sf-heroin{ display:grid; grid-template-columns:1.15fr .85fr; gap:30px; align-items:center; padding:34px 18px 30px }
.sf-badge{ display:inline-block; background:#fff; border:1px solid #ffd2d6; color:#ef394e; font-size:.8rem;
  font-weight:700; padding:7px 14px; border-radius:99px; margin-bottom:14px }
.sf-herotxt h1{ font-size:clamp(1.6rem,3.6vw,2.5rem); font-weight:900; margin:0 0 10px }
.sf-herotxt p{ color:#5f6672; font-size:1.02rem; margin:0 0 20px }
.sf-heroc{ display:flex; gap:12px; flex-wrap:wrap; margin-bottom:18px }
.sf-cta{ padding:14px 26px; border-radius:14px; border:none; cursor:pointer; font-family:inherit;
  background:linear-gradient(135deg,#ef394e,#d3222f); color:#fff; font-weight:800; font-size:1rem;
  box-shadow:0 8px 22px rgba(239,57,78,.38); transition:.25s }
.sf-cta:hover{ transform:translateY(-2px) }
.sf-cta.ghost{ background:#fff; color:#ef394e; border:2px solid #ef394e; box-shadow:none }
.sf-cta.wide{ width:100%; margin-top:12px }
.sf-cta.big{ font-size:1.1rem; padding:16px 34px }
.sf-trust{ display:flex; gap:16px; flex-wrap:wrap; color:#5f6672; font-size:.82rem; font-weight:600 }
.sf-heroart{ position:relative; min-height:300px }
.sf-tile{ position:absolute; width:112px; height:112px; border-radius:26px; display:grid; place-items:center;
  font-size:3rem; background:#fff; box-shadow:0 12px 30px rgba(23,24,26,.12); animation:sffloat 5s ease-in-out infinite }
.sf-tile.t1{ top:8%; right:10% } .sf-tile.t2{ top:36%; right:38%; animation-delay:.5s; width:130px; height:130px; font-size:3.4rem }
.sf-tile.t3{ top:2%; right:56%; animation-delay:1s } .sf-tile.t4{ bottom:6%; right:12%; animation-delay:1.5s }
.sf-tile.t5{ bottom:2%; right:52%; animation-delay:2s } .sf-tile.t6{ top:40%; right:78%; animation-delay:.8s }
@keyframes sffloat{ 0%,100%{ transform:translateY(0) } 50%{ transform:translateY(-12px) } }
.sf-pricetag{ position:absolute; bottom:18%; right:32%; background:#17181a; color:#fff; font-size:.85rem;
  padding:9px 16px; border-radius:12px; box-shadow:0 8px 20px rgba(0,0,0,.3) }
.sf-pricetag b{ color:#ffb300 }

/* بنرها و دسته‌ها */
.sf-banners{ display:grid; grid-template-columns:1fr 1fr; gap:14px; padding-top:8px }
.sf-banner{ text-align:right; padding:20px 24px; border:none; border-radius:18px; cursor:pointer;
  font-family:inherit; display:flex; flex-direction:column; gap:6px; transition:.25s; color:#17181a }
.sf-banner.b1{ background:linear-gradient(120deg,#ffe9d6,#fff6ec) } .sf-banner.b2{ background:linear-gradient(120deg,#e5f4e0,#f3fbe9) }
.sf-banner:hover{ transform:translateY(-3px); box-shadow:0 12px 26px rgba(0,0,0,.1) }
.sf-bt{ font-size:1.15rem; font-weight:900 } .sf-bs{ font-size:.85rem; color:#5f6672 }
.sf-bc{ font-size:.85rem; font-weight:800; color:#ef394e }
.sf-cats{ display:flex; gap:10px; flex-wrap:wrap; padding:18px 18px 6px }
.sf-cat{ padding:10px 18px; border-radius:12px; border:1px solid #e6e7eb; background:#fff; cursor:pointer;
  font-family:inherit; font-size:.88rem; font-weight:700; color:#3a3d42; transition:.2s }
.sf-cat:hover{ border-color:#ef394e; color:#ef394e }
.sf-cat.on{ background:#ef394e; border-color:#ef394e; color:#fff }
.sf-cats.shop{ background:#fff; border-top:1px solid #f2f3f5 }
.sf-sort{ margin-right:auto; padding:9px 14px; border-radius:11px; border:1px solid #e6e7eb;
  font-family:inherit; font-size:.85rem; background:#fff; color:#17181a }

/* بخش‌ها و کارت محصول */
.sf-sec{ padding-top:26px }
.sf-sechead{ display:flex; align-items:center; justify-content:space-between; margin-bottom:16px }
.sf-sechead h2{ font-size:1.4rem; font-weight:900; margin:0 }
.sf-more{ border:none; background:none; color:#ef394e; font-weight:700; cursor:pointer; font-family:inherit; font-size:.9rem }
.sf-qnote{ background:#fff7f7; border:1px solid #ffd2d6; color:#c02432; padding:10px 16px; border-radius:12px;
  font-size:.85rem; margin:16px 0 0; display:flex; gap:12px; align-items:center }
.sf-qnote button{ border:none; background:none; color:#ef394e; font-weight:700; cursor:pointer; font-family:inherit }
.sf-grid{ display:grid; grid-template-columns:repeat(auto-fill,minmax(215px,1fr)); gap:14px }
.sf-card{ background:#fff; border:1px solid #eceef1; border-radius:18px; overflow:hidden; cursor:pointer;
  transition:.22s; display:flex; flex-direction:column }
.sf-card:hover{ box-shadow:0 14px 30px rgba(0,0,0,.12); transform:translateY(-3px); border-color:#ffd2d6 }
.sf-img{ position:relative; height:150px; display:grid; place-items:center }
.sf-em{ font-size:3.6rem; filter:drop-shadow(0 8px 14px rgba(0,0,0,.15)) }
.sf-lblw{ position:absolute; top:10px; right:10px; background:#f9a825; color:#4a3200; font-size:.68rem;
  font-weight:800; padding:4px 10px; border-radius:99px }
.sf-lblout{ position:absolute; inset:0; display:grid; place-items:center; background:rgba(255,255,255,.72);
  color:#9aa0a8; font-weight:800; font-size:1rem }
.sf-cbody{ padding:12px 14px 14px; display:flex; flex-direction:column; gap:8px; flex:1 }
.sf-cbody h3{ font-size:.92rem; font-weight:800; margin:0; min-height:2.6em }
.sf-cmeta{ display:flex; gap:6px; flex-wrap:wrap; align-items:center }
.sf-grade{ background:#e8f6ee; color:#0e7a46; font-size:.68rem; font-weight:800; padding:3px 9px; border-radius:99px }
.sf-cattag{ background:#eef1f4; color:#5f6672; font-size:.68rem; font-weight:700; padding:3px 9px; border-radius:99px }
.sf-cmeta code{ font-size:.66rem; color:#9aa0a8; direction:ltr }
.sf-crow{ display:flex; align-items:center; justify-content:space-between; margin-top:auto }
.sf-crow b{ font-size:.95rem; color:#17181a }
.sf-add{ padding:8px 16px; border-radius:10px; border:none; background:#ef394e; color:#fff; font-weight:800;
  cursor:pointer; font-family:inherit; font-size:.85rem; transition:.2s }
.sf-add:hover{ background:#d3222f }
.sf-add:disabled{ background:#e6e7eb; color:#9aa0a8; cursor:not-allowed }
.sf-empty{ grid-column:1/-1; text-align:center; padding:40px; color:#8b8f94; font-size:.95rem }

/* معرفی شرکت */
.sf-about{ padding-top:34px; padding-bottom:8px }
.sf-aboutp{ color:#3a3d42; line-height:2.1; font-size:.98rem; text-align:justify; max-width:860px }
.sf-stats{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin:22px 0 }
.sf-stat{ background:#fafbfc; border:1px solid #eceef1; border-radius:16px; text-align:center; padding:18px 10px }
.sf-stat b{ display:block; font-size:1.6rem; font-weight:900; color:#ef394e }
.sf-stat span{ font-size:.8rem; color:#5f6672 }
.sf-why{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px }
.sf-whyi{ display:flex; gap:12px; background:#fff; border:1px solid #eceef1; border-radius:16px; padding:16px }
.sf-whyic{ font-size:1.7rem; flex-shrink:0 }
.sf-whyi h4{ margin:0 0 6px; font-size:.9rem } .sf-whyi p{ margin:0; font-size:.78rem; color:#5f6672; line-height:1.9 }

/* CTA و فوتر */
.sf-ctaband{ display:flex; align-items:center; justify-content:space-between; gap:18px; flex-wrap:wrap;
  background:linear-gradient(120deg,#1c1d21,#33353c); border-radius:22px; padding:26px 30px; margin:30px 0; color:#fff }
.sf-ctaband h2{ margin:0 0 6px; font-size:1.25rem } .sf-ctaband p{ margin:0; color:#c9ccd3; font-size:.9rem }
.sf-foot{ background:#fafbfc; border-top:1px solid #eceef1; margin-top:20px }
.sf-footin{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:24px; padding:30px 18px }
.sf-foot h4{ margin:0 0 12px; font-size:.95rem }
.sf-foot ul{ list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:9px }
.sf-foot li, .sf-foot a{ font-size:.85rem; color:#5f6672; text-decoration:none }
.sf-foot a:hover{ color:#ef394e }
.sf-copy{ color:#9aa0a8; font-size:.78rem; padding:14px 18px 26px; border-top:1px solid #f2f3f5 }

/* مودال‌ها، سبد، تسویه */
.shp-modal{ position:fixed; inset:0; z-index:100; background:rgba(12,14,18,.55); display:grid; place-items:center; padding:16px }
.shp-modal.drawer{ place-items:stretch end }
.shp-dialog{ position:relative; background:#fff; border-radius:22px; max-width:680px; width:100%;
  max-height:88vh; overflow:auto; padding:24px; animation:shpin .22s cubic-bezier(.34,1.4,.64,1) }
@keyframes shpin{ from{ opacity:0; transform:translateY(14px) } to{ opacity:1; transform:none } }
.shp-dialog.cartd{ max-width:420px; height:100vh; max-height:none; border-radius:0 }
.shp-x{ position:absolute; top:14px; left:14px; border:none; background:#f4f5f7; width:34px; height:34px;
  border-radius:50%; cursor:pointer; font-size:.9rem }
.shp-dialog.grid2{ display:grid; grid-template-columns:1fr 1fr; gap:18px }
.shp-img{ height:200px; border-radius:18px; display:grid; place-items:center; margin-bottom:16px }
.shp-dialog.grid2 .shp-img{ height:230px; margin:0 }
.shp-info h3{ margin:0 0 10px; font-size:1.2rem }
.shp-desc{ color:#5f6672; font-size:.85rem; line-height:2 }
.shp-stock{ font-size:.85rem; color:#5f6672; margin:10px 0 } .shp-stock b{ color:#0e7a46 }
.shp-buyc{ display:flex; align-items:center; justify-content:space-between; margin:14px 0 }
.shp-qty{ display:flex; align-items:center; gap:0; border:1px solid #e6e7eb; border-radius:12px; overflow:hidden }
.shp-qty button{ width:36px; height:36px; border:none; background:#fafbfc; cursor:pointer; font-size:1rem }
.shp-qty b{ min-width:40px; text-align:center; font-size:.95rem }
.shp-qty.sm button{ width:28px; height:28px }
.shp-price{ font-size:1.25rem; color:#ef394e }
.shp-ghost{ display:block; width:100%; margin-top:10px; padding:12px; border-radius:12px; border:1px dashed #c9ccd3;
  background:none; cursor:pointer; font-family:inherit; font-size:.85rem; color:#3a3d42; font-weight:700 }
.shp-ghost:hover{ border-color:#ef394e; color:#ef394e }
.shp-note{ color:#8b8f94; font-size:.78rem; line-height:1.9 }
.shp-citems{ display:flex; flex-direction:column; gap:12px; margin:14px 0 }
.shp-citem{ display:flex; align-items:center; gap:12px; border:1px solid #eceef1; border-radius:14px; padding:10px 12px }
.shp-ce{ font-size:1.7rem } .shp-cn{ flex:1 } .shp-cn b{ display:block; font-size:.85rem }
.shp-cn span{ font-size:.78rem; color:#8b8f94 }
.shp-total{ display:flex; justify-content:space-between; padding:14px 4px; font-size:1rem; border-top:1px solid #eceef1 }
.shp-total b{ color:#ef394e; font-size:1.1rem }
.shp-err{ background:#fff2f3; color:#c02432; padding:10px 14px; border-radius:11px; font-size:.85rem; margin:10px 0 }
.shp-inp{ width:100%; padding:12px 14px; border-radius:12px; border:1.5px solid #e6e7eb; margin:8px 0;
  font-family:inherit; font-size:.9rem; outline:none; box-sizing:border-box }
.shp-inp:focus{ border-color:#ef394e }
.shp-doneic{ font-size:3rem; text-align:center } .shp-doneic.warn{ opacity:.9 }
.shp-dialog.done{ text-align:center; max-width:460px }
.shp-code{ display:inline-block; background:#fafbfc; border:1px dashed #c9ccd3; padding:10px 22px;
  border-radius:12px; font-size:1.1rem; font-weight:800; direction:ltr; margin:10px 0 }
.shp-brow{ display:flex; gap:10px; justify-content:center; flex-wrap:wrap }
.shp-track{ text-align:right; background:#fafbfc; border:1px solid #eceef1; border-radius:14px; padding:14px; margin-top:14px; font-size:.88rem }
.shp-ti{ color:#5f6672; padding:6px 0; border-bottom:1px dashed #eceef1 }
.shp-tt{ display:block; margin-top:8px; color:#ef394e }
.shp-dialog.paying{ text-align:center; max-width:320px }

/* کارت محتوای وب‌سایت مدیر */
.webcard .wrow{ display:flex; gap:10px; flex-wrap:wrap; margin-bottom:10px }
.webcard .wrow > *{ flex:1; min-width:150px }
.webcard input,.webcard textarea{ padding:10px 12px; border-radius:11px; background:var(--glass); border:1px solid var(--line);
  color:var(--txt); font-family:var(--f); font-size:.85rem; width:100% }
.webcard textarea{ min-height:70px; resize:vertical }
.webcard .wlbl{ font-size:.72rem; color:var(--mut); font-weight:700; display:block; margin:8px 0 4px }
.webcard .inqt td{ font-size:.8rem }

/* واکنش‌گرایی */
@media (max-width:860px){
  .sf-heroin{ grid-template-columns:1fr; }
  .sf-heroart{ min-height:240px }
  .sf-banners{ grid-template-columns:1fr }
  .sf-staff{ order:5; width:100%; text-align:center }
}
@media (max-width:640px){
  .sf-headin{ gap:10px }
  .sf-search{ order:4; min-width:100% }
  .sf-shopbtn{ padding:10px 14px; font-size:.8rem }
  .sf-lbl{ display:none }
  .shp-dialog.grid2{ grid-template-columns:1fr }
  .sf-cats{ padding:12px }
}
"""
io.open(CSS, "w", encoding="utf-8").write(s)
print("✅ CSS ویترین/فروشگاه اعمال شد")
