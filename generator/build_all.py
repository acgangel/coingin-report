"""一次重建多期 + 組站。DefiLlama 只抓一次重用。

用法:python generator/build_all.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build, defillama, build_site  # noqa: E402

ISSUES = [
    'https://substack.coinsummer.io/p/aicrypto-202573',
    'https://substack.coinsummer.io/p/aicrypto-2025710',
    'https://substack.coinsummer.io/p/aicrypto-2025721',
    'https://substack.coinsummer.io/p/aicrypto-2025722',
    'https://substack.coinsummer.io/p/aicrypto-2025724',
    'https://substack.coinsummer.io/p/aicrypto-2025725',
]

if __name__ == '__main__':
    print('fetching DefiLlama protocols once...')
    protocols = defillama.fetch_protocols()
    for url in ISSUES:
        try:
            r = build.build(url, protocols=protocols)
            print(f"  ok  {r['file']}  ({r['count']} 条)")
        except Exception as e:
            print(f"  FAIL {url}: {e}")
    recs = build_site._load()
    build_site.build_archive(recs)
    build_site.build_about()
    build_site.build_index(recs)
    print(f'done. {len(recs)} issues on site.')
