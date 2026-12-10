"""全自動產生當日 data JSON:Odaily 批量抓取 → Claude API 分类+洞察 → 组报。

用于每日排程。需要 ANTHROPIC_API_KEY(分类用,见 classify.py)。
产出 data/<date>.json 后,再跑 build_site.py 重建 index.json 即可。

用法:python generator/build_auto.py        # 抓当天最新,输出今天
"""
import os, sys, json, datetime
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import odaily, defillama, classify  # noqa: E402

ICON = {'可关注机会': '🎯', '总趋势': '🌏', '风险预警': '⚠️', 'DeFi': '🪙',
        '巨鲸动向': '🐳', '行业': '📊', 'AI相关': '🤖', '工具': '🛠️', '观点': '💡'}

IND_SUBS = ['监管/政策', '传统机构', '稳定币/支付/RWA', '交易所/钱包', '安全', '投融资',
            'NFT & GameFi & SocialFi & DID & DAO & 内容创作', '公链/L2', '其他']
WHALE_SUBS = ['机构、大额投资、鲸鱼行为', 'DeFi、NFT、On-chain活动', '交易所相关资金流动']


def _tw(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=8)))


def main(n=60):
    flashes = odaily.fetch_recent(n=n)
    if not flashes:
        raise SystemExit('no flashes fetched')
    by_id = {str(f['id']): f for f in flashes}
    result = classify.classify(flashes)
    cls = {str(k): v for k, v in result.get('classify', {}).items()}

    protocols = defillama.fetch_protocols()
    newp = defillama.new_projects(protocols)
    screen = defillama.screener(protocols)

    flat = defaultdict(list)
    grp = defaultdict(lambda: defaultdict(list))
    for f in flashes:
        c = cls.get(str(f['id']))
        if not c:
            continue
        cat, sub = c.get('cat'), (c.get('sub') or '')
        item = {'t': f['title'], 's': 'odaily', 'url': f['url']}
        if cat in ('巨鲸动向', '行业') and sub:
            grp[cat][sub].append(item)
        elif cat in flat or cat in ('总趋势', 'AI相关', '工具', '观点'):
            flat[cat].append(item)

    def insight(key):
        out = []
        for x in result.get(key, []):
            f = by_id.get(str(x.get('id')), {})
            out.append({'t': x.get('text', ''), 's': 'odaily', 'url': f.get('url', '#')})
        return [i for i in out if i['t']]

    def group(sub, cat):
        return {'sub': sub, 'type': 'news', 'items': grp[cat].get(sub, [])}

    def nonempty(gs):
        return [g for g in gs if g['items']]

    sections = [
        {'icon': ICON['可关注机会'], 'name': '可关注机会', 'items': insight('watch')},
        {'icon': ICON['总趋势'], 'name': '总趋势', 'items': flat.get('总趋势', [])},
        {'icon': ICON['风险预警'], 'name': '风险预警', 'items': insight('risk')},
        {'icon': ICON['DeFi'], 'name': 'DeFi', 'groups': [
            {'sub': '过去1天新项目', 'type': 'projects', 'items': newp},
            {'sub': '项目列表', 'type': 'screen', 'items': []},
        ]},
        {'icon': ICON['巨鲸动向'], 'name': '巨鲸动向',
         'groups': nonempty([group(s, '巨鲸动向') for s in WHALE_SUBS])},
        {'icon': ICON['行业'], 'name': '行业',
         'groups': nonempty([group(s, '行业') for s in IND_SUBS])},
        {'icon': ICON['AI相关'], 'name': 'AI相关', 'items': flat.get('AI相关', [])},
        {'icon': ICON['工具'], 'name': '工具', 'items': flat.get('工具', [])},
        {'icon': ICON['观点'], 'name': '观点', 'items': flat.get('观点', [])},
    ]

    urls = []
    for s in sections:
        groups = s.get('groups') or [{'type': 'news', 'items': s.get('items', [])}]
        for g in groups:
            if g.get('type') == 'screen':
                continue
            urls += [it.get('url', '#') for it in g['items']]

    newest = _tw(max(f['ts'] for f in flashes if f.get('ts')))
    date = newest.strftime('%Y-%m-%d')
    pub = newest.strftime('%Y/%m/%d %H:%M（UTC+8）')
    data = {'date': date, 'pub': pub, 'title': 'CoinginAI晨报',
            'sections': sections, 'urls': urls, 'screen': screen}

    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    with open(os.path.join(ROOT, 'data', f'{date}.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    total = sum(len(s['items']) if 'items' in s else sum(len(g['items']) for g in s['groups'])
                for s in sections)
    print(f'wrote data/{date}.json  ({total} items, {len(newp)} new projects, {len(screen)} screener rows)')
    return date


if __name__ == '__main__':
    main()
