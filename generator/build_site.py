"""由 data/*.json 組出站台頁:archive.html(歷史晨報)、index.html(今日=最新)、about.html(關於)。"""
import json, os, sys, glob, shutil, datetime, html as _html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sitegen as site  # noqa: E402

OPENCC = '<script src="https://cdn.jsdelivr.net/npm/opencc-js@1.0.5/dist/umd/full.js"></script>'


def _load():
    recs = []
    for p in glob.glob(os.path.join(ROOT, 'data', '*.json')):
        recs.append(json.load(open(p, encoding='utf-8')))
    recs.sort(key=lambda r: r['date'], reverse=True)
    return recs


def _esc(s):
    return _html.escape(s or '')


def build_archive(recs):
    css = """
      .wrap{max-width:720px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px))}
      .arch-top{display:flex;align-items:baseline;gap:14px;margin:30px 0 6px}
      .arch-top h1{font-family:var(--serif);font-size:30px;margin:0}
      .seg{display:inline-flex;border:1px solid var(--border-strong);border-radius:999px;overflow:hidden}
      .seg button{font-family:var(--mono);font-size:12px;color:var(--muted);background:var(--surface);
        border:none;padding:4px 11px;cursor:pointer}
      .seg button.on{background:var(--accent);color:#fff}
      .mon{font-family:var(--mono);font-size:12px;letter-spacing:.08em;color:var(--accent);
        text-transform:uppercase;margin:26px 0 2px}
      a.issue{display:flex;justify-content:space-between;align-items:baseline;gap:16px;flex-wrap:wrap;
        text-decoration:none;color:inherit;padding:16px 0;border-bottom:1px solid var(--border)}
      a.issue:hover .it-title{color:var(--accent)}
      .it-title{font-family:var(--serif);font-weight:700;font-size:20px;line-height:1.3}
      .it-meta{font-family:var(--mono);font-size:11.5px;letter-spacing:.04em;color:var(--faint);white-space:nowrap}
    """
    rows = []
    cur_mon = None
    for r in recs:
        d = datetime.date.fromisoformat(r['date'])
        mon = f'{d.year}年{d.month}月'
        if mon != cur_mon:
            rows.append(f'<div class="mon cv">{mon}</div>')
            cur_mon = mon
        title = f'「CoinginAI晨报」{d.year}/{d.month}/{d.day}'
        meta = d.strftime('%b %d, %Y').upper() + f' · COINGINAI · {r["count"]} 条'
        rows.append(
            f'<a class="issue" href="{_esc(r["file"])}">'
            f'<span class="it-title cv">{_esc(title)}</span>'
            f'<span class="it-meta cv">{_esc(meta)}</span></a>')

    main = (f'<div class="wrap"><div class="arch-top"><h1 class="cv">历史晨报</h1></div>'
            f'{"".join(rows)}</div>')
    page = site.shell('CoinginAI晨報 · 歷史', main, extra_css=css)
    open(os.path.join(ROOT, 'archive.html'), 'w', encoding='utf-8').write(page)


def build_about():
    css = """
      .wrap{max-width:680px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px))}
      .wrap h1{font-family:var(--serif);font-size:32px;margin:34px 0 6px}
      .wrap h2{font-family:var(--serif);font-size:19px;margin:28px 0 8px}
      .wrap p{color:var(--muted);margin:0 0 12px}
      .wrap ul{color:var(--muted);padding-left:20px;margin:0 0 12px}
      .wrap li{margin:3px 0}
      .wrap b{color:var(--fg)}
      .disc{font-size:12.5px;color:var(--faint);border-top:1px solid var(--border);margin-top:28px;padding-top:14px}
    """
    main = """
<div class="wrap">
  <h1 class="cv">关于 CoinginAI 晨报</h1>
  <p class="cv">CoinginAI 晨报是一份每日加密市场快讯精选。目的不是解读，而是让你一眼掌握 Web3 各板块的概况与市场变化——谁（ETF／机构／巨鲸／大所）有新动作、又有哪些新项目与新热点，再针对自己有兴趣的部分深入研究。</p>

  <h2 class="cv">固定分类</h2>
  <p class="cv">每期以固定 8 大分类呈现：可关注机会、DeFi、Macro、巨鲸动向、行业、AI 相关、工具、观点。每条为「一行标题 + 原文链接」，点击即可前往出处。</p>

  <h2 class="cv">资料来源</h2>
  <p class="cv">快讯与观点彙整自中文加密媒体（Odaily 为主，ChainFeeds、BlockBeats 补充）；项目列表取自 DefiLlama，依「TVL 大于 500 万美元，且近 7 天新增或 24h TVL 变化大于 10%」筛选。</p>

  <h2 class="cv">更新时间</h2>
  <p class="cv">每个交易日早上（约台湾时间 09:30）更新当日晨报。繁／简与深／浅色可自由切换。</p>

  <p class="disc cv">本站内容仅供资讯参考，不构成任何投资建议。资料可能有误差或延迟，请以原始来源为准。CoinginAI 晨报沿用 CoinSummer《AI胡搞Crypto早报》的分类框架自制，与原作者无关。</p>
</div>"""
    page = site.shell('關於 · CoinginAI晨報', main, extra_css=css)
    open(os.path.join(ROOT, 'about.html'), 'w', encoding='utf-8').write(page)


def build_index(recs):
    if not recs:
        return
    latest = recs[0]['file']
    shutil.copyfile(os.path.join(ROOT, latest), os.path.join(ROOT, 'index.html'))


if __name__ == '__main__':
    recs = _load()
    build_archive(recs)
    build_about()
    build_index(recs)
    print(f'site built: {len(recs)} issues -> archive.html, about.html, index.html')
