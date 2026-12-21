"""站台共用元件:頂部導覽(含右上角控制項)、色票、站台頁腳本、頁殼。

控制項(繁/簡 + 深淺色)一律放在導覽列最右端。
- 報告頁:以 __NAV__ 注入導覽(只含標記),控制項由報告頁自己的 inline JS 綁定。
- 站台頁(archive/about):shell() 注入導覽 + SITE_JS(綁定主題 + 以 OpenCC 轉換 .cv 文字)。
"""

OPENCC = '<script src="https://cdn.jsdelivr.net/npm/opencc-js@1.0.5/dist/umd/full.js"></script>'

# PWA:manifest、主題色、圖示、Service Worker 註冊(報告頁與站台頁共用)
PWA_HEAD = (
    '<link rel="manifest" href="manifest.webmanifest">\n'
    '<meta name="theme-color" content="#1f5f8b">\n'
    '<link rel="icon" href="icons/favicon-64.png">\n'
    '<link rel="apple-touch-icon" href="icons/icon-192.png">\n'
    '<script>if("serviceWorker" in navigator){window.addEventListener("load",function(){'
    'navigator.serviceWorker.register("sw.js").catch(function(){})})}</script>'
)

# 頂部導覽(全寬,品牌靠左、連結與控制項靠右)。只含標記 + active 判斷,不綁定主題/語言。
NAV = """
<style>
  .sitenav{display:flex;align-items:center;gap:16px;flex-wrap:wrap;
    position:sticky;top:0;z-index:30;background:var(--bg);
    transform:translateZ(0);backface-visibility:hidden;
    padding:12px max(16px,env(safe-area-inset-right,0px)) 12px max(16px,env(safe-area-inset-left,0px));
    border-bottom:1px solid var(--border)}
  .sitenav .brand{font-family:var(--serif,Georgia,serif);font-weight:700;font-size:16px;
    color:var(--fg);text-decoration:none}
  .sitenav .nlinks{display:flex;gap:18px;margin-left:auto}
  .sitenav a.nl{font-size:14.5px;color:var(--muted);text-decoration:none;padding:4px 1px;
    border-bottom:2px solid transparent}
  .sitenav a.nl:hover{color:var(--fg)}
  .sitenav a.nl.active{color:var(--fg);border-bottom-color:var(--fg);font-weight:600}
  .navctl{display:flex;align-items:center;gap:8px}
  .navctl .seg{display:inline-flex;border:1px solid var(--border-strong);border-radius:999px;overflow:hidden}
  .navctl .seg button{font-family:var(--mono);font-size:12px;color:var(--muted);background:var(--surface);
    border:none;padding:4px 10px;cursor:pointer}
  .navctl .seg button.on{background:var(--accent);color:#fff}
  .navctl .tbtn{font-family:var(--mono);font-size:13px;color:var(--muted);background:var(--surface);
    border:1px solid var(--border-strong);border-radius:999px;padding:4px 11px;cursor:pointer}
  .navctl .tbtn:hover{color:var(--fg)}
  .navctl .tbtn.pwa{color:#fff;background:var(--accent);border-color:var(--accent);font-weight:600}
  .navctl .tbtn.pwa:hover{opacity:.9;color:#fff}
  /* 手機:漢堡按鈕叫出左側目錄(抽屜) */
  .navham{display:none;font-size:20px;line-height:1;color:var(--muted);background:none;border:none;cursor:pointer;padding:2px 10px 2px 0}
  .navham:hover{color:var(--fg)}
  @media (max-width:1199px){.navham.show{display:inline-flex;align-items:center}}
  .toc-backdrop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:49}
  .toc-backdrop.open{display:block}
  @media (max-width:1199px){
    .toc.open{display:flex!important;position:fixed;top:0;left:0;height:100vh;width:min(82vw,300px);
      min-width:0;max-width:none;background:var(--bg);border-right:1px solid var(--border);z-index:50;
      padding:calc(16px + env(safe-area-inset-top,0px)) 14px 24px max(16px,env(safe-area-inset-left,0px));
      box-shadow:2px 0 18px rgba(0,0,0,.35);overflow-y:auto}
  }
</style>
<header class="sitenav">
  <button class="navham" id="navHam" aria-label="选单" title="选单">☰</button>
  <a class="brand" href="index.html">CoinginAI 晨報</a>
  <nav class="nlinks">
    <a class="nl" data-p="home" href="index.html">今日晨報</a>
    <a class="nl" data-p="archive" href="archive.html">歷史晨報</a>
    <a class="nl" data-p="projects" href="projects.html">賽道</a>
    <a class="nl" data-p="about" href="about.html">關於</a>
  </nav>
  <div class="navctl">
    <span class="seg" id="langSeg"><button data-l="tw">繁</button><button data-l="cn">简</button></span>
    <button class="tbtn" id="themeBtn">◐</button>
    <button class="tbtn pwa" id="pwaBtn" hidden title="加到桌面">⤓ 加到桌面</button>
  </div>
</header>
<script>(function(){var f=(location.pathname.split('/').pop()||'index.html');
  var m={'':'home','index.html':'home','projects.html':'projects','archive.html':'archive','about.html':'about'};
  var cur=m[f]||(f.indexOf('report')===0?'archive':'');
  document.querySelectorAll('.sitenav a.nl').forEach(function(a){if(a.dataset.p===cur)a.classList.add('active');});
  // 手機漢堡:開/關左側目錄抽屜(頁面無 .toc 則移除按鈕)
  document.addEventListener('DOMContentLoaded',function(){
    var ham=document.getElementById('navHam'),tocEl=document.querySelector('nav.toc');
    if(!ham)return; if(!tocEl){ham.remove();return;}
    ham.classList.add('show');
    var bd=document.createElement('div');bd.className='toc-backdrop';document.body.appendChild(bd);
    function close(){tocEl.classList.remove('open');bd.classList.remove('open');}
    ham.addEventListener('click',function(){var o=!tocEl.classList.contains('open');
      tocEl.classList.toggle('open',o);bd.classList.toggle('open',o);});
    bd.addEventListener('click',close);
    tocEl.addEventListener('click',function(e){var a=e.target.closest('a');if(!a)return;
      if(a.classList.contains('grp'))return;  // 大分類展開器:不關閉抽屜,讓使用者看到子分類
      close();});
  });
  // PWA 安裝按钮:仅在浏览器判定可安装(beforeinstallprompt)时显示
  var btn=document.getElementById('pwaBtn'); if(btn){var dp=null;
    window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();dp=e;btn.hidden=false;});
    btn.addEventListener('click',function(){if(!dp)return;dp.prompt();
      (dp.userChoice||Promise.resolve()).then(function(){}).catch(function(){}).then(function(){dp=null;btn.hidden=true;});});
    window.addEventListener('appinstalled',function(){dp=null;btn.hidden=true;});
  }
})();</script>
"""

