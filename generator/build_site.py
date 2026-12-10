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
        if os.path.basename(p) == 'index.json':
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
      .mon{font-family:var(--mono);font-size:12px;letter-spacing:.08em;color:var(--accent);
        text-transform:uppercase;margin:26px 0 2px}
      a.issue{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:nowrap;
        text-decoration:none;color:inherit;padding:16px 0;border-bottom:1px solid var(--border)}
      a.issue:hover .it-title{color:var(--accent)}
      .it-title{font-family:var(--serif);font-weight:700;font-size:19px;line-height:1.3;min-width:0}
      .it-meta{font-family:var(--mono);font-size:11px;letter-spacing:.03em;color:var(--faint);white-space:nowrap;flex:none}
      .empty{color:var(--faint);padding:24px 0}
    """
    main = '<div class="wrap"><h1 class="cv">历史晨报</h1><div id="archlist" class="empty">載入中…</div></div>'
    script = """
<script>
(function(){
  fetch('data/index.json',{cache:'no-store'}).then(function(r){return r.json();}).then(function(list){
    if(!list.length){document.getElementById('archlist').textContent='尚無晨報';return;}
    var byMon={},order=[];
    list.forEach(function(it){
      var y=it.date.slice(0,4),m=parseInt(it.date.slice(5,7),10),label=y+'年'+m+'月';
      if(!byMon[label]){byMon[label]=[];order.push(label);}
      byMon[label].push(it);
    });
    var html='';
    order.forEach(function(label){
      html+='<div class="mon cv">'+label+'</div>';
      byMon[label].forEach(function(it){
        var p=it.date.split('-'),y=p[0],m=parseInt(p[1],10),d=parseInt(p[2],10);
        var title='「CoinginAI晨报」'+y+'/'+m+'/'+d;
        var tm=(it.pub||'').split(' ').slice(1).join(' ');
        var meta=(tm?tm+' · ':'')+it.count+' 条';
        html+='<a class="issue" href="report.html?d='+it.date+'">'+
              '<span class="it-title cv">'+title+'</span>'+
              '<span class="it-meta cv">'+meta+'</span></a>';
      });
    });
    var el=document.getElementById('archlist');el.className='';el.innerHTML=html;
    if(window.__applyLang)window.__applyLang();
  }).catch(function(e){document.getElementById('archlist').textContent='載入失敗:'+e;});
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
  <p class="cv">每期以固定 9 大分类呈现：可关注机会、总趋势、风险预警、DeFi、巨鲸动向、行业、AI 相关、工具、观点。其中「可关注机会」与「风险预警」是读完当天新闻后的判断（由 AI 生成）；其余为快讯分类，每条「一行标题 + 原文链接」，点击即可前往出处。</p>
  <p class="cv">「行业」再细分：监管/政策、传统机构、稳定币/支付/RWA、交易所/钱包、安全、投融资、NFT & GameFi & SocialFi & DID & DAO & 内容创作、公链/L2、其他。</p>
  <h2 class="cv">资料来源</h2>
  <p class="cv">快讯与观点彙整自中文加密媒体（Odaily 为主，ChainFeeds、BlockBeats 补充）；项目列表取自 DefiLlama，依「TVL 大于 500 万美元，且近 7 天新增或 24h TVL 变化大于 10%」筛选。</p>
  <p class="disc cv">本站内容仅供资讯参考，不构成任何投资建议。资料可能有误差或延迟，请以原始来源为准。CoinginAI 晨报沿用 CoinSummer《AI胡搞Crypto早报》的分类框架自制，与原作者无关。</p>
</div>"""
    page = site.shell('關於 · CoinginAI晨報', main, extra_css=css)
    open(os.path.join(ROOT, 'about.html'), 'w', encoding='utf-8').write(page)


if __name__ == '__main__':
    recs = build_index_json()
    write_viewer()
    build_archive()
    build_about()
    print(f'site built: {len(recs)} issues in index.json; viewer/archive/about static')
