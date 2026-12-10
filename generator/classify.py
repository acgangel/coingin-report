"""用 Claude API 把當天 Odaily 快訊自動分類到 9 大類/子类,并生成「可关注机会 / 风险预警」洞察。

以 strict-schema 工具输出,SDK 直接回已验证的结构(不做脆弱的 JSON 字串解析)。
需要环境变数 ANTHROPIC_API_KEY。模型预设 claude-haiku-5-5,可用 COINGIN_MODEL 覆写。
"""
import os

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
    "你是加密市场晨报的资深编辑。读完当天全部快讯后,(1) 把每条快讯归入给定分类体系;"
    "(2) 另外挑出『可关注机会』与『风险预警』,这两项是你的判断,不是简单分类。"
    "务必调用 emit_report 工具输出结果。"
)

TOOL = {
    "name": "emit_report",
    "description": "输出今日晨报的分类结果与洞察。",
    "strict": True,
    "input_schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["classify", "watch", "risk"],
        "properties": {
            "classify": {
                "type": "array",
                "description": "每条快讯的归类",
                "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["id", "cat", "sub"],
                    "properties": {
                        "id": {"type": "integer", "description": "快讯 id"},
                        "cat": {"type": "string", "description": "大类名称(见体系)"},
                        "sub": {"type": "string", "description": "子类名称;无子类时留空字串"},
                    },
                },
            },
            "watch": {
                "type": "array", "description": "可关注机会(2-3 条判断)",
                "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["id", "text"],
                    "properties": {
                        "id": {"type": "integer", "description": "最相关的快讯 id"},
                        "text": {"type": "string", "description": "一句话的机会判断(简体)"},
                    },
                },
            },
            "risk": {
                "type": "array", "description": "风险预警(2-3 条判断)",
                "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["id", "text"],
                    "properties": {
                        "id": {"type": "integer", "description": "最相关的快讯 id"},
                        "text": {"type": "string", "description": "一句话的风险判断(简体)"},
                    },
                },
            },
        },
    },
}


def _rules():
    lines = ["分类体系(cat 必须用下列大类之一;若该大类有子类,sub 必须用其子类之一,否则 sub 留空):"]
    for cat, subs in TAXONOMY.items():
        lines.append(f"- {cat}" + (f"  子类: {' / '.join(subs)}" if subs else "  (无子类)"))
    return "\n".join(lines)


def _prompt(flashes):
    items = "\n".join(f"{f['id']}. {f['title']}" for f in flashes)
    return (
        f"{_rules()}\n\n"
        "归类要点:总趋势=大盘/宏观/行情/央行/美股;巨鲸动向=大额转账·增减持·机构持仓·交易所资金流;"
        "行业按子类细分(监管·传统机构入场·稳定币支付RWA·交易所钱包·安全·投融资·NFT/GameFi·公链L2·其他);"
        "AI相关=AI 公司/项目/算力;工具=数据或交易工具;观点=分析师/KOL/研报的判断。\n\n"
        f"今日快讯(id. 标题):\n{items}\n\n"
        "每条快讯都要出现在 classify 中。调用 emit_report 工具输出。"
    )


def classify(flashes, model=None):
    """flashes: [{id,title,url}] -> {'classify': [{id,cat,sub}], 'watch': [...], 'risk': [...]}"""
    import sys
    import anthropic  # 延迟匯入
    client = anthropic.Anthropic()  # 讀 ANTHROPIC_API_KEY
    model = model or os.environ.get('COINGIN_MODEL', 'claude-sonnet-5-5')
    # 串流 + 较大 max_tokens,避免 thinking 占用预算导致工具输入被截断
    with client.messages.stream(
        model=model,
        max_tokens=8192,
        system=SYSTEM,
        tools=[TOOL],
        messages=[{"role": "user", "content": _prompt(flashes)}],
    ) as stream:
        msg = stream.get_final_message()

    found = None
    for b in msg.content:
        if getattr(b, 'type', '') == 'tool_use' and getattr(b, 'name', '') == 'emit_report':
            found = b.input
    n = len(found.get('classify', [])) if isinstance(found, dict) else -1
    print(f"[classify] model={model} stop={getattr(msg,'stop_reason','?')} "
          f"tool={'yes' if found is not None else 'no'} classify={n}", file=sys.stderr)
    if not isinstance(found, dict):
        raise RuntimeError('模型未调用 emit_report 工具;stop=' + str(getattr(msg, 'stop_reason', '?')))
    for k in ('classify', 'watch', 'risk'):
        found.setdefault(k, [])
    return found


if __name__ == '__main__':
    import sys, json
    flashes = json.load(open(sys.argv[1], encoding='utf-8')) if len(sys.argv) > 1 else []
    print(json.dumps(classify(flashes), ensure_ascii=False, indent=2))
