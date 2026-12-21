"""CoinGecko 免费客户端:各赛道(category)市值榜。

非 DeFi 赛道(Layer1/Layer2/AI/GameFi/迷因/DePIN/NFT/SocialFi/支付/CEX…)的热门来源,
补 DefiLlama 不涵盖的部分。免费 keyless 即可;设 env COINGECKO_KEY(Demo key)可提高速率。
内建轻节流(每次 >= MIN_GAP 秒),避免 keyless 触发 429。
"""
import os
import json
import time
import urllib.parse
import urllib.request
import urllib.error

import envfile  # noqa: F401  (import 时自动载入 .env)

BASE = 'https://api.coingecko.com/api/v3'
MIN_GAP = 7.0          # keyless 速率保守:两次呼叫间隔秒数(无 key 时 ~10/分)
_last = [0.0]


def _key():
    return os.environ.get('COINGECKO_KEY', '').strip()


def _get(path, params):
    hdr = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
    k = _key()
    if k:
        hdr['x-cg-demo-api-key'] = k
    url = f'{BASE}{path}?{urllib.parse.urlencode(params)}'
    gap = time.time() - _last[0]
    if gap < MIN_GAP:
        time.sleep(MIN_GAP - gap)
    d = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=60) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(30)
                continue
            print(f'[coingecko] HTTP {e.code} on {path} {params.get("category", "")}')
            break
        except Exception as e:  # noqa: BLE001
            print(f'[coingecko] error on {path}: {e}')
            break
    _last[0] = time.time()
    return d


def markets(category, n=5, order='market_cap_desc'):
    """某赛道(category id)市值前 n 名。回传 list[{name,symbol,mcap,c1,rank,slug}]。"""
    d = _get('/coins/markets', {
        'vs_currency': 'usd', 'category': category, 'order': order,
        'per_page': n, 'page': 1, 'sparkline': 'false',
        'price_change_percentage': '24h',
    })
    if not isinstance(d, list):
        return []
    out = []
    for c in d[:n]:
        pc = c.get('price_change_percentage_24h')
        out.append({
            'name': c.get('name'),
            'symbol': (c.get('symbol') or '').upper(),
            'mcap': round(c.get('market_cap') or 0),
            'c1': round(pc, 1) if pc is not None else None,
            'rank': c.get('market_cap_rank'),
            'slug': c.get('id'),
        })
    return out


if __name__ == '__main__':
    for cat in ('layer-1', 'artificial-intelligence', 'meme-token'):
        print(cat, '->', [r['name'] for r in markets(cat, 3)])
