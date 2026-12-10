"""產生今天(2026/12/10)的 CoinginAI 晨報:Odaily 即時快訊(人工歸類)+ DefiLlama。

說明:原報的新聞分類由作者 AI 完成;在尚未接上自動分類前,今日版的 8 大類歸屬以
下方 CLS(快訊 id → 類別)人工對應。標題與連結皆取自 Odaily 即時抓取。
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, 'template.html')
sys.path.insert(0, HERE)
import odaily, defillama, parse_issue, sitegen as site  # noqa: E402

DATE = '2026-12-10'

# 今日快訊人工歸類(id 來自 Odaily 即時抓取)
CLS = {
    'macro':       [545216, 545215, 545208, 545205, 545217],
    'whale_inst':  [545224, 545222, 545214],
    'whale_chain': [545212],
    'whale_cex':   [545225, 545223],
    'ind_exch':    [545211, 545204],
    'ind_reg':     [545207],
    'tools':       [545206],
    'views':       [545219],
}


def news(flashes, ids):
    out = []
    for i in ids:
        f = flashes.get(str(i))
        if f:
            out.append({'t': f['title'], 's': 'odaily', 'url': f['url']})
    return out


def main():
    flashes = {f['id']: f for f in odaily.parse(odaily.fetch())}
    protocols = defillama.fetch_protocols()
    newp = defillama.new_projects(protocols)
    screen = defillama.screener(protocols)
    icon = dict(parse_issue.CATS)

    sections = [
        {'icon': icon['可关注机会'], 'name': '可关注机会', 'items': []},
        {'icon': icon['DeFi'], 'name': 'DeFi', 'groups': [
            {'sub': '过去1天新项目', 'type': 'projects', 'items': newp},
            {'sub': '项目列表', 'type': 'screen', 'items': []},
        ]},
        {'icon': icon['Macro'], 'name': 'Macro', 'items': news(flashes, CLS['macro'])},
        {'icon': icon['巨鲸动向'], 'name': '巨鲸动向', 'groups': [
            {'sub': '机构、大额投资、鲸鱼行为', 'type': 'news', 'items': news(flashes, CLS['whale_inst'])},
            {'sub': 'DeFi、NFT、On-chain活动', 'type': 'news', 'items': news(flashes, CLS['whale_chain'])},
            {'sub': '交易所相关资金流动', 'type': 'news', 'items': news(flashes, CLS['whale_cex'])},
        ]},
        {'icon': icon['行业'], 'name': '行业', 'groups': [
            {'sub': '交易所/钱包', 'type': 'news', 'items': news(flashes, CLS['ind_exch'])},
            {'sub': '监管', 'type': 'news', 'items': news(flashes, CLS['ind_reg'])},
        ]},
        {'icon': icon['AI相关'], 'name': 'AI相关', 'items': []},
        {'icon': icon['工具'], 'name': '工具', 'items': news(flashes, CLS['tools'])},
        {'icon': icon['观点'], 'name': '观点', 'items': news(flashes, CLS['views'])},
    ]

    urls, headline = [], ''
    for s in sections:
        groups = s.get('groups') or [{'type': 'news', 'items': s.get('items', [])}]
        for g in groups:
            if g.get('type') == 'screen':
                continue
            for it in g['items']:
                urls.append(it.get('url', '#'))
                if not headline:
                    headline = it.get('t') or it.get('pn') or ''

    ts = max((f['ts'] for f in flashes.values()), default=0)
    pub = (datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=8)))
           .strftime('%Y/%m/%d %H:%M（UTC+8）') if ts else '2026/12/10')
    meta = {'title': 'CoinginAI晨报', 'pub': '发布时间：' + pub}

    tpl = open(TEMPLATE, encoding='utf-8').read()
    out = (tpl.replace('__REPORT__', json.dumps(sections, ensure_ascii=False))
              .replace('__URLS__', json.dumps(urls, ensure_ascii=False))
              .replace('__SCREEN__', json.dumps(screen, ensure_ascii=False))
              .replace('__META__', json.dumps(meta, ensure_ascii=False))
              .replace('__NAV__', site.NAV))
    open(os.path.join(ROOT, f'report-{DATE}.html'), 'w', encoding='utf-8').write(out)

    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    total = sum(len(s['items']) if 'items' in s else sum(len(g['items']) for g in s['groups'])
                for s in sections)
    json.dump({'date': DATE, 'pub': pub, 'headline': headline, 'count': total,
               'file': f'report-{DATE}.html'},
              open(os.path.join(ROOT, 'data', f'{DATE}.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'built report-{DATE}.html  ({total} items, {len(newp)} new projects, {len(screen)} screener rows)')


if __name__ == '__main__':
    main()
