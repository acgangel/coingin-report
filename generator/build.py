"""產生單一期晨報:原期 URL/檔案 → report-<date>.html + data/<date>.json。

用法:
  python generator/build.py https://substack.coinsummer.io/p/aicrypto-2025710
  python generator/build.py path/to/saved.html
"""
import json, re, os, sys, datetime, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, 'template.html')
sys.path.insert(0, HERE)
import parse_issue, defillama, sitegen as site  # noqa: E402


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def _count(sections):
    return sum(len(s['items']) if 'items' in s
               else sum(len(g['items']) for g in s['groups']) for s in sections)


def build(src, protocols=None):
    html = fetch(src) if src.startswith('http') else open(src, encoding='utf-8').read()

    m = re.search(r'"post_date":"([^"]+)"', html)
    dt = datetime.datetime.fromisoformat(m.group(1).replace('Z', '+00:00')) if m else None
    tw = dt.astimezone(datetime.timezone(datetime.timedelta(hours=8))) if dt else None
    date = tw.strftime('%Y-%m-%d') if tw else 'unknown'
    pub = tw.strftime('%Y/%m/%d %H:%M（UTC+8）') if tw else ''

    parsed = parse_issue.parse(html)
    screen = defillama.screener(protocols)
    meta = {'title': 'CoinginAI晨报', 'pub': '发布时间：' + pub}

    tpl = open(TEMPLATE, encoding='utf-8').read()
    out = (tpl.replace('__REPORT__', json.dumps(parsed['sections'], ensure_ascii=False))
              .replace('__URLS__', json.dumps(parsed['urls'], ensure_ascii=False))
              .replace('__SCREEN__', json.dumps(screen, ensure_ascii=False))
              .replace('__META__', json.dumps(meta, ensure_ascii=False))
              .replace('__NAV__', site.NAV))
    with open(os.path.join(ROOT, f'report-{date}.html'), 'w', encoding='utf-8') as f:
        f.write(out)

    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    total = _count(parsed['sections'])
    rec = {'date': date, 'pub': pub, 'headline': parsed['headline'],
           'count': total, 'file': f'report-{date}.html'}
    with open(os.path.join(ROOT, 'data', f'{date}.json'), 'w', encoding='utf-8') as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    return rec


if __name__ == '__main__':
    r = build(sys.argv[1])
    print(f"built {r['file']}  ({r['count']} 条, {r['pub']})")
