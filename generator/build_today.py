"""產生今天(2026/12/10)的 CoinginAI 晨報 data JSON(新分類框架)。

分類 = 原作者的「AI 歸類 + 洞察」:由 AI 讀每條 Odaily 快訊歸入 9 大類/子類,
並額外生成「可关注机会」「风险预警」兩區的判斷。今日版把結果快照在下方;
DeFi 新項目/項目列表取 DefiLlama 即時資料。
(未來自動化時,這段 AI 歸類+洞察改由 Claude API 於排程中完成 → classify.py。)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import defillama  # noqa: E402

DATE = '2026-12-10'
PUB = '2026/12/10 19:57（UTC+8）'

ICON = {'可关注机会': '🎯', '总趋势': '🌏', '风险预警': '⚠️', 'DeFi': '🪙',
        '巨鲸动向': '🐳', '行业': '📊', 'AI相关': '🤖', '工具': '🛠️', '观点': '💡'}


def U(i):
    return f'https://www.odaily.news/newsflash/{i}'


# AI 歸類/洞察快照:bucket -> [(flash_id, 標題)]
NEWS = {
    # 可关注机会 / 风险预警:AI 讀當天新聞寫出的判斷(連結指向支撐新聞)
    'watch': [
        (545208, '资金局部轮动：IOTX 24小时涨超115%，可留意超跌板块的反弹机会'),
        (545200, '传统资管加速入场：Gate携手富兰克林邓普顿拓展代币化基金，RWA赛道值得关注'),
    ],
    'risk': [
        (545256, '比特币跌破48000美元，若本周日收于46400美元下方将创连续10周下跌纪录，注意中期趋势走弱'),
        (545252, '美联储释放鹰派信号、CPI大考在即，风险偏好受压，短线保持谨慎'),
        (545262, '平台安全与数据事件频发（币安热钱包迁移、雀巢被黑、Intersect泄露），留意资产与隐私风险'),
    ],
    'macro': [
        (545267, '欧洲央行加码AI风险审查，银行信贷敞口成重点'),
        (545265, '芯片元器件，迎来新一轮涨价'),
        (545257, '鹰派沃什难稳美债涨势，市场屏息静待CPI大考'),
        (545256, '比特币周四最低跌至47,485美元，若周日收于46,400美元下方将创连续10周下跌纪录'),
        (545252, '彭博：比特币反弹势头受挫，美联储鹰派信号打压风险偏好'),
        (545229, '“漫长的熊市”继续：Coinbase比特币溢价指数连续78天录得负值'),
        (545217, '马斯克：新型云服务商的债务危机已经到来'),
        (545216, 'BTC跌破48000 USDT，24H跌幅0.65%'),
        (545215, 'SOL跌破60 USDT，24H跌幅0.61%'),
        (545208, 'IOTX 24小时涨超115%，Upbit报价较币安溢价约2.28%'),
    ],
    'whale_inst': [
        (545250, 'Forward Industries借款1.414亿美元，以288.68万枚SOL作抵押'),
        (545224, '某早期矿工转移568.2枚BTC，或用于认购Fidelity比特币现货ETF FBTC份额'),
        (545222, '亏损383万美元，超级短线战士平掉1500枚BTC多单'),
        (545214, 'Remixpoint斥资620万美元增持127.503枚比特币，持仓增至1641枚'),
        (545203, 'Circle董事长兼CEO出售约6.2万股CRCL股票，套现约287万美元'),
        (545202, 'The Smarter Web Company增持8.72枚比特币，总持有量升至2108.72枚'),
        (545194, 'Remixpoint决议追加购买最多5亿日元比特币，资金来自富余现金'),
    ],
    'whale_chain': [
        (545234, '某地址不到一个月交易89笔，胜率55.06%且累计亏损超43万美元'),
        (545232, '某账户购入42.4万美元CS2 PGL Major新加坡淘汰赛NIP战胜G2预测仓位'),
        (545212, '1854万美元，币安黑客过去24小时再卖出12626枚ETH'),
    ],
    'whale_cex': [
        (545225, 'Forward Industries关联地址向币安转移1574.8万枚ENA，价值158万美元'),
        (545223, 'Upbit冷钱包迁移涉及的12个新地址合计收到约18.69万枚BTC'),
        (545204, 'Upbit回应大额BTC转移：系冷钱包内部迁移，旨在应对密码学技术环境变化'),
        (545201, 'Upbit冷钱包转出2.4万枚BTC，价值约11.85亿美元'),
    ],
    # 行业子类
    'ind_reg': [
        (545259, '美SEC股票代币化豁免机制遇冷：苹果、英伟达、谷歌等66家明确抵制'),
        (545251, 'Kraken遭起诉指控其向白俄罗斯执法部门披露用户身份及财务资料'),
        (545244, 'Polymarket美国业务起诉犹他州，称预测市场交易受言论自由保护'),
    ],
    'ind_inst': [
        (545200, 'Gate与富兰克林邓普顿达成战略合作，拓展代币化基金应用场景'),
        (545246, '华尔街延长美股交易时段，分析师称仍难匹配加密市场结算与流动性优势'),
    ],
    'ind_stable': [
        (545240, '欧盟就数字欧元规则达成临时协议，支付费用将分阶段设限'),
        (545207, '数字欧元推出后18个月内商家须接受实体销售点支付，欧盟就相关规则达成协议'),
    ],
    'ind_exch': [
        (545258, '交易白名单上线，Aster将MFA扩展至所有用户'),
        (545248, '币安回应员工出行禁带工作电脑报道：消息不准确，员工仍可按规定携带笔记本电脑'),
        (545247, 'Bitget PoolX推出ETH专享池，解锁50,000 USDT空投'),
        (545239, '兑换耗时中位数缩短约20%，1inch切换至Pathfinder v3路由引擎'),
        (545236, '欧易上线MDB、SNPS、INTU及EQT的TradFi永续合约'),
        (545211, 'Gate事件市场总交易量突破10亿USDT，累计交易量位居全球第二'),
        (545197, '币安加强内部安全管控，禁止员工携带工作电脑出差并限制软件下载'),
        (545196, 'BKG即将上线SONY、SAMSUNG永续合约'),
        (545195, '币安已停止CYBER主网充提业务'),
    ],
    'ind_sec': [
        (545262, '币安已完成首轮安全升级并启动受影响热钱包资产迁移'),
        (545255, '雀巢确认遭黑客入侵，员工、消费者及商业伙伴部分数据被盗'),
        (545193, '部分用户身份文件泄露，Intersect会员门户遭攻击'),
    ],
    'ind_fin': [],      # 投融资:今日无
    'ind_nft': [
        (545242, '今日热门Meme：Solana上TWO市值突破191万美元'),
    ],
    'ind_chain': [],    # 公链/L2:今日无
    'ind_other': [],    # 其他:今日无
    'ai': [
        (545237, 'DeepSeek拟以2500亿美元估值赴上海科创板上市，计划明年2月初提交上市申请'),
        (545264, '分析师：黄仁勋留任英伟达CEO概率降至70%，预计3至4周内见分晓'),
    ],
    'tools': [
        (545206, 'Ave.ai现已支持波场网络，上线波场手续费优化功能'),
    ],
    'views': [
        (545238, 'Vitalik：比特币抗量子升级非家长式路径只需两项改动'),
        (545219, '易理华：加息周期下应坚持现金策略，建议将一半资金和精力配置于AI领域'),
    ],
}


def items(key):
    return [{'t': t, 's': 'odaily', 'url': U(i)} for i, t in NEWS.get(key, [])]


def group(sub, key):
    return {'sub': sub, 'type': 'news', 'items': items(key)}


def nonempty(groups):
    return [g for g in groups if g['items']]


def main():
    protocols = defillama.fetch_protocols()
    newp = defillama.new_projects(protocols)
    screen = defillama.screener(protocols)

    sections = [
        {'icon': ICON['可关注机会'], 'name': '可关注机会', 'items': items('watch')},
        {'icon': ICON['总趋势'], 'name': '总趋势', 'items': items('macro')},
        {'icon': ICON['风险预警'], 'name': '风险预警', 'items': items('risk')},
        {'icon': ICON['DeFi'], 'name': 'DeFi', 'groups': [
            {'sub': '过去1天新项目', 'type': 'projects', 'items': newp},
            {'sub': '项目列表', 'type': 'screen', 'items': []},
        ]},
        {'icon': ICON['巨鲸动向'], 'name': '巨鲸动向', 'groups': nonempty([
            group('机构、大额投资、鲸鱼行为', 'whale_inst'),
            group('DeFi、NFT、On-chain活动', 'whale_chain'),
            group('交易所相关资金流动', 'whale_cex'),
        ])},
        {'icon': ICON['行业'], 'name': '行业', 'groups': nonempty([
            group('监管/政策', 'ind_reg'),
            group('传统机构', 'ind_inst'),
            group('稳定币/支付/RWA', 'ind_stable'),
            group('交易所/钱包', 'ind_exch'),
            group('安全', 'ind_sec'),
            group('投融资', 'ind_fin'),
            group('NFT & GameFi & SocialFi & DID & DAO & 内容创作', 'ind_nft'),
            group('公链/L2', 'ind_chain'),
            group('其他', 'ind_other'),
        ])},
        {'icon': ICON['AI相关'], 'name': 'AI相关', 'items': items('ai')},
        {'icon': ICON['工具'], 'name': '工具', 'items': items('tools')},
        {'icon': ICON['观点'], 'name': '观点', 'items': items('views')},
    ]

    urls = []
    for s in sections:
        groups = s.get('groups') or [{'type': 'news', 'items': s.get('items', [])}]
        for g in groups:
            if g.get('type') == 'screen':
                continue
            for it in g['items']:
                urls.append(it.get('url', '#'))

    data = {'date': DATE, 'pub': PUB, 'title': 'CoinginAI晨报',
            'sections': sections, 'urls': urls, 'screen': screen}
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    with open(os.path.join(ROOT, 'data', f'{DATE}.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    total = sum(len(s['items']) if 'items' in s else sum(len(g['items']) for g in s['groups'])
                for s in sections)
    print(f'wrote data/{DATE}.json  ({total} items, {len(newp)} new projects, {len(screen)} screener rows)')


if __name__ == '__main__':
    main()
