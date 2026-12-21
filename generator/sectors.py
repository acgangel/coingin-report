"""项目版:以 cn.root 风格「标签」赛道分组,产出 data/sectors.json。

赛道来源(皆免费、合规):
  - DeFi 标签  → DefiLlama,指标 = TVL(把 DefiLlama category 映射进 RootData 风格标签)
  - 非 DeFi 标签 → CoinGecko,指标 = 市值(Layer1/AI/GameFi/迷因/DePIN/NFT/支付/CEX…)
最新收录 → DefiLlama listedAt(免费的「新上架」来源;CoinGecko 新币端点需付费)。

供 projects.html 前端渲染(RootData 风格列表:名称·介绍·所属生态·标签·指标)。
"""
import os
import sys
import json
import time
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import defillama  # noqa: E402
import coingecko  # noqa: E402
import rootdata   # noqa: E402

TOP = 15           # 每赛道取前几名
NEWEST = 15        # 最新收录取几笔
RD_CACHE = os.path.join(ROOT, 'data', 'rootdata_cache.json')
RD_MAX_LOOKUPS = 160   # 单次 build 允许的新 get_item 次数上限(×2 credits)
RD_RESERVE = 100       # 预留 credits,绝不花到低于此(动态压低预算)

# 依 cn.root 标签体系:顶层大类(bucket)→ 标签。src: 'llama'(DefiLlama/TVL) | 'gecko'(CoinGecko/市值)
BUCKETS = ['基础设施', 'DeFi', 'CeFi', '游戏', '社交娱乐', '其它']
TAGS = [
    # ---- 基础设施 ----
    {'zh': 'Layer1', 'bucket': '基础设施', 'en': 'Layer1', 'src': 'gecko', 'cat': 'layer-1', 'tags': ['Layer1', '公链']},
    {'zh': 'Layer2', 'bucket': '基础设施', 'en': 'Layer2', 'src': 'gecko', 'cat': 'layer-2', 'tags': ['Layer2']},
    {'zh': 'DePIN', 'bucket': '基础设施', 'en': 'DePIN', 'src': 'gecko', 'cat': 'depin', 'tags': ['DePIN']},
    {'zh': '跨链桥', 'bucket': '基础设施', 'en': 'Bridge', 'src': 'llama', 'cats': ['Bridge', 'Canonical Bridge', 'Cross Chain Bridge'], 'tags': ['跨链桥']},
    # ---- DeFi(DefiLlama,TVL)----
    {'zh': '借贷', 'bucket': 'DeFi', 'en': 'Lending', 'src': 'llama', 'cats': ['Lending'], 'tags': ['DeFi', '借贷']},
    {'zh': 'DEX', 'bucket': 'DeFi', 'en': 'DEX', 'src': 'llama', 'cats': ['Dexs', 'DEX Aggregator'], 'tags': ['DeFi', 'DEX']},
    {'zh': '永续合约', 'bucket': 'DeFi', 'en': 'Perps', 'src': 'llama', 'cats': ['Derivatives', 'Options'], 'tags': ['DeFi', '永续合约']},
    {'zh': '流动性质押', 'bucket': 'DeFi', 'en': 'LSD', 'src': 'llama', 'cats': ['Liquid Staking', 'Staking Pool'], 'tags': ['DeFi', '流动性质押']},
    {'zh': '再质押', 'bucket': 'DeFi', 'en': 'Restaking', 'src': 'llama', 'cats': ['Restaking', 'Liquid Restaking'], 'tags': ['DeFi', '再质押']},
    {'zh': '收益聚合器', 'bucket': 'DeFi', 'en': 'Yield', 'src': 'llama', 'cats': ['Yield', 'Yield Aggregator', 'Farm'], 'tags': ['DeFi', '收益']},
    {'zh': '稳定币协议', 'bucket': 'DeFi', 'en': 'Stablecoin', 'src': 'llama', 'cats': ['CDP', 'Algo-Stables', 'Reserve Currency'], 'tags': ['DeFi', '稳定币']},
    {'zh': '预测市场', 'bucket': 'DeFi', 'en': 'Prediction', 'src': 'llama', 'cats': ['Prediction Market'], 'tags': ['预测市场']},
    # ---- CeFi ----
    {'zh': '交易所代币', 'bucket': 'CeFi', 'en': 'CEX', 'src': 'gecko', 'cat': 'centralized-exchange-token-cex', 'tags': ['CeFi', 'CEX']},
    {'zh': '支付', 'bucket': 'CeFi', 'en': 'Payments', 'src': 'gecko', 'cat': 'payment-solutions', 'tags': ['支付']},
    {'zh': 'RWA / 代币化资产', 'bucket': 'CeFi', 'en': 'RWA', 'src': 'llama', 'cats': ['RWA'], 'tags': ['RWA']},
    # ---- 游戏 ----
    {'zh': '游戏', 'bucket': '游戏', 'en': 'Gaming', 'src': 'gecko', 'cat': 'gaming', 'tags': ['GameFi']},
    # ---- 社交娱乐 ----
    {'zh': 'NFT', 'bucket': '社交娱乐', 'en': 'NFT', 'src': 'gecko', 'cat': 'non-fungible-tokens-nft', 'tags': ['NFT']},
    {'zh': '社交娱乐', 'bucket': '社交娱乐', 'en': 'SocialFi', 'src': 'gecko', 'cat': 'socialfi', 'tags': ['SocialFi']},
    # ---- 其它 ----
    {'zh': 'AI', 'bucket': '其它', 'en': 'AI', 'src': 'gecko', 'cat': 'artificial-intelligence', 'tags': ['AI']},
    {'zh': 'Meme', 'bucket': '其它', 'en': 'Meme', 'src': 'gecko', 'cat': 'meme-token', 'tags': ['Meme']},
]

