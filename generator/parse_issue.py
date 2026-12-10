"""把一期 CoinSummer《AI胡搞Crypto早报》的原始 HTML 解析成結構化資料。

輸出 {sections, urls, headline}:
  sections: 與前端 template 的 REPORT 同形狀(section 具 groups 或 items 擇一)
  urls:     依前端 render 走訪順序排列的原文連結(新項目 + 新聞,略過项目列表)
  headline: 第一條有文字的標題,供歷史列表當摘要
分類標題在 Substack 以 <h2 class="header-anchor-post"> 呈現、子分類以 <h3>。
"""
import re

CATS = [('可关注机会', '🎯'), ('DeFi', '🪙'), ('Macro', '🌏'), ('巨鲸动向', '🐳'),
        ('行业', '📊'), ('AI相关', '🤖'), ('工具', '🛠️'), ('观点', '💡')]
_TAG = re.compile(r'<[^>]+>')
_PROJ = re.compile(r'^(.*?)\s*---\s*(.*?)\s*\(([^,]+),\s*([^)]+)\)\s*$')
_TOKEN = re.compile(r'<h2[^>]*>(.*?)</h2>|<h3[^>]*>(.*?)</h3>|<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)


def _clean(s):
    return re.sub(r'\s+', ' ', _TAG.sub('', s)).strip()


def _src(u):
    if 'odaily' in u: return 'odaily'
    if 'chainfeeds' in u: return 'chain'
    if 'theblockbeats' in u: return 'beats'
    return 'site'


def _cat(text):
    for name, icon in CATS:
        if name in text:
            return name, icon
    return None, None


def _subtype(sub):
    if '过去1天新项目' in sub: return 'projects'
    if '项目列表' in sub: return 'screen'
    return 'news'


def parse(html):
    m = re.search(r'<h2[^>]*header-anchor', html)
    start = m.start() if m else 0
    end = html.find('Ready for more')
    region = html[start: end if end != -1 else len(html)]

    sections, urls = [], []
    sec = grp = None
    for t in _TOKEN.finditer(region):
        h2, h3, href, atext = t.groups()
        if h2 is not None:
            name, icon = _cat(_clean(h2))
            sec = None if name is None else {'icon': icon, 'name': name, 'groups': [], 'items': []}
            if sec is not None:
                sections.append(sec)
            grp = None
        elif h3 is not None:
            if sec is None:
                continue
            sub = re.sub(r'^[a-zA-Z]\.\s*', '', _clean(h3))
            grp = {'sub': sub, 'type': _subtype(sub), 'items': []}
            sec['groups'].append(grp)
        elif href is not None:
            if sec is None or not href.startswith('http'):
                continue
            if 'datawrapper' in href or 'dwcdn' in href:
                continue  # 项目列表 Datawrapper 的「Get the data」連結,略過
            text = _clean(atext)
            if not text:
                continue
            gtype = grp['type'] if grp else 'news'
            if gtype == 'screen':
                # 项目列表(Datawrapper)由 DefiLlama 填;其後緊接的真實新聞歸入「相关项目」
                grp = {'sub': '相关项目', 'type': 'news', 'items': []}
                sec['groups'].append(grp)
                gtype = 'news'
            target = grp['items'] if grp else sec['items']
            if gtype == 'projects':
                mm = _PROJ.match(text)
                if mm:
                    target.append({'pn': mm.group(1), 'pc': mm.group(2),
                                   'chain': mm.group(3).strip(), 'num': mm.group(4).strip()})
                else:
                    target.append({'pn': text, 'pc': '', 'chain': '', 'num': ''})
            else:
                target.append({'t': text, 's': _src(href)})
            urls.append(href)

    for s in sections:
        if s['groups']:
            del s['items']
        else:
            del s['groups']

    headline = ''
    for s in sections:
        pool = s.get('items') or [it for g in s.get('groups', []) for it in g['items']]
        for it in pool:
            headline = it.get('t') or it.get('pn') or ''
            if headline:
                break
        if headline:
            break
    return {'sections': sections, 'urls': urls, 'headline': headline}


if __name__ == '__main__':
    import sys, json
    data = parse(open(sys.argv[1], encoding='utf-8').read())
    print('sections:', len(data['sections']), '| urls:', len(data['urls']))
    for s in data['sections']:
        n = len(s['items']) if 'items' in s else sum(len(g['items']) for g in s['groups'])
        print(f"  {s['icon']} {s['name']}: {n}")
    print('headline:', data['headline'])
