from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .utils import clamp, normalize_space, truncate, unique_keep_order


def analyze_items(
    items: list[dict[str, Any]],
    keywords_config: dict[str, Any],
    scoring_rules: dict[str, Any],
) -> list[dict[str, Any]]:
    analyzed = []
    for item in items:
        enriched = dict(item)
        score_components, matches = score_item(item, keywords_config, scoring_rules)
        total_score = sum(score_components.values())
        enriched["score_components"] = score_components
        enriched["score"] = clamp(total_score, 0, int(scoring_rules.get("max_score", 100)))
        enriched["matched_keywords"] = matches
        enriched["type"] = classify_type(item, keywords_config)
        enriched.update(build_analysis_fields(enriched))
        analyzed.append(enriched)
    return sorted(analyzed, key=lambda x: x.get("score", 0), reverse=True)


def score_item(
    item: dict[str, Any],
    keywords_config: dict[str, Any],
    scoring_rules: dict[str, Any],
) -> tuple[dict[str, int], list[str]]:
    text = _search_text(item)
    all_focus_terms = (
        keywords_config.get("primary", [])
        + keywords_config.get("chinese", [])
        + keywords_config.get("product_signals", [])
    )
    focus_matches = _matched_terms(text, all_focus_terms)
    pain_matches = _matched_terms(text, keywords_config.get("pain_terms", []))
    frequency_matches = _matched_terms(text, keywords_config.get("frequency_terms", []))
    commercial_matches = _matched_terms(text, keywords_config.get("commercial_terms", []))
    differentiation_matches = _matched_terms(text, keywords_config.get("differentiation_terms", []))
    tech_matches = _matched_terms(text, keywords_config.get("tech_stack_preferences", []))
    product_signal_matches = _matched_terms(text, keywords_config.get("product_signals", []))

    components_max = scoring_rules.get("components", {})
    high_signal_sources = scoring_rules.get("high_signal_sources", {})
    source_boost = int(high_signal_sources.get(item.get("source_id"), 0))

    components = {
        "pain_strength": clamp(
            4 + len(pain_matches) * 4 + len(focus_matches) * 1.5 + source_boost,
            0,
            components_max.get("pain_strength", 20),
        ),
        "usage_frequency": clamp(
            3 + len(frequency_matches) * 4 + _contains_any(text, ["workflow", "效率", "productivity"]) * 3,
            0,
            components_max.get("usage_frequency", 15),
        ),
        "indie_feasibility": clamp(
            4
            + len(product_signal_matches) * 3
            + _contains_any(text, ["cli", "plugin", "extension", "template", "小工具", "插件", "模板", "open source"]) * 4,
            0,
            components_max.get("indie_feasibility", 15),
        ),
        "technical_difficulty_control": _difficulty_control_score(text, scoring_rules),
        "commercial_potential": clamp(
            3 + len(commercial_matches) * 4 + _contains_any(text, ["developer", "team", "api", "workspace", "开发者", "团队"]) * 3,
            0,
            components_max.get("commercial_potential", 15),
        ),
        "differentiation_space": clamp(
            3 + len(differentiation_matches) * 3 + _contains_any(text, ["agent", "mcp", "ios", "swift", "flutter", "chrome", "notion"]) * 2,
            0,
            components_max.get("differentiation_space", 10),
        ),
        "tech_stack_match": clamp(
            len(tech_matches) * 3 + _contains_any(text, ["ios", "swift", "flutter", "chrome", "notion", "开发者工具", "效率工具"]) * 3,
            0,
            components_max.get("tech_stack_match", 10),
        ),
        "viral_potential": clamp(
            source_boost
            + _contains_any(text, ["show hn", "product hunt", "trending", "github", "开源", "分享创造"]) * 2,
            0,
            components_max.get("viral_potential", 5),
        ),
    }
    return components, unique_keep_order(focus_matches + pain_matches + tech_matches)


def classify_type(item: dict[str, Any], keywords_config: dict[str, Any]) -> str:
    text = _search_text(item)
    scores: list[tuple[int, str]] = []
    for type_name, terms in keywords_config.get("type_keywords", {}).items():
        scores.append((len(_matched_terms(text, terms)), type_name))
    scores.sort(reverse=True)
    if scores and scores[0][0] > 0:
        return scores[0][1]
    if item.get("source_id") in {"github_trending", "hellogithub", "trendshift", "ossinsight"}:
        return "开源项目"
    if item.get("source_id") in {"product_hunt", "betalist", "indie_hackers"}:
        return "独立开发 / SaaS"
    return "产品 / 技术资讯"