# DefiLlama category → RootData 风格标签(供「最新收录」逐项目贴标签)
_CAT2TAGS = {}
for _t in TAGS:
    for _c in _t.get('cats', []):
        _CAT2TAGS[_c] = _t['tags']


def _llama_row(p, now, tags):
    chains = p.get('chains') or ([p.get('chain')] if p.get('chain') else [])
    la = p.get('listedAt')
    return {
        'name': p.get('name'),
        'symbol': (p.get('symbol') or '').upper(),
        'desc': (p.get('description') or '').strip()[:110],
        'val': round(p.get('tvl') or 0),
        'c1': round(p.get('change_1d'), 1) if p.get('change_1d') is not None else None,
        'chains': chains[:3],
        'tags': tags,
        'new': bool(la and (now - la) <= 7 * 86400),
        'url': f'https://defillama.com/protocol/{p.get("slug")}' if p.get('slug') else '#',
        'src': 'llama',
    }


def _gecko_row(m, tags):
    return {
        'name': m['name'],
        'symbol': m['symbol'],
        'desc': '',
        'val': m['mcap'],
        'c1': m['c1'],
        'chains': [],
        'rank': m['rank'],
        'tags': tags,
        'new': False,
        'url': f'https://www.coingecko.com/en/coins/{m["slug"]}' if m.get('slug') else '#',
        'src': 'gecko',
    }


def _newest_row(p, now):
    chains = p.get('chains') or ([p.get('chain')] if p.get('chain') else [])
    la = p.get('listedAt')
    cat = p.get('category') or '—'
    return {
        'name': p.get('name'),
        'symbol': (p.get('symbol') or '').upper(),
        'desc': (p.get('description') or '').strip()[:110],
        'val': round(p.get('tvl') or 0),
        'c1': round(p.get('change_1d'), 1) if p.get('change_1d') is not None else None,
        'cat': cat,
        'tags': _CAT2TAGS.get(cat, []),
        'chains': chains[:3],
        'listedAt': la,
        'new': bool(la and (now - la) <= 7 * 86400),
        'url': f'https://defillama.com/protocol/{p.get("slug")}' if p.get('slug') else '#',
        'src': 'llama',
    }


