"""RootData open API client —— enrichment(补 RootData 真实标签 + 中文简介 + 融资)。

金钥:环境变数 ROOTDATA_APIKEY(本机可写在 .env,见 envfile)。**未设时所有函式回传空/None。**

Basic 免费层(1000 credits/月)可用:
  - ser_inv        关键字搜寻,0 credits
  - get_item       项目详情(tags / one_liner / total_funding / rd_score…),2 credits/次
  - quotacredits   查额度,免费
Plus/Pro 才可用:get_fac(融资轮次)、hot_index/top300(热度/成长榜)、id_map…

通用:POST https://api.rootdata.com/open/<name>,header apikey/language/Content-Type;
回应 {"data":..,"result":200};速率 ~100 次/分。
"""
import os
import re
import json
import time
import urllib.request
import urllib.error

import envfile  # noqa: F401  (import 时自动载入 .env)

BASE = 'https://api.rootdata.com'
_MIN_GAP = 0.7           # 速率 ~100/分;两次呼叫间隔,避免 410 高频
_last = [0.0]


def _key():
    return os.environ.get('ROOTDATA_APIKEY', '').strip()


def available():
    return bool(_key())


def _post(path, body, timeout=30):
    key = _key()
    if not key:
        return None
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode('utf-8'),
        headers={'apikey': key, 'language': 'cn', 'Content-Type': 'application/json'},
        method='POST')
    gap = time.time() - _last[0]
    if gap < _MIN_GAP:
        time.sleep(_MIN_GAP - gap)
    _last[0] = time.time() + _MIN_GAP
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        print(f'[rootdata] HTTP {e.code} on {path}')
        return None
    except Exception as e:  # noqa: BLE001
        print(f'[rootdata] error on {path}: {e}')
        return None
    if d.get('result') != 200:
        print(f"[rootdata] result={d.get('result')} on {path}: {d.get('message')}")
        return None
    return d.get('data')


# ---- Basic 免费可用 ----
def quota():
    return _post('/open/quotacredits', {})


def search(query):
    """ser_inv:关键字搜寻(0 credits)。回传 list[{id,type,name,logo,introduce,rootdataurl}]。
    type:1 项目 / 2 VC / 3 人物。"""
    return _post('/open/ser_inv', {'query': query}) or []


def project(project_id, include_investors=True):
    """get_item:项目详情(2 credits)。回传 dict 或 None。"""
    return _post('/open/get_item', {'project_id': project_id,
                                    'include_investors': include_investors})


def _norm(s):
    s = (s or '').lower()
    s = re.sub(r'\b(v\d+|protocol|finance|network|chain|token|labs?)\b', '', s)
    s = re.sub(r'[^a-z0-9一-龥]', '', s)
    return s


def _score(qn, hname):
    hn = _norm(hname)
    if not hn or not qn:
        return 0
    if hn == qn:
        return 3
    if hn.startswith(qn) or qn.startswith(hn):
        return 2
    if hn in qn or qn in hn:
        return 1
    return 0


def enrich(name, symbol=None):
    """名称 → ser_inv 候选 → 取名称最相符者 get_item;以 token_symbol 闸门防误配。
    回传 {name,tags,one_liner,total_funding,rd_score,url,token_symbol} 或 None(无把握则不配)。
    符号给定且 RootData token_symbol 与之不符 → 换下一个候选(最多试 2 个)。"""
    qn = _norm(name)
    hits = [h for h in search(name) if h.get('type') == 1 and h.get('id')]
    hits = [h for h in hits if _score(qn, h.get('name')) > 0]
    hits.sort(key=lambda h: _score(qn, h.get('name')), reverse=True)
    sym = (symbol or '').upper().strip()
    tried = 0
    for h in hits:
        if tried >= 2:
            break
        it = project(h['id'])
        tried += 1
        if not it:
            continue
        ts = (it.get('token_symbol') or '').upper()
        if sym and sym not in ('', '-') and ts and ts != sym:
            continue                       # 符号不符 → 试下一个候选(防 Bitcoin→meme)
        return {
            'name': it.get('project_name') or h.get('name'),
            'tags': it.get('tags') or [],
            'one_liner': it.get('one_liner') or h.get('introduce'),
            'total_funding': it.get('total_funding'),
            'rd_score': it.get('rd_score'),
            'rd_hot_index': it.get('rd_hot_index'),
            'token_symbol': it.get('token_symbol'),
            'url': h.get('rootdataurl'),
        }
    return None


# ---- Plus/Pro 才可用 ----
def funding_rounds(start_time=None, end_time=None, min_amount=None, page=1, page_size=50):
    """get_fac:逐轮融资(Plus/Pro,2 credits/笔)。时间 yyyy-MM。回传 {total,items[]} 或 None。"""
    body = {'page': page, 'page_size': page_size}
    if start_time:
        body['start_time'] = start_time
    if end_time:
        body['end_time'] = end_time
    if min_amount is not None:
        body['min_amount'] = min_amount
    return _post('/open/get_fac', body)


if __name__ == '__main__':
    if not available():
        print('未设定 ROOTDATA_APIKEY(可写入 repo 根目录 .env),跳过自测。')
        raise SystemExit(0)
    _q = quota() or {}
    print('[quota] 等级:', _q.get('level'), '| 剩余/总额度:', _q.get('credits'), '/', _q.get('total_credits'))
    for name in ('Uniswap', 'Aave'):
        print(f'\n===== 以 "{name}" 测试 ser_inv + get_item =====')
        hits = search(name)
        proj = next((h for h in hits if h.get('type') == 1), None)
        print('[ser_inv] 命中项目:', proj and proj.get('name'), '| id=', proj and proj.get('id'))
        if not proj:
            continue
        it = project(proj['id'])
        if not it:
            print('  get_item 取不到(可能 Basic 不含或 credits 不足)')
            continue
        print('[get_item] 全部栏位:', sorted(it.keys()))
        print('  标签 tags      :', it.get('tags'))
        print('  一句话 one_liner:', it.get('one_liner'))
        print('  描述 description:', (it.get('description') or '')[:90])
        print('  累计融资        :', it.get('total_funding'))
        print('  RD分数/热度     :', it.get('rd_score'), '/', it.get('rd_hot_index'))
    print('\n[get_fac:Plus/Pro] 测试(Basic 应为 None):',
          'None' if funding_rounds(page_size=1) is None else 'OK(等级含 get_fac)')
