"""用 Claude API 把當天 Odaily 快訊自動分類到 9 大類/子類,並生成「可关注机会 / 风险预警」洞察。

需要環境變數 ANTHROPIC_API_KEY。模型預設 claude-haiku-5-5(便宜,適合每日大量標題分類),
可用環境變數 COINGIN_MODEL 覆寫(如 claude-sonnet-5-5 以求更佳洞察)。
"""
import os, json, re

# 可歸入的大類 / 子類(新聞分類用;可关注机会·风险预警为洞察,DeFi 来自 DefiLlama,皆不在此)
TAXONOMY = {
    '总趋势': [],
    '巨鲸动向': ['机构、大额投资、鲸鱼行为', 'DeFi、NFT、On-chain活动', '交易所相关资金流动'],
    '行业': ['监管/政策', '传统机构', '稳定币/支付/RWA', '交易所/钱包', '安全', '投融资',
             'NFT & GameFi & SocialFi & DID & DAO & 内容创作', '公链/L2', '其他'],
    'AI相关': [],
    '工具': [],
    '观点': [],
}

SYSTEM = (
    "你是加密市场晨报的资深编辑。读完当天全部快讯后,(1) 把每条快讯归入给定的分类体系;"
    "(2) 另外挑出『可关注机会』与『风险预警』,这两项是你的判断,不是简单分类。"
    "只输出 JSON,不要任何额外文字或 markdown 代码块。"
)


def _rules():
    lines = ["分类体系(cat 必须用下列大类之一;若该大类有子类,sub 必须用其子类之一):"]
    for cat, subs in TAXONOMY.items():
        lines.append(f"- {cat}" + (f"  子类: {' / '.join(subs)}" if subs else "  (无子类)"))
    return "\n".join(lines)


def _prompt(flashes):
    items = "\n".join(f"{f['id']}. {f['title']}" for f in flashes)
    return (
        f"{_rules()}\n\n"
        "归类要点:总趋势=大盘/宏观/行情/央行/美股;巨鲸动向=大额转账·增减持·机构持仓·交易所资金流;"
        "行业按子类细分(监管·传统机构入场·稳定币支付RWA·交易所钱包·安全事件·投融资·NFT/GameFi·公链L2·其他);"
        "AI相关=AI 公司/项目/算力;工具=数据或交易工具;观点=分析师/KOL/研报的判断。\n\n"
        f"今日快讯(id. 标题):\n{items}\n\n"
        "请输出 JSON,格式:\n"
        "{\n"
        '  "classify": {"<id>": {"cat": "大类", "sub": "子类或留空"}, ...},  // 每条快讯都要\n'
        '  "watch": [{"id": <某条快讯id>, "text": "一句可关注的机会判断"}],   // 2-3 条\n'
        '  "risk":  [{"id": <某条快讯id>, "text": "一句风险预警判断"}]        // 2-3 条\n'
        "}\n"
        "watch/risk 的 text 用简体中文、一句话、点出为何值得关注或要警惕;id 指向最相关的那条快讯。"
    )


def _parse_json(text):
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text, flags=re.S)  # 去 markdown 围栏
    return json.loads(text)


def classify(flashes, model=None):
    """flashes: [{id,title,url}] -> {'classify': {...}, 'watch': [...], 'risk': [...]}"""
    import anthropic  # 延迟匯入,未安裝時才報錯
    client = anthropic.Anthropic()  # 讀 ANTHROPIC_API_KEY
    model = model or os.environ.get('COINGIN_MODEL', 'claude-haiku-5-5')
    msg = client.messages.create(
        model=model,
        max_tokens=4000,
        system=SYSTEM,
        messages=[{"role": "user", "content": _prompt(flashes)}],
    )
    text = "".join(b.text for b in msg.content if getattr(b, 'type', '') == 'text')
    return _parse_json(text)


if __name__ == '__main__':
    import sys
    flashes = json.load(open(sys.argv[1], encoding='utf-8')) if len(sys.argv) > 1 else []
    print(json.dumps(classify(flashes), ensure_ascii=False, indent=2))
