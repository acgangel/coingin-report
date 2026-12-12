"""DefiLlama 項目列表 screener。

對應原報「项目列表:TVL > 5m &（7天新增 | 24h TVL变化 > 10%）」。
欄位與原報 Datawrapper 表一致:名称 | 链 | 24h增长率% | 7天增长率% | 7天增长量(m) | 当前TVL(m)。
"""
import json, time, urllib.request

URL = 'https://api.llama.fi/protocols'


def fetch_protocols(timeout=90):
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def new_projects(protocols=None, hours=24, limit=10):
    """过去 N 小时新上线的协议(过去1天新项目)。"""
    data = protocols if protocols is not None else fetch_protocols()
    now = time.time()
    rows = []
    for p in data:
        la = p.get('listedAt')
        if not la or (now - la) > hours * 3600:
            continue
        tvl = p.get('tvl') or 0
        slug = p.get('slug')
        url = f'https://defillama.com/protocol/{slug}' if slug else (p.get('url') or '#')
        rows.append({'pn': p.get('name', '?'), 'pc': p.get('category', '?'),
                     'chain': p.get('chain') or (p.get('chains') or ['—'])[0],
                     'num': f'{round(tvl / 10000)}万', 'url': url, '_la': la})
    rows.sort(key=lambda r: r['_la'], reverse=True)
    for r in rows:
        r.pop('_la', None)
    return rows[:limit]


def screener(protocols=None, limit=12):
    data = protocols if protocols is not None else fetch_protocols()
    now = time.time(); week = 7 * 86400
    rows = []
    for p in data:
        tvl = p.get('tvl') or 0
        if tvl <= 5_000_000:
            continue
        new7 = bool(p.get('listedAt') and (now - p['listedAt']) <= week)
        c1 = p.get('change_1d')
        if not (new7 or (c1 is not None and abs(c1) > 10)):
            continue
        c7 = p.get('change_7d')
        d7 = (tvl - tvl / (1 + c7 / 100)) / 1e6 if (c7 is not None and (1 + c7 / 100) > 0) else 0.0
        slug = p.get('slug')
        rows.append({
            'n': p.get('name', '?'),
            'ch': p.get('chain') or (p.get('chains') or ['—'])[0],
            'c1': round(c1) if c1 is not None else None,
            'c7': round(c7) if c7 is not None else None,
            'd7': round(d7),
            'tvl': round(tvl / 1e6),
            'new': new7,
            'url': f'https://defillama.com/protocol/{slug}' if slug else '#',
        })
    rows.sort(key=lambda r: (r['c1'] if r['c1'] is not None else -999), reverse=True)
    return rows[:limit]
