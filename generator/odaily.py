"""抓取 Odaily 星球日報的即時快訊(前端渲染,從列表頁 HTML 解析)。

回傳 [{id, title, url, ts}],title 為快訊標題(時間與「Odaily星球日报讯…」內文之間的文字)。
"""
import re, urllib.request, datetime

LIST_URL = 'https://www.odaily.news/zh-CN/newsflash'
_ITEM = re.compile(r'data-id="(\d+)"[^>]*data-bi-card="FLASH:\1".*?</a>', re.S)
_TS = re.compile(r'data-publish-timestamp="(\d+)"')
_TAG = re.compile(r'<[^>]+>')
_BODY_MARK = re.compile(r'(Odaily\s*星球日报讯|律动\s*BlockBeats|^据\s)')
# Odaily 自家彙整稿(非单则新闻),过滤掉:星球早讯/晚讯/午讯/日报…
_DIGEST = re.compile(r'^\s*星球(早|晚|午|日)[讯訊报報]')


def fetch(timeout=50):
    req = urllib.request.Request(LIST_URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def parse(html):
    items = []
    # 以 newsflash-item 切塊,較穩
    for chunk in html.split('newsflash-item')[1:]:
        mid = re.search(r'data-id="(\d+)"', chunk)
        if not mid:
            continue
        fid = mid.group(1)
        mts = _TS.search(chunk[:200]) or _TS.search(chunk)
        ts = int(mts.group(1)) // 1000 if mts else 0
        # 取這塊到下一個 </a> 的文字
        head = chunk[:4000]
        text = _TAG.sub(' ', head)
        text = re.sub(r'\s+', ' ', text).strip()
        # 去掉開頭的 data-* 與時間 HH:MM
        text = re.sub(r'^.*?\b(\d{1,2}:\d{2})\s*', '', text, count=1)
        # 標題 = 到內文標記之前
        m = _BODY_MARK.search(text)
        title = (text[:m.start()] if m else text[:80]).strip(' ，,。')
        if not title or len(title) < 4 or _DIGEST.match(title):
            continue
        items.append({'id': fid, 'title': title,
                      'url': f'https://www.odaily.news/newsflash/{fid}', 'ts': ts})
    # 去重、依時間新到舊
    seen, out = set(), []
    for it in items:
        if it['id'] in seen:
            continue
        seen.add(it['id'])
        out.append(it)
    out.sort(key=lambda x: x['ts'], reverse=True)
    return out


_OG = re.compile(r'property="og:title" content="([^"]+)"')
_PUB = re.compile(r'property="article:published_time" content="([^"]+)"')
_CANON = re.compile(r'rel="canonical" href="([^"]+)"')


def _clean_title(t):
    t = re.sub(r'\s*-\s*Odaily.*$', '', t.strip())
    t = re.sub(r'(?<=[一-鿿])\s+(?=[0-9A-Za-z%（(])', '', t)
    t = re.sub(r'(?<=[0-9A-Za-z%）)])\s+(?=[一-鿿])', '', t)
    t = re.sub(r'\s*([：、，。！？；（）《》“”])\s*', r'\1', t)
    return re.sub(r'\s{2,}', ' ', t).strip()


def fetch_detail(fid, timeout=15):
    url = f'https://www.odaily.news/zh-CN/newsflash/{fid}'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            h = r.read().decode('utf-8', 'replace')
    except Exception:
        return None
    og = _OG.search(h)
    if not og:
        return None
    can = _CANON.search(h)
    if can and 'newsflash' not in can.group(1):
        return None  # 不是快訊(可能是文章)
    ts = 0
    pm = _PUB.search(h)
    if pm:
        try:
            ts = int(datetime.datetime.fromisoformat(pm.group(1).replace('Z', '+00:00')).timestamp())
        except Exception:
            ts = 0
    _t = _clean_title(og.group(1))
    if _DIGEST.match(_t):
        return None  # 星球早讯/晚讯 等彙整稿,略过
    return {'id': str(fid), 'title': _t,
            'url': f'https://www.odaily.news/newsflash/{fid}', 'ts': ts}


def fetch_recent(n=60, hours=24, max_scan=150):
    """從最新快訊 id 往回逐條抓詳情頁,取最近 n 則(或 hours 小時內)。"""
    base = parse(fetch())
    if not base:
        return []
    latest = int(base[0]['id'])
    now = datetime.datetime.now().timestamp()
    out = []
    for fid in range(latest, latest - max_scan, -1):
        d = fetch_detail(fid)
        if not d:
            continue
        if d['ts'] and (now - d['ts']) > hours * 3600:
            break
        out.append(d)
        if len(out) >= n:
            break
    return out


if __name__ == '__main__':
    import json, sys
    if len(sys.argv) > 1 and sys.argv[1] == 'recent':
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
        items = fetch_recent(n=n)
        json.dump(items, open('recent_flashes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{len(items)} flashes -> recent_flashes.json')
        for it in items:
            t = datetime.datetime.fromtimestamp(it['ts'], datetime.timezone(datetime.timedelta(hours=8)))
            print(f"  {it['id']} {t.strftime('%m-%d %H:%M')}  {it['title'][:56]}")
    else:
        html = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else fetch()
        for it in parse(html):
            print(f"  {it['id']}  {it['title'][:56]}")