# 站台頁(archive/about)腳本:主題切換 + OpenCC 繁簡(轉換 class="cv" 的純文字節點)。
SITE_JS = OPENCC + """
<script>(function(){
  var r=document.documentElement;
  try{var t=localStorage.getItem('aicrypto-theme');if(t)r.setAttribute('data-theme',t);}catch(e){}
  var tb=document.getElementById('themeBtn');
  if(tb)tb.addEventListener('click',function(){var c=r.getAttribute('data-theme');
    var s=matchMedia('(prefers-color-scheme:dark)').matches;var n=(c?c==='dark':s)?'light':'dark';
    r.setAttribute('data-theme',n);try{localStorage.setItem('aicrypto-theme',n)}catch(e){}});
  var conv=null;try{conv=OpenCC.Converter({from:'cn',to:'tw'})}catch(e){}
  var lang='tw';try{var sv=localStorage.getItem('aicrypto-lang');if(sv)lang=sv;}catch(e){}
  function apply(){document.querySelectorAll('.cv').forEach(function(el){
      if(el.dataset.o===undefined)el.dataset.o=el.textContent;
      el.textContent=(lang==='tw'&&conv)?conv(el.dataset.o):el.dataset.o;});
    document.querySelectorAll('#langSeg button').forEach(function(b){b.classList.toggle('on',b.dataset.l===lang);});}
  var seg=document.getElementById('langSeg');
  if(seg)seg.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
    lang=b.dataset.l;try{localStorage.setItem('aicrypto-lang',lang)}catch(e){}apply();});
  window.__applyLang=apply;  /* 動態插入內容後可再呼叫以套用繁簡 */
  apply();
})();</script>
"""

TOKENS = """
  :root{
    --bg:#f4f2ec;--surface:#fffdf8;--surface-2:#efece3;--fg:#1c1b18;--muted:#726d63;--faint:#9a948a;
    --border:#e0dccf;--border-strong:#cfc9b8;--accent:#1f5f8b;--gold:#9a6b16;
    --sans:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;
    --serif:"Noto Serif TC","Songti TC",Georgia,serif;
    --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
  @media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
    --bg:#15140f;--surface:#1e1d17;--surface-2:#252319;--fg:#eceae2;--muted:#a39d8f;--faint:#75705f;
    --border:#312e24;--border-strong:#423e30;--accent:#6fb3dd;--gold:#d7a64a;color-scheme:dark}}
  :root[data-theme="dark"]{
    --bg:#15140f;--surface:#1e1d17;--surface-2:#252319;--fg:#eceae2;--muted:#a39d8f;--faint:#75705f;
    --border:#312e24;--border-strong:#423e30;--accent:#6fb3dd;--gold:#d7a64a;color-scheme:dark}
  *{box-sizing:border-box}
  html{overflow-y:scroll;overflow-anchor:none}
  body{background:var(--bg);color:var(--fg);font-family:var(--sans);line-height:1.6;font-size:15px;
    -webkit-font-smoothing:antialiased}
  a{color:var(--accent)}
"""

FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=Noto+Sans+TC:wght@400;600;700&family=Noto+Serif+TC:wght@700&'
         'family=IBM+Plex+Mono:wght@400;600&display=swap">')


def shell(title, main_html, extra_css=''):
    """組一個完整站台頁(非報告頁):色票 + 導覽(含控制項)+ 站台腳本 + 內容。"""
    return (f'<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            f'{PWA_HEAD}\n'
            f'<title>{title}</title>\n{FONTS}\n<style>{TOKENS}{extra_css}</style>\n'
            f'{NAV}\n{main_html}\n{SITE_JS}\n')
