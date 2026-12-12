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
import re
import odaily, defillama, classify  # noqa: E402

ICON = {'可关注机会': '🎯', '总趋势': '🌏', '风险预警': '⚠️', 'DeFi': '🪙',
        '巨鲸动向': '🐳', '行业': '📊', 'AI相关': '🤖', '工具': '🛠️', '观点': '💡'}

IND_SUBS = ['监管/政策', '传统机构', '稳定币/支付/RWA', '交易所/钱包', '安全', '投融资',
            'NFT & GameFi & SocialFi & DID & DAO & 内容创作', '公链/L2', '其他']
WHALE_SUBS = ['机构、大额投资、鲸鱼行为', 'DeFi、NFT、On-chain活动', '交易所相关资金流动']
FLAT_CATS = ('总趋势', 'AI相关', '工具', '观点')
SUB_OF = {s: cat for cat, subs in classify.TAXONOMY.items() for s in subs}  # 子类 -> 父类

# 总趋势里「<代号> 24小时 上涨/下跌 X%」这类纯行情报价 → 抽出做成表格
# 严格锚定:代号紧接时段、时段紧接上涨/下跌、百分比到行尾,不吃「BTC突破47000…24H跌幅…」这种叙述句
_TICKER = re.compile(r'^([A-Za-z0-9]{1,12})\s*(\d{1,3}小时|\d{1,2}[Hh]|24H)\s*(上涨|下跌)\s*([\d.]+)\s*%\s*$')


def parse_ticker(title):
    m = _TICKER.match((title or '').strip())
    if not m:
        return None
    sym, tf, direction, pct = m.groups()
    return {'sym': sym, 'tf': tf.replace('小时', 'H').upper(), 'up': direction == '上涨', 'pct': pct}


def _closest(sub, known):
    """把模型给的 sub 对到最接近的已知子类(完全相等 > 互为子串),否则给保底值。"""
    sub = (sub or '').strip()
    for k in known:
        if sub == k:
            return k
    for k in known:
        if sub and (sub in k or k in sub or sub.split('/')[0] in k):
            return k
    return '其他' if '其他' in known else known[0]


def _kw(t):
    """关键字备援分类:LLM 没分到时用,回 (cat, sub)。"""
    if re.search(r'黑客|被盗|攻击|漏洞|钓鱼|泄露|被捕|冻结|诈骗', t):
        return '行业', '安全'
    if re.search(r'SEC|监管|立法|法案|合规|牌照|起诉|诉讼|违法|国会|关税|央行.*(规则|审查)', t):
        return '行业', '监管/政策'
    if re.search(r'融资|募资|筹资|[ABC]轮|领投|参投|估值', t):
        return '行业', '投融资'
    if re.search(r'稳定币|USDC|USDT|支付|RWA|代币化|数字欧元', t):
        return '行业', '稳定币/支付/RWA'
    if re.search(r'富兰克林|贝莱德|华尔街|纳斯达克|摩根|传统金融|机构.*入场', t):
        return '行业', '传统机构'
    if re.search(r'NFT|GameFi|链游|Meme|SocialFi|DAO|DID', t):
        return '行业', 'NFT & GameFi & SocialFi & DID & DAO & 内容创作'
    if re.search(r'公链|L2|主网|硬分叉|EIP|测试网|节点|区块容量', t):
        return '行业', '公链/L2'
    if re.search(r'增持|减持|抛售|买入|卖出|转移|转入|存入|提取|清仓|巨鲸|鲸鱼|持仓|建仓|套现|借款|抵押|充值|多单|空单', t):
        if re.search(r'币安|Binance|Coinbase|OKX|欧易|Upbit|Bybit|交易所|CEX|热钱包|冷钱包', t):
            return '巨鲸动向', '交易所相关资金流动'
        if re.search(r'Hyperliquid|质押|链上|DeFi|地址|钱包|预测市场', t):
            return '巨鲸动向', 'DeFi、NFT、On-chain活动'
        return '巨鲸动向', '机构、大额投资、鲸鱼行为'
    if re.search(r'上线|上币|TGE|空投|集成|支持|永续|合约|钱包|理财|生息', t):
        return '行业', '交易所/钱包'
    if re.search(r'美联储|利率|降息|加息|CPI|通胀|GDP|国债|美元|美股|跌破|涨破|溢价|RSI|马斯克|债务|熊市|牛市', t):
        return '总趋势', ''
    if re.search(r'AI|人工智能|算力|模型|GPT|DeepSeek|英伟达|芯片', t):
        return 'AI相关', ''
    if re.search(r'分析|观点|预计|预期|研报|研究院|认为|建议|分析师|交易员|看涨|看跌|策略|Vitalik|易理华', t):
        return '观点', ''
    return '行业', '其他'


def _tw(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=8)))


def main(n=60):
    flashes = odaily.fetch_recent(n=n)
    if not flashes:
        raise SystemExit('no flashes fetched')
    by_id = {str(f['id']): f for f in flashes}
    result = classify.classify(flashes)
    cls = {str(c.get('id')): c for c in result.get('classify', [])}

    protocols = defillama.fetch_protocols()
    newp = defillama.new_projects(protocols)
    screen = defillama.screener(protocols)

    flat = defaultdict(list)
    grp = defaultdict(lambda: defaultdict(list))
    n_llm = 0
    for f in flashes:
        c = cls.get(str(f['id']))
        if c and c.get('cat'):
            cat, sub = (c.get('cat') or '').strip(), (c.get('sub') or '').strip()
            n_llm += 1
        else:
            cat, sub = _kw(f['title'])            # LLM 没分到 → 关键字备援
        if cat in SUB_OF:                          # 模型把子类当大类 → 还原父类
            cat, sub = SUB_OF[cat], cat
        item = {'t': f['title'], 's': 'odaily', 'url': f['url']}
        if cat == '巨鲸动向':
            grp[cat][_closest(sub, WHALE_SUBS)].append(item)
        elif cat == '行业':
            grp[cat][_closest(sub, IND_SUBS)].append(item)
        elif cat in FLAT_CATS:
            flat[cat].append(item)
        else:
            grp['行业']['其他'].append(item)       # 未知大类 → 保底到 行业/其他
    print(f'flashes={len(flashes)} llm_classified={len(cls)} placed_by_llm={n_llm}')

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

    # 总趋势:把纯行情报价(<代号> 24小时 涨/跌 X%)抽成表格,其余宏观要闻留文字
    trend_tickers, trend_macro = [], []
    for it in flat.get('总趋势', []):
        pt = parse_ticker(it['t'])
        (trend_tickers.append({**it, **pt}) if pt else trend_macro.append(it))
    if trend_tickers:
        trend_section = {'icon': ICON['总趋势'], 'name': '总趋势', 'groups': [
            {'sub': '宏观要闻', 'type': 'news', 'items': trend_macro},
            {'sub': '24H涨跌速览', 'type': 'ticker', 'items': trend_tickers},
        ]}
    else:
        trend_section = {'icon': ICON['总趋势'], 'name': '总趋势', 'items': trend_macro}

    sections = [
        {'icon': ICON['可关注机会'], 'name': '可关注机会', 'items': insight('watch')},
        trend_section,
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
