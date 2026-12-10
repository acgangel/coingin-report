"""抓取 Odaily 星球日報的即時快訊(前端渲染,從列表頁 HTML 解析)。

回傳 [{id, title, url, ts}],title 為快訊標題(時間與「Odaily星球日报讯…」內文之間的文字)。
"""
import re, urllib.request, datetime

LIST_URL = 'https://www.odaily.news/zh-CN/newsflash'
_ITEM = re.compile(r'data-id="(\d+)"[^>]*data-bi-card="FLASH:\1".*?</a>', re.S)
_TS = re.compile(r'data-publish-timestamp="(\d+)"')
_TAG = re.compile(r'<[^>]+>')
_BODY_MARK = re.compile(r'(Odaily\s*星球日报讯|律动\s*BlockBeats|^据\s)')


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
        if not title or len(title) < 4:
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


if __name__ == '__main__':
    import json, sys
    html = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else fetch()
    items = parse(html)
    print(f'{len(items)} flashes')
    for it in items:
        t = datetime.datetime.fromtimestamp(it['ts'], datetime.timezone(datetime.timedelta(hours=8)))
        print(f"  {t.strftime('%m-%d %H:%M')}  {it['id']}  {it['title'][:56]}")