def _rd_cache_load():
    try:
        return json.load(open(RD_CACHE, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return {}


def _rd_cache_save(c):
    try:
        json.dump(c, open(RD_CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass


def _enrich(rows, cache, budget):
    """就地用 RootData 真实标签 + 中文一句话简介覆盖 rows(命中才覆盖)。
    cache:{name_lower: {tags,one_liner} | {miss:1}};budget:本次允许的新 get_item 次数。
    回传剩余 budget。ser_inv 免费、get_item 2 credits/次。"""
    if not rootdata.available():
        return budget
    did = 0
    for r in rows:
        key = (r.get('name') or '').strip().lower()
        if not key:
            continue
        if key not in cache:
            if budget <= 0:
                continue                      # 超预算 → 这次不查,保留原标签,下次再补
            try:
                e = rootdata.enrich(r['name'], r.get('symbol'))
            except Exception as ex:           # noqa: BLE001  单项失败不中断整批
                print(f'  [rootdata] enrich 失败 {r.get("name")}: {ex}')
                e = None
            cache[key] = e if e else {'miss': 1}
            if e:
                budget -= 1
            did += 1
            if did % 10 == 0:                 # 增量存档:避免崩溃浪费已花的 credits
                _rd_cache_save(cache)
        c = cache.get(key)
        if c and not c.get('miss'):
            if c.get('tags'):
                r['tags'] = c['tags']         # RootData 原生标签
            if c.get('one_liner'):
                r['desc'] = c['one_liner']     # 中文一句话简介
            if c.get('rd_hot_index') is not None:
                r['rd_hot'] = c['rd_hot_index']   # RD 热度
            if c.get('total_funding'):
                r['funding'] = c['total_funding']  # 累计融资(USD)
            r['rd'] = True
    return budget


def build(protocols=None):
    data = protocols if protocols is not None else defillama.fetch_protocols()
    now = time.time()
    bycat = {}
    for p in data:
        bycat.setdefault(p.get('category'), []).append(p)

    hot = {}
    order = []
    for t in TAGS:
        order.append(t['en'])
        if t['src'] == 'llama':
            ps = []
            for c in t['cats']:
                ps += bycat.get(c, [])
            ps.sort(key=lambda p: -(p.get('tvl') or 0))
            hot[t['en']] = {
                'zh': t['zh'], 'en': t['en'], 'bucket': t['bucket'], 'metric': 'TVL',
                'total': round(sum(p.get('tvl') or 0 for p in ps)), 'n': len(ps),
                'rows': [_llama_row(p, now, t['tags']) for p in ps[:TOP]],
            }
        else:
            ms = coingecko.markets(t['cat'], TOP)
            hot[t['en']] = {
                'zh': t['zh'], 'en': t['en'], 'bucket': t['bucket'], 'metric': '市值',
                'total': None, 'n': None,
                'rows': [_gecko_row(m, t['tags']) for m in ms],
            }
            print(f"  [gecko] {t['en']:<10} {len(ms)} rows")

    newest = sorted([p for p in data if p.get('listedAt')],
                    key=lambda p: -p['listedAt'])[:NEWEST]
    newest_rows = [_newest_row(p, now) for p in newest]

    # RootData enrichment:用真实标签 + 中文简介覆盖(有 key 才做;快取 + 预算上限)
    if rootdata.available():
        cache = _rd_cache_load()
        q0 = rootdata.quota() or {}
        avail = q0.get('credits') or 0
        # 动态预算:新查询次数不超过上限,且绝不花到低于 RD_RESERVE(每次 get_item 2 credits)
        budget = min(RD_MAX_LOOKUPS, max(0, (avail - RD_RESERVE) // 2))
        all_rows = [r for v in hot.values() for r in v['rows']] + newest_rows
        before = sum(1 for r in all_rows if (r.get('name') or '').strip().lower() in cache)
        used_budget = _enrich(all_rows, cache, budget)
        _rd_cache_save(cache)
        rd_n = sum(1 for r in all_rows if r.get('rd'))
        q = rootdata.quota() or {}
        print(f"  [rootdata] enriched={rd_n}/{len(all_rows)} rows · 已缓存={before} · 本次预算={budget} · "
              f"新查询={budget - used_budget} · 剩余credits={q.get('credits')} (保留≥{RD_RESERVE})")

    asof = datetime.datetime.utcfromtimestamp(now + 8 * 3600).strftime('%Y-%m-%d %H:%M（UTC+8）')
    out = {'asof': asof, 'order': order, 'buckets': BUCKETS, 'hot': hot,
           'newest': newest_rows,
           'rd': rootdata.available()}
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    with open(os.path.join(ROOT, 'data', 'sectors.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    n_gecko = sum(1 for t in TAGS if t['src'] == 'gecko')
    print(f'wrote data/sectors.json ({len(TAGS)} tags: {len(TAGS)-n_gecko} llama + {n_gecko} gecko, '
          f'{len(out["newest"])} newest, asof {asof})')
    return out


if __name__ == '__main__':
    build()
