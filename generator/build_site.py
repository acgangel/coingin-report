"""組站(新架構:單一 viewer + 每日 JSON + index.json)。

每天只要產 data/<date>.json,再跑本檔重建 data/index.json 即可;
HTML(index/report/archive/about)為固定檔,不隨天數增加。
"""
import json, os, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VIEWER = os.path.join(HERE, 'viewer.html')
sys.path.insert(0, HERE)
import sitegen as site  # noqa: E402


def _count(sections):
    return sum(len(s['items']) if 'items' in s
               else sum(len(g['items']) for g in s['groups']) for s in sections)


def build_index_json():
    """掃 data/*.json(排除 index.json),彙整成清單,最新在前。"""
    recs = []
    for p in glob.glob(os.path.join(ROOT, 'data', '*.json')):
        if os.path.basename(p) in ('index.json', 'sectors.json'):
            continue
        try:
            d = json.load(open(p, encoding='utf-8'))
            recs.append({'date': d['date'], 'pub': d.get('pub', ''),
                         'count': _count(d.get('sections', []))})
        except Exception as e:
            print('skip', p, e)
    recs.sort(key=lambda r: r['date'], reverse=True)
    with open(os.path.join(ROOT, 'data', 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(recs, f, ensure_ascii=False)
    return recs


def write_viewer():
    """viewer 注入導覽後,輸出為 index.html(今日)與 report.html(指定日期)。"""
    html = open(VIEWER, encoding='utf-8').read().replace('__NAV__', site.NAV)
    for name in ('index.html', 'report.html'):
        open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(html)


def build_archive():
    """歷史頁:前端讀 data/index.json 動態列出,不隨天數重建。"""
    css = """
      .wrap{max-width:720px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px)) calc(110px + env(safe-area-inset-bottom,0px))}
      .wrap h1{font-family:var(--serif);font-size:30px;margin:30px 0 4px}
      /* 左側年/月選單(寬螢幕顯示) */
      .toc{position:fixed;top:env(safe-area-inset-top,0px);left:0;height:calc(100vh - env(safe-area-inset-top,0px));
        width:calc((100vw - 760px)/2);min-width:150px;max-width:240px;display:none;flex-direction:column;
        gap:3px;z-index:8;box-sizing:border-box;overflow-y:auto;padding:92px 12px 24px max(16px,env(safe-area-inset-left,0px))}
      @media (min-width:1200px){.toc{display:flex}}
      .toc-label{font-family:var(--mono);font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--faint);padding:0 10px 7px}
      .toc a{display:flex;align-items:center;gap:9px;font-size:13.5px;color:var(--muted);text-decoration:none;
        padding:6px 10px;border-radius:8px;border-left:2px solid transparent;cursor:pointer;line-height:1.3}
      .toc a:hover{color:var(--fg);background:var(--surface)}
      .toc a.active{color:var(--accent);border-left-color:var(--accent);background:var(--surface);font-weight:600}
      .toc a .tn{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
      .toc a .tnum{font-family:var(--mono);font-size:10px;color:var(--faint)}
      .mon{font-family:var(--mono);font-size:12px;letter-spacing:.08em;color:var(--accent);
        text-transform:uppercase;margin:26px 0 2px}
      a.issue{display:flex;justify-content:space-between;align-items:baseline;gap:16px;flex-wrap:wrap;
        text-decoration:none;color:inherit;padding:16px 0;border-bottom:1px solid var(--border)}
      a.issue:hover .it-title{color:var(--accent)}
      .it-title{font-family:var(--serif);font-weight:700;font-size:20px;line-height:1.3}
      .it-meta{font-family:var(--mono);font-size:11.5px;letter-spacing:.04em;color:var(--faint);white-space:nowrap}
      .empty{color:var(--faint);padding:24px 0}
      .pager{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;align-items:center;margin:32px 0 8px}
      .pager button{font-family:var(--mono);font-size:13px;color:var(--muted);background:var(--surface);
        border:1px solid var(--border);border-radius:8px;padding:6px 11px;cursor:pointer;min-width:38px}
      .pager button:hover:not(:disabled){color:var(--fg);border-color:var(--accent)}
      .pager button.on{color:#fff;background:var(--accent);border-color:var(--accent);font-weight:600}
      .pager button:disabled{opacity:.4;cursor:default}
      .pager .pgap{color:var(--faint);padding:0 2px}
    """
    main = ('<nav class="toc" id="toc"></nav>'
            '<div class="wrap"><h1 class="cv">历史晨报</h1><div id="archlist" class="empty">載入中…</div></div>')
    script = """
<script>
(function(){
  var PER=20;  // 每頁期數(單一月份內分頁)
  var el=document.getElementById('archlist'),toc=document.getElementById('toc');
  fetch('data/index.json',{cache:'no-store'}).then(function(r){return r.json();}).then(function(list){
    if(!list.length){el.className='';el.textContent='尚無晨報';return;}
    var byMon={},order=[];
    list.forEach(function(it){var y=it.date.slice(0,4),m=parseInt(it.date.slice(5,7),10),label=y+'年'+m+'月';
      if(!byMon[label]){byMon[label]=[];order.push(label);}byMon[label].push(it);});
    function fmt(it){
      var p=it.date.split('-'),y=p[0],m=parseInt(p[1],10),d=parseInt(p[2],10);
      var title='「CoinginAI晨报」'+y+'/'+m+'/'+d;
      var tm=(it.pub||'').split(' ').slice(1).join(' ');
      var meta=(tm?tm+' · ':'')+it.count+' 条';
      return '<a class="issue" href="report.html?d='+it.date+'">'+
             '<span class="it-title cv">'+title+'</span><span class="it-meta cv">'+meta+'</span></a>';
    }
    function pager(cur,pages){
      if(pages<=1)return '';
      var h='<div class="pager"><button data-p="'+(cur-1)+'"'+(cur===1?' disabled':'')+'>‹ 上一頁</button>';
      var nums=[];for(var i=1;i<=pages;i++){if(i===1||i===pages||Math.abs(i-cur)<=2)nums.push(i);}
      var last=0;
      nums.forEach(function(i){if(last&&i-last>1)h+='<span class="pgap">…</span>';
        h+='<button class="pnum'+(i===cur?' on':'')+'" data-p="'+i+'">'+i+'</button>';last=i;});
      return h+'<button data-p="'+(cur+1)+'"'+(cur===pages?' disabled':'')+'>下一頁 ›</button></div>';
    }
    var curMon=order[0],curPage=1;
    function renderList(){
      var items=byMon[curMon]||[],pages=Math.ceil(items.length/PER);
      if(curPage>pages)curPage=1;
      var slice=items.slice((curPage-1)*PER,curPage*PER);
      var html='<div class="mon cv">'+curMon+'</div>';
      slice.forEach(function(it){html+=fmt(it);});
      html+=pager(curPage,pages);
      el.className='';el.innerHTML=html;
      el.querySelectorAll('.pager button[data-p]').forEach(function(b){if(b.disabled)return;
        b.onclick=function(){curPage=parseInt(b.dataset.p,10);renderList();window.scrollTo({top:0});};});
      if(window.__applyLang)window.__applyLang();
    }
    toc.innerHTML='<div class="toc-label cv">年 / 月</div>'+order.map(function(lb){
      return '<a data-m="'+lb+'"><span class="tn cv">'+lb+'</span><span class="tnum">'+byMon[lb].length+'</span></a>';}).join('');
    function setActive(){toc.querySelectorAll('a').forEach(function(a){a.classList.toggle('active',a.dataset.m===curMon);});}
    toc.querySelectorAll('a').forEach(function(a){a.onclick=function(){
      curMon=a.dataset.m;curPage=1;setActive();renderList();window.scrollTo({top:0});};});
    setActive();renderList();
  }).catch(function(e){el.textContent='載入失敗:'+e;});
})();
</script>"""
    page = site.shell('CoinginAI晨報 · 歷史', main + script, extra_css=css)
    open(os.path.join(ROOT, 'archive.html'), 'w', encoding='utf-8').write(page)


def build_about():
    css = """
      .wrap{max-width:680px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px)) calc(110px + env(safe-area-inset-bottom,0px))}
      .wrap h1{font-family:var(--serif);font-size:32px;margin:34px 0 6px}
      .wrap h2{font-family:var(--serif);font-size:19px;margin:28px 0 8px}
      .wrap p{color:var(--muted);margin:0 0 12px}
      .disc{font-size:12.5px;color:var(--faint);border-top:1px solid var(--border);margin-top:28px;padding-top:14px}
    """
    main = """
<div class="wrap">
  <h1 class="cv">关于 CoinginAI 晨报</h1>
  <p class="cv">CoinginAI 晨报是一份每日加密市场快讯精选。目的不是解读，而是让你一眼掌握 Web3 各板块的概况与市场变化——谁（ETF／机构／巨鲸／大所）有新动作、又有哪些新项目与新热点，再针对自己有兴趣的部分深入研究。</p>
  <h2 class="cv">固定分类</h2>
  <p class="cv">每期以固定 8 大分类呈现：可关注机会、总趋势、风险预警、巨鲸动向、行业、AI 相关、工具、观点。其中「可关注机会」与「风险预警」是读完当天新闻后的判断（由 AI 生成）；其余为快讯分类，每条「一行标题 + 原文链接」，点击即可前往出处。</p>
  <p class="cv">「行业」再细分：监管/政策、传统机构、稳定币/支付/RWA、交易所/钱包、安全、投融资、NFT & GameFi & SocialFi & DID & DAO & 内容创作、公链/L2、其他。</p>
  <h2 class="cv">赛道</h2>
  <p class="cv">「赛道」以 cn.root 风格「标签」赛道分组，呈现各赛道的热门与最新项目。分类/标签与中文简介来自 RootData；DeFi 赛道排行取自 DefiLlama（指标 TVL），非 DeFi 赛道（Layer1、AI、GameFi、迷因…）取自 CoinGecko（指标 市值）；「最新收录」依 DefiLlama 上架时间。点项目名可连往原站。</p>
  <p class="disc cv">本站内容仅供资讯参考，不构成任何投资建议。资料可能有误差或延迟，请以原始来源为准。CoinginAI 晨报沿用 CoinSummer《AI胡搞Crypto早报》的分类框架自制，与原作者无关。</p>
</div>"""
    page = site.shell('關於 · CoinginAI晨報', main, extra_css=css)
    open(os.path.join(ROOT, 'about.html'), 'w', encoding='utf-8').write(page)


def build_projects():
    """項目版:前端讀 data/sectors.json,RootData 風格列表(名稱·介紹·所屬生態·指標)。"""
    css = """
      :root{--pos:#18794e;--neg:#b3261e}
      @media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--pos:#5bc48b;--neg:#e98078}}
      :root[data-theme="dark"]{--pos:#5bc48b;--neg:#e98078}
      .wrap{max-width:860px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px)) calc(96px + env(safe-area-inset-bottom,0px))}
      .wrap h1{font-family:var(--serif);font-size:28px;margin:26px 0 3px}
      /* 左側目錄(寬螢幕顯示,置於置中內容左側空白)—— 比照今日晨報 */
      .toc{position:fixed;top:env(safe-area-inset-top,0px);left:0;height:calc(100vh - env(safe-area-inset-top,0px));
        width:calc((100vw - 884px)/2);min-width:150px;max-width:234px;display:none;flex-direction:column;
        gap:3px;z-index:8;box-sizing:border-box;overflow-y:auto;padding:92px 12px 24px max(16px,env(safe-area-inset-left,0px))}
      @media (min-width:1200px){.toc{display:flex}}
      .toc-label{font-family:var(--mono);font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--faint);padding:0 10px 7px}
      .toc a{display:flex;align-items:center;gap:9px;font-size:13.5px;color:var(--muted);text-decoration:none;
        padding:6px 10px;border-radius:8px;border-left:2px solid transparent;cursor:pointer;line-height:1.3}
      .toc a:hover{color:var(--fg);background:var(--surface)}
      .toc a.active{color:var(--accent);border-left-color:var(--accent);background:var(--surface);font-weight:600}
      .toc a .tn{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
      .toc a .tnum{font-family:var(--mono);font-size:10px;color:var(--faint)}
      .toc a.bkitem .car{font-family:var(--mono);font-size:12px;color:var(--faint);transition:transform .15s;margin-left:1px}
      .toc a.bkitem.open .car{transform:rotate(90deg);color:var(--accent)}
      .subtoc{display:none;flex-direction:column;gap:1px;margin:1px 0 6px}
      .subtoc.open{display:flex}
      .toc a.subitem{font-size:12.5px;color:var(--faint);padding:4px 10px 4px 28px;gap:6px}
      .toc a.subitem:hover{color:var(--fg)}
      .toc a.subitem.active{color:var(--accent);font-weight:600;border-left-color:var(--accent)}
      .bsep{color:var(--faint);font-family:var(--mono)}
      .asof{font-family:var(--mono);font-size:12px;color:var(--faint);margin:24px 0 2px}
      .intro{font-size:13px;color:var(--muted);margin:0 0 4px;max-width:62ch}
      .seg2{display:flex;gap:7px;margin:16px 0 2px}
      .seg2 button{font-family:var(--sans);font-size:13.5px;font-weight:600;color:var(--muted);
        background:var(--surface);border:1px solid var(--border);border-radius:9px;padding:7px 15px;cursor:pointer}
      .seg2 button.on{color:#fff;background:var(--accent);border-color:var(--accent)}
      .bucket{font-family:var(--serif);font-size:18px;font-weight:700;color:var(--fg);
        margin:26px 0 2px;padding-bottom:5px;border-bottom:2px solid var(--gold)}
      .bucket:first-child{margin-top:12px}
      .panel{background:var(--surface);border:1px solid var(--border);border-radius:12px;margin-top:12px;overflow:hidden}
      .phead{display:flex;align-items:center;gap:9px;padding:12px 15px;border-bottom:1px solid var(--border);flex-wrap:wrap}
      .phead .snm{font-family:var(--serif);font-size:16px;font-weight:700}
      .phead .sen{font-family:var(--mono);font-size:10px;color:var(--faint);text-transform:uppercase;letter-spacing:.04em}
      .phead .smeta{margin-left:auto;font-family:var(--mono);font-size:11.5px;color:var(--muted)}
      .phead .smeta b{color:var(--gold)}
      .colhead,.rrow{display:grid;grid-template-columns:24px minmax(0,1fr) 58px 92px;align-items:start;gap:10px}
      .colhead{padding:7px 15px;border-bottom:1px solid var(--border);align-items:center}
      .colhead span{font-family:var(--mono);font-size:9.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--faint)}
      .colhead .r{text-align:right}
      .rrow{padding:10px 15px;border-bottom:1px solid var(--border)}
      .rrow:last-child{border-bottom:none}
      .rank{font-family:var(--mono);font-size:12px;color:var(--faint);text-align:center;padding-top:2px}
      .nmwrap{min-width:0}
      .nm{display:flex;align-items:baseline;gap:6px;min-width:0}
      a.pname{font-weight:600;font-size:14px;color:var(--accent);text-decoration:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
      a.pname:hover{text-decoration:underline}
      .psym{font-family:var(--mono);font-size:10.5px;color:var(--faint);flex:none}
      .desc{color:var(--muted);font-size:12px;line-height:1.45;margin-top:2px;
        display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
      .eco-label{font-family:var(--mono);font-size:9px;color:var(--faint);margin:4px 6px 0 0;text-transform:uppercase}
      .chips{display:flex;gap:5px;flex-wrap:wrap;margin-top:4px;align-items:center}
      .chip{font-family:var(--mono);font-size:10px;color:var(--muted);background:var(--surface-2);
        border:1px solid var(--border);border-radius:5px;padding:0 6px;line-height:16px}
      .chip.cat{color:var(--gold);border-color:var(--border-strong)}
      .chip.eco{color:var(--accent);border-color:var(--border-strong)}
      .chip.hot{color:var(--neg);border-color:var(--border-strong)}
      .chip.fund{color:var(--gold);border-color:var(--border-strong);font-weight:600}
      .ntag{font-family:var(--mono);font-size:9px;color:var(--pos);border:1px solid var(--pos);
        border-radius:4px;padding:0 4px;line-height:15px}
      .chg{font-family:var(--mono);font-size:12px;font-variant-numeric:tabular-nums;text-align:right;padding-top:2px}
      .chg.up{color:var(--pos)} .chg.dn{color:var(--neg)} .chg.na{color:var(--faint)}
      .val{font-family:var(--mono);font-size:13px;font-weight:600;color:var(--gold);
        font-variant-numeric:tabular-nums;text-align:right;padding-top:1px}
      .when{font-family:var(--mono);font-size:11px;color:var(--faint);text-align:right;padding-top:2px}
      #newest .colhead,#newest .rrow{grid-template-columns:24px minmax(0,1fr) 74px 92px}
      @media (max-width:560px){
        .colhead .r.h24{display:none}
        .colhead,.rrow{grid-template-columns:22px minmax(0,1fr) 84px}
        .rrow .chg{display:none}
        #newest .colhead,#newest .rrow{grid-template-columns:22px minmax(0,1fr) 84px}
      }
      .empty{color:var(--faint);padding:24px 2px}
    """
    main = ('<nav class="toc" id="toc"></nav>'
            '<div class="wrap">'
            '<div class="asof" id="asof"></div>'
            '<div id="hot" class="empty cv">載入中…</div><div id="newest"></div>'
            '</div>')
    script = r"""
<script>
(function(){
  var CZH={"Bridge":"跨链桥","Identity & Reputation":"身份/声誉","AI Agents":"AI 代理","DEX Aggregator":"DEX 聚合","Liquidity Manager":"流动性管理","Yield":"收益","Dexs":"DEX","Launchpad":"启动板","Interface":"界面","Restaking":"再质押","CDP":"CDP 稳定币","Lending":"借贷","Liquid Staking":"流动性质押","Derivatives":"衍生品/永续","RWA":"真实资产","Yield Aggregator":"收益聚合","Privacy":"隐私","Farm":"流动性挖矿"};
  var esc=function(s){return String(s==null?'':s).replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c];});};
  var safe=function(u){u=String(u||'');return /^https?:\/\//i.test(u)?u.replace(/["'<>]/g,encodeURIComponent):'#';};
  function fv(v){v=+v||0;if(v>=1e9)return '$'+(v/1e9).toFixed(1)+'B';if(v>=1e6)return '$'+Math.round(v/1e6)+'M';if(v>=1e3)return '$'+(v/1e3).toFixed(1)+'K';return '$'+v;}
  function chg(c){if(c===null||c===undefined)return '<span class="chg na">—</span>';var up=c>=0;return '<span class="chg '+(up?'up':'dn')+'">'+(up?'▲':'▼')+' '+Math.abs(c).toFixed(1)+'%</span>';}
  function ago(ts){var s=Date.now()/1000-ts;var d=Math.floor(s/86400);if(d<=0){var h=Math.floor(s/3600);return h<=0?'剛剛':h+' 小時前';}return d+' 天前';}
  function sym(s){return (s&&s!=='-')?('<span class="psym">'+esc(s)+'</span>'):'';}
  function tagsHtml(r){
    var tg=(r.tags&&r.tags.length)?r.tags:(r.cat?[CZH[r.cat]||r.cat]:[]);
    var h='<div class="chips">';
    tg.forEach(function(t){h+='<span class="chip cat cv">#'+esc(t)+'</span>';});
    (r.chains||[]).forEach(function(c){h+='<span class="chip eco">'+esc(c)+'</span>';});
    if(r.rank)h+='<span class="chip">#'+r.rank+'</span>';
    if(r.rd_hot)h+='<span class="chip hot">🔥 '+Math.round(r.rd_hot)+'</span>';
    if(r.funding)h+='<span class="chip fund">💰 '+fv(r.funding)+'</span>';
    if(r.new)h+='<span class="ntag cv">新</span>';
    return h+'</div>';
  }
  function left(r){
    var d=r.desc?('<div class="desc cv">'+esc(r.desc)+'</div>'):'';
    return '<div class="nmwrap"><div class="nm">'+
      '<a class="pname" href="'+safe(r.url)+'" target="_blank" rel="noopener">'+esc(r.name)+'</a>'+sym(r.symbol)+'</div>'+
      d+tagsHtml(r)+'</div>';
  }
  var BICON={'基础设施':'🏗️','DeFi':'🪙','CeFi':'🏦','游戏':'🎮','社交娱乐':'💬','其它':'✨'};
  function panelHtml(v,k,sid){
    var meta=(v.total!=null)
      ? '<span class="cv">赛道 TVL</span> <b>'+fv(v.total)+'</b> · '+v.n+' <span class="cv">项目</span>'
      : '<span class="cv">市值榜</span> · CoinGecko';
    var h='<div class="panel" id="'+sid+'"><div class="phead"><span class="snm cv">'+esc(v.zh||k)+'</span>'+
      '<span class="sen">'+esc(v.en||k)+'</span><span class="smeta">'+meta+'</span></div>'+
      '<div class="colhead"><span></span><span class="cv">项目 · 介绍 · 标签 · 生态</span>'+
      '<span class="r h24">24H</span><span class="r cv">'+esc(v.metric||'TVL')+'</span></div>';
    v.rows.forEach(function(r,i){h+='<div class="rrow"><div class="rank">'+(i+1)+'</div>'+left(r)+chg(r.c1)+'<div class="val">'+fv(r.val)+'</div></div>';});
    return h+'</div>';
  }
  fetch('data/sectors.json',{cache:'no-store'}).then(function(r){return r.json();}).then(function(D){
    var a=document.getElementById('asof');if(a)a.textContent='更新時間:'+(D.asof||'');
    // 依大類分組;每個賽道(次級)可單獨篩選
    var byB={},bOrder=[],secMap={};
    (D.order||Object.keys(D.hot)).forEach(function(k){var v=D.hot[k];if(!v||!v.rows||!v.rows.length)return;
      var b=v.bucket||'其它';if(!byB[b]){byB[b]=[];bOrder.push(b);}
      var en=String(v.en||k);byB[b].push({v:v,k:k,en:en});secMap[en]={v:v,k:k,en:en,bucket:b};});
    var hotEl=document.getElementById('hot'),newEl=document.getElementById('newest');hotEl.className='';
    // 最新收录(固定內容,選到才顯示)
    var nh='<div class="bucket cv">🆕 最新收录</div>'+
      '<div class="panel"><div class="phead"><span class="snm cv">新项目</span>'+
      '<span class="sen">ALL · listedAt</span><span class="smeta">'+(D.newest||[]).length+' <span class="cv">笔</span> · DeFi</span></div>'+
      '<div class="colhead"><span></span><span class="cv">项目 · 标签 · 生态 · 介绍</span><span class="r cv">上架</span><span class="r">TVL</span></div>';
    (D.newest||[]).forEach(function(r,i){nh+='<div class="rrow"><div class="rank">'+(i+1)+'</div>'+left(r)+
      '<div class="when cv">'+ago(r.listedAt)+'</div><div class="val">'+fv(r.val)+'</div></div>';});
    nh+='</div>';newEl.innerHTML=nh;
    function panelOf(o){return panelHtml(o.v,o.k,'sec_'+o.en.replace(/[^A-Za-z0-9]/g,''));}
    function showBucket(b){var html='<div class="bucket cv">'+esc(b)+'</div>';
      byB[b].forEach(function(o){html+=panelOf(o);});hotEl.innerHTML=html;
      hotEl.hidden=false;newEl.hidden=true;window.scrollTo({top:0});if(window.__applyLang)window.__applyLang();}
    function showSector(en){var o=secMap[en];if(!o)return;
      var html='<div class="bucket cv">'+esc(o.bucket)+' <span class="bsep">›</span> '+esc(o.v.zh||en)+'</div>'+panelOf(o);
      hotEl.innerHTML=html;hotEl.hidden=false;newEl.hidden=true;window.scrollTo({top:0});if(window.__applyLang)window.__applyLang();}
    function showNewest(){hotEl.hidden=true;newEl.hidden=false;window.scrollTo({top:0});if(window.__applyLang)window.__applyLang();}
    // 左側目錄:大分類=展開/收合(不進內容);子分類=顯示單一賽道;最新收录=葉節點
    var toc=document.getElementById('toc');
    toc.innerHTML='<div class="toc-label cv">目录</div>'+bOrder.map(function(b){
      var cnt=byB[b].reduce(function(a,o){return a+o.v.rows.length;},0);
      var subs='<div class="subtoc">'+byB[b].map(function(o){
        return '<a class="subitem" data-sec="'+esc(o.en)+'"><span class="tn cv">'+esc(o.v.zh||o.en)+'</span><span class="tnum">'+o.v.rows.length+'</span></a>';
      }).join('')+'</div>';
      return '<a class="bkitem grp"><span>'+(BICON[b]||'•')+'</span><span class="tn cv">'+esc(b)+'</span><span class="tnum">'+cnt+'</span><span class="car">›</span></a>'+subs;
    }).join('')+'<a class="bkitem leaf" data-newest="1"><span>🆕</span><span class="tn cv">最新收录</span><span class="tnum">'+(D.newest||[]).length+'</span></a>';
    function clearActive(){toc.querySelectorAll('a').forEach(function(x){x.classList.remove('active');});}
    // 大分類:只展開/收合其子分類(不改內容);一次只展開一個(手風琴互斥)
    toc.querySelectorAll('a.bkitem.grp').forEach(function(a){a.onclick=function(){
      var st=a.nextElementSibling,willOpen=!st.classList.contains('open');
      toc.querySelectorAll('.subtoc').forEach(function(s){s.classList.remove('open');});
      toc.querySelectorAll('a.bkitem.grp').forEach(function(x){x.classList.remove('open');});
      if(willOpen){st.classList.add('open');a.classList.add('open');}};});
    // 最新收录(葉):顯示內容
    toc.querySelectorAll('a.bkitem.leaf').forEach(function(a){a.onclick=function(){clearActive();a.classList.add('active');showNewest();};});
    // 子分類:顯示單一賽道
    toc.querySelectorAll('a.subitem').forEach(function(a){a.onclick=function(){clearActive();a.classList.add('active');showSector(a.dataset.sec);};});
    // 預設:展開第一個大類,顯示其第一個子分類
    var firstGrp=toc.querySelector('a.bkitem.grp');
    if(firstGrp){var st=firstGrp.nextElementSibling;st.classList.add('open');firstGrp.classList.add('open');
      var firstSub=st.querySelector('a.subitem');
      if(firstSub){firstSub.classList.add('active');showSector(firstSub.dataset.sec);}}
    if(window.__applyLang)window.__applyLang();
  }).catch(function(e){document.getElementById('hot').textContent='載入失敗:'+e;});

})();
</script>"""
    page = site.shell('CoinginAI晨報 · 賽道', main + script, extra_css=css)
    open(os.path.join(ROOT, 'projects.html'), 'w', encoding='utf-8').write(page)


if __name__ == '__main__':
    recs = build_index_json()
    write_viewer()
    build_archive()
    build_about()
    build_projects()
    print(f'site built: {len(recs)} issues; viewer/archive/about/projects static')