def build_analysis_fields(item: dict[str, Any]) -> dict[str, str]:
    product_name = derive_product_name(item.get("title", ""))
    item_type = item.get("type", "产品 / 技术资讯")
    target_user = infer_target_user(item_type, item)
    difficulty = infer_difficulty_label(item)
    priority = infer_priority(item.get("score", 0))
    summary = item.get("summary") or item.get("title") or ""

    return {
        "product_name": product_name,
        "one_liner": truncate(summary if summary and summary != item.get("title") else f"围绕「{item.get('title', '')}」的产品或技术线索。", 150),
        "pain_point": infer_pain_point(item_type, item),
        "target_user": target_user,
        "why_interesting": infer_why_interesting(item),
        "replication_fit": infer_replication_fit(item),
        "verticalization": infer_verticalization(item_type, item),
        "extension_ideas": infer_extension_ideas(item_type, item),
        "commercialization": infer_commercialization(item_type, item),
        "difficulty": difficulty,
        "risk": infer_risk(item_type, item),
        "priority": priority,
    }


def derive_product_name(title: str) -> str:
    cleaned = normalize_space(title)
    cleaned = re.sub(r"^(Show HN|Launch HN|Ask HN):\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"^(分享创造|发布|开源项目)[:：]\s*", "", cleaned)
    for sep in [" - ", " — ", "：", ": "]:
        if sep in cleaned and len(cleaned.split(sep)[0]) >= 2:
            return cleaned.split(sep)[0][:80]
    return cleaned[:80]


def infer_target_user(item_type: str, item: dict[str, Any]) -> str:
    text = _search_text(item)
    if "iOS" in item_type or _contains_any(text, ["ios", "swift", "flutter", "react native", "移动端"]):
        return "iOS / Flutter / 移动端开发者，以及维护移动应用交付流程的独立开发者。"
    if "AI" in item_type or _contains_any(text, ["agent", "llm", "mcp", "coding", "openai", "claude", "ai编程"]):
        return "需要把 AI 融入开发、内容处理或自动化流程的开发者和小团队。"
    if "开发者" in item_type or "开源" in item_type:
        return "关注提效、自动化、调试、部署和开源组件选型的开发者。"
    if "效率" in item_type:
        return "高频处理信息、笔记、任务、浏览器和工作流的知识工作者。"
    return "正在寻找新工具、新工作流或可复刻产品机会的独立开发者。"


def infer_pain_point(item_type: str, item: dict[str, Any]) -> str:
    text = _search_text(item)
    if _contains_any(text, ["review", "debug", "test", "deploy", "调试", "测试", "部署"]):
        return "降低开发、调试、测试、部署这类重复工程任务的时间成本。"
    if _contains_any(text, ["workflow", "automation", "notion", "效率", "自动化", "工作流"]):
        return "把分散的工具和重复步骤收敛成稳定的个人或团队工作流。"
    if _contains_any(text, ["agent", "llm", "mcp", "coding", "ai编程", "智能体"]):
        return "让 AI 更可靠地理解需求、调用工具、生成代码或完成多步骤任务。"
    if "移动端" in item_type or "iOS" in item_type:
        return "改善移动端开发、构建、发布、调试或 App Store 运营中的高摩擦环节。"
    return "从公开线索看，可能在解决某类高频信息处理、工具切换或效率损耗问题。"


def infer_why_interesting(item: dict[str, Any]) -> str:
    matches = item.get("matched_keywords", [])
    source = item.get("source", "")
    score = item.get("score", 0)
    match_text = "、".join(matches[:5]) if matches else "产品/工具信号"
    return f"来自 {source}，匹配 {match_text}；按当前规则得到 {score} 分，说明它和 AI、开发者工具、效率或独立开发机会有一定交集。"


def infer_replication_fit(item: dict[str, Any]) -> str:
    feasibility = item.get("score_components", {}).get("indie_feasibility", 0)
    difficulty_control = item.get("score_components", {}).get("technical_difficulty_control", 0)
    if feasibility >= 12 and difficulty_control >= 7:
        return "适合独立开发者复刻，可先做单一场景、单平台或模板化版本。"
    if feasibility >= 8:
        return "有复刻价值，但建议先垂直化到更窄用户群，避免正面对抗成熟产品。"
    return "更适合作为趋势观察或功能灵感，复刻前需要继续验证真实需求和获客路径。"


def infer_verticalization(item_type: str, item: dict[str, Any]) -> str:
    text = _search_text(item)
    if _contains_any(text, ["agent", "coding", "mcp", "llm", "ai编程"]):
        return "面向 iOS/Flutter 项目的需求拆解、代码审查、发布检查、崩溃日志解释等垂直 Agent。"
    if _contains_any(text, ["github", "open source", "开源"]):
        return "做成移动端开发者专属的开源雷达：按 Swift、Flutter、CLI、MCP、AI 工具自动归类。"
    if _contains_any(text, ["notion", "workflow", "automation", "效率"]):
        return "收窄到独立开发者的 Notion 工作流、灵感收集、需求池和发布计划自动化。"
    if _contains_any(text, ["chrome", "browser", "extension", "插件"]):
        return "做成浏览器侧剪藏、摘要、竞品记录、机会评分的 Chrome 插件。"
    return "按平台、行业、角色或任务频率做垂直版本，例如 iOS 开发者、独立开发者、内容创作者或小团队。"


def infer_extension_ideas(item_type: str, item: dict[str, Any]) -> str:
    text = _search_text(item)
    ideas = []
    if _contains_any(text, ["ios", "swift", "flutter", "mobile", "移动端"]):
        ideas.append("iOS/Mac：做成本地灵感库、发布检查清单或代码片段助手")
    if _contains_any(text, ["chrome", "browser", "web", "网页", "插件"]):
        ideas.append("Chrome：一键采集页面、摘要痛点、写入 Notion/Markdown")
    if _contains_any(text, ["cli", "github", "developer", "开发"]):
        ideas.append("CLI/Web：接入 GitHub、RSS 和关键词评分，生成开发者工具周报")
    if not ideas:
        ideas = [
            "Web：先做轻量看板和报告生成",
            "Mac：做菜单栏提醒和本地归档",
            "Chrome：做网页剪藏和机会评分入口",
        ]
    return "；".join(ideas) + "。"


def infer_commercialization(item_type: str, item: dict[str, Any]) -> str:
    if "开源" in item_type:
        return "开源核心能力，商业化托管版、团队协作、私有部署或高级数据源。"
    if "AI" in item_type:
        return "按月订阅、按用量计费、团队席位，或为垂直场景提供高质量提示词/工作流模板。"
    if "效率" in item_type or "浏览器" in item_type:
        return "免费基础版 + Pro 自动化、同步、导出、团队共享；也可做一次性买断。"
    return "订阅、模板售卖、插件高级版、咨询/定制化工作流均可验证。"


def infer_difficulty_label(item: dict[str, Any]) -> str:
    control = item.get("score_components", {}).get("technical_difficulty_control", 0)
    if control >= 8:
        return "低到中：适合先做 MVP。"
    if control >= 5:
        return "中：需要控制范围，优先验证单一核心流程。"
    return "偏高：建议只抽取其中一个窄场景复刻。"


def infer_risk(item_type: str, item: dict[str, Any]) -> str:
    text = _search_text(item)
    risks = []
    if _contains_any(text, ["openai", "claude", "llm", "agent", "ai"]):
        risks.append("模型成本、稳定性和同质化竞争")
    if _contains_any(text, ["app store", "ios", "chrome extension", "插件"]):
        risks.append("平台审核和分发规则")
    if _contains_any(text, ["github", "open source", "开源"]):
        risks.append("开源项目维护质量和长期活跃度")
    if not risks:
        risks.append("真实付费意愿、获客成本和现有替代方案")
    return "、".join(risks) + "。"


def infer_priority(score: int) -> str:
    if score >= 75:
        return "A - 优先研究"
    if score >= 60:
        return "B - 值得跟进"
    if score >= 45:
        return "C - 观察即可"
    return "D - 暂不优先"


def keyword_frequency(items: list[dict[str, Any]], keywords_config: dict[str, Any]) -> list[tuple[str, int]]:
    terms = unique_keep_order(
        keywords_config.get("primary", [])
        + keywords_config.get("chinese", [])
        + keywords_config.get("tech_stack_preferences", [])
    )
    counter: Counter[str] = Counter()
    for item in items:
        text = _search_text(item)
        for term in terms:
            if term.lower() in text:
                counter[term] += 1
    return counter.most_common(20)


def _difficulty_control_score(text: str, scoring_rules: dict[str, Any]) -> int:
    easy = _matched_terms(text, scoring_rules.get("difficulty_easy_terms", []))
    hard = _matched_terms(text, scoring_rules.get("difficulty_hard_terms", []))
    score = 6 + len(easy) * 2 - len(hard) * 2
    if _contains_any(text, ["ai", "agent", "llm", "mcp", "github", "open source", "工具"]):
        score += 1
    return clamp(score, 0, scoring_rules.get("components", {}).get("technical_difficulty_control", 10))


def _search_text(item: dict[str, Any]) -> str:
    parts = [
        item.get("title", ""),
        item.get("summary", ""),
        " ".join(item.get("tags", []) or []),
        item.get("url", ""),
        item.get("source", ""),
        item.get("source_section", ""),
    ]
    return normalize_space(" ".join(parts)).lower()


def _matched_terms(text: str, terms: list[str]) -> list[str]:
    result = []
    for term in terms:
        normalized = normalize_space(term)
        if normalized and _term_in_text(text, normalized):
            result.append(normalized)
    return unique_keep_order(result)


def _contains_any(text: str, terms: list[str]) -> int:
    return 1 if any(_term_in_text(text, term) for term in terms) else 0


def _term_in_text(text: str, term: str) -> bool:
    normalized = normalize_space(term).lower()
    if not normalized:
        return False
    # Chinese/Japanese/Korean terms do not have whitespace boundaries in the same
    # way English keywords do, so substring matching is the least surprising rule.
    if any(ord(ch) > 127 for ch in normalized):
        return normalized in text
    pattern = r"(?<![a-z0-9])" + re.escape(normalized) + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None
