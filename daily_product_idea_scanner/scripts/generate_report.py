from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from .analyze_ideas import keyword_frequency
from .utils import markdown_escape, normalize_space, truncate


def generate_markdown_report(
    report_date: str,
    new_items: list[dict[str, Any]],
    duplicate_items: list[dict[str, Any]],
    all_items: list[dict[str, Any]],
    keywords_config: dict[str, Any],
    scoring_rules: dict[str, Any],
    errors: list[dict[str, Any]],
) -> str:
    top_limit = int(scoring_rules.get("top_new_limit", 10))
    duplicate_limit = int(scoring_rules.get("top_duplicate_limit", 8))
    top_new = new_items[:top_limit]
    top_duplicates = duplicate_items[:duplicate_limit]
    lines: list[str] = []

    lines.append(f"# 每日产品灵感扫描报告 - {report_date}")
    lines.append("")
    lines.append("> 说明：本报告基于公开页面、RSS 或无需登录的内容生成；分析字段为基于标题、摘要、标签和来源的启发式判断，不包含伪造的发布数据。")
    lines.append("")

    lines.extend(_today_conclusions(top_new, all_items, keywords_config, errors))
    lines.append("")
    lines.extend(_top_table(top_new))
    lines.append("")
    lines.extend(_duplicate_section(top_duplicates))
    lines.append("")
    lines.extend(_details_section(top_new))
    lines.append("")
    lines.extend(_product_direction_section(top_new, keywords_config))
    lines.append("")
    lines.extend(_mvp_section(top_new))
    lines.append("")
    lines.extend(_trend_keywords_section(all_items, keywords_config))
    lines.append("")
    lines.extend(_source_index_section(all_items))
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_report(path: Path, markdown: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown, encoding="utf-8")


def _today_conclusions(
    top_new: list[dict[str, Any]],
    all_items: list[dict[str, Any]],
    keywords_config: dict[str, Any],
    errors: list[dict[str, Any]],
) -> list[str]:
    lines = ["## 1. 今日结论", ""]
    if not all_items:
        lines.append("- 今天没有成功采集到可分析条目，请查看 `logs/scanner.log`。")
        return lines

    type_counts: dict[str, int] = defaultdict(int)
    source_counts: dict[str, int] = defaultdict(int)
    for item in all_items:
        type_counts[item.get("type", "未分类")] += 1
        source_counts[item.get("source", "未知来源")] += 1

    top_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    top_sources = sorted(source_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    trend_terms = keyword_frequency(all_items, keywords_config)[:5]

    if top_new:
        best = top_new[0]
        lines.append(f"- 今日最高优先级线索是 [{markdown_escape(best.get('product_name'))}]({best.get('url')})，评分 {best.get('score')}，类型为 {best.get('type')}。")
    else:
        lines.append("- 今日没有达到阈值的新线索；可查看后面的重复关注区和原始来源索引。")
    if top_types:
        lines.append("- 类型分布靠前：" + "、".join(f"{name} {count} 条" for name, count in top_types) + "。")
    if trend_terms:
        lines.append("- 高频关键词：" + "、".join(f"{term}({count})" for term, count in trend_terms) + "。")
    if top_sources:
        lines.append("- 采集量较高来源：" + "、".join(f"{name} {count} 条" for name, count in top_sources) + "。")
    if errors:
        lines.append(f"- 有 {len(errors)} 个站点/抓取器失败，已写入日志；报告不为失败站点补造内容。")
    return lines[:7]


def _top_table(items: list[dict[str, Any]]) -> list[str]:
    lines = [
        "## 2. 今日 Top 10 产品 / 项目",
        "",
    ]
    if not items:
        lines.append("今日没有新的高分条目。")
        return lines

    lines.extend(
        [
            "| 排名 | 名称 | 来源 | 类型 | 分数 | 一句话概括 | 链接 |",
            "|---|---|---|---|---:|---|---|",
        ]
    )
    for idx, item in enumerate(items, 1):
        lines.append(
            "| {rank} | {name} | {source} | {type} | {score} | {summary} | [打开]({url}) |".format(
                rank=idx,
                name=markdown_escape(item.get("product_name")),
                source=markdown_escape(item.get("source")),
                type=markdown_escape(item.get("type")),
                score=item.get("score", 0),
                summary=markdown_escape(truncate(item.get("one_liner", ""), 90)),
                url=item.get("url", ""),
            )
        )
    return lines


def _duplicate_section(items: list[dict[str, Any]]) -> list[str]:
    lines = ["## 2.1 重复出现但仍值得关注", ""]
    if not items:
        lines.append("今天没有达到重复关注阈值的旧条目。")
        return lines

    lines.extend(
        [
            "| 名称 | 来源 | 分数 | 重复次数 | 为什么仍值得看 | 链接 |",
            "|---|---|---:|---:|---|---|",
        ]
    )
    for item in items:
        lines.append(
            "| {name} | {source} | {score} | {times_seen} | {why} | [打开]({url}) |".format(
                name=markdown_escape(item.get("product_name")),
                source=markdown_escape(item.get("source")),
                score=item.get("score", 0),
                times_seen=item.get("times_seen", 1),
                why=markdown_escape(truncate(item.get("why_interesting", ""), 100)),
                url=item.get("url", ""),
            )
        )
    return lines


def _details_section(items: list[dict[str, Any]]) -> list[str]:
    lines = ["## 3. 重点灵感详解", ""]
    if not items:
        lines.append("暂无新的重点灵感。")
        return lines

    for idx, item in enumerate(items, 1):
        lines.extend(
            [
                f"### {idx}. {item.get('product_name')}",
                "",
                f"- 来源：{item.get('source')} / {item.get('source_section') or '默认'}",
                f"- 链接：{item.get('url')}",
                f"- 类型：{item.get('type')}",
                f"- 一句话概括：{item.get('one_liner')}",
                f"- 目标用户：{item.get('target_user')}",
                f"- 核心痛点：{item.get('pain_point')}",
                f"- 为什么值得关注：{item.get('why_interesting')}",
                f"- 可复刻方向：{item.get('replication_fit')}",
                f"- 可垂直化方向：{item.get('verticalization')}",
                f"- iOS / Mac / Chrome / Web 延展：{item.get('extension_ideas')}",
                f"- 商业化方式：{item.get('commercialization')}",
                f"- 实现难度：{item.get('difficulty')}",
                f"- 风险点：{item.get('risk')}",
                f"- 推荐分数：{item.get('score')} / 100（{item.get('priority')}）",
                "",
            ]
        )
    return lines


def _product_direction_section(items: list[dict[str, Any]], keywords_config: dict[str, Any]) -> list[str]:
    lines = ["## 4. 适合我做的产品方向", ""]
    if not items:
        lines.append("今天没有足够的新线索生成产品方向。")
        return lines

    seed_names = "、".join(item.get("product_name", "") for item in items[:3])
    directions = [
        {
            "name": "Mobile Dev Agent Brief",
            "user": "iOS / Flutter 独立开发者",
            "scene": f"从 {seed_names} 这类线索延伸，聚焦移动端开发任务拆解、代码审查和发布前检查。",
            "mvp": "输入需求或 PR 链接，输出任务拆解、风险清单、测试点和发布检查清单。",
            "v1": "先做 Web/CLI，支持手动粘贴需求和 GitHub 链接，生成 Markdown 报告。",
            "tech": "Python/FastAPI 或 Node.js + OpenAI/Claude API；后续封装 Mac 菜单栏或 Xcode 辅助工具。",
            "channel": "V2EX iDev、掘金 iOS、GitHub、少数派效率工作流文章。",
            "monetization": "订阅制 Pro、一次性买断 Mac App、团队版检查模板。",
            "why": "贴合你的 iOS、Swift、Flutter、移动端架构和 AI 需求拆解经验。",
        },
        {
            "name": "Indie Tool Radar",
            "user": "独立开发者、产品经理、开发者工具爱好者",
            "scene": "每天追踪 AI 工具、开源项目、Show HN 和 Product Hunt，自动沉淀可复刻机会。",
            "mvp": "关键词订阅、评分、日报、重复热度和 Notion/Markdown 导出。",
            "v1": "复用当前扫描器，加一个 Web 看板和收藏/备注字段。",
            "tech": "Python 抓取 + SQLite + 静态 HTML/Next.js 看板。",
            "channel": "Indie Hackers、V2EX 分享创造、X/Twitter、少数派。",
            "monetization": "付费订阅、垂直行业报告、私有数据源配置。",
            "why": "这是当前任务的直接产品化版本，MVP 成本低且可长期积累数据资产。",
        },
        {
            "name": "Chrome Opportunity Clipper",
            "user": "经常浏览产品、开源项目和工具站的独立开发者",
            "scene": "看到一个网页后，一键提取痛点、目标用户、可复刻方向和评分。",
            "mvp": "Chrome 插件采集标题/URL/正文片段，调用本地或云端评分规则，写入 Markdown/Notion。",
            "v1": "先做纯本地插件 + JSON 导出，再接入 Notion API。",
            "tech": "Chrome Extension Manifest V3 + TypeScript + 可选后端评分 API。",
            "channel": "Chrome Web Store、V2EX 分享创造、Product Hunt。",
            "monetization": "免费基础版，高级同步/AI 分析/团队库订阅。",
            "why": "贴合你的 Chrome 插件、Notion 工作流和个人效率工具偏好。",
        },
        {
            "name": "Open Source Mobile Stack Watcher",
            "user": "移动端架构师、iOS/Flutter 技术负责人",
            "scene": "从 GitHub Trending、HelloGitHub、OSSInsight 中筛出移动端与 AI 工具链变化。",
            "mvp": "Swift/Flutter/React Native 项目监控、趋势评分、风险提示、替代库建议。",
            "v1": "先按语言和关键词抓 GitHub Trending，生成周报和收藏库。",
            "tech": "GitHub HTML/API + SQLite + Markdown 报告；后续做 Mac/iOS 客户端。",
            "channel": "GitHub、掘金、SegmentFault、移动开发社群。",
            "monetization": "专业版监控、团队技术雷达、咨询报告。",
            "why": "与移动端架构经验高度匹配，也容易形成差异化。",
        },
    ]

    for direction in directions[:5]:
        lines.extend(
            [
                f"### {direction['name']}",
                "",
                f"- 产品名称建议：{direction['name']}",
                f"- 目标用户：{direction['user']}",
                f"- 核心场景：{direction['scene']}",
                f"- MVP 功能：{direction['mvp']}",
                f"- 第一版可以怎么做：{direction['v1']}",
                f"- 技术实现建议：{direction['tech']}",
                f"- 获客渠道：{direction['channel']}",
                f"- 变现方式：{direction['monetization']}",
                f"- 为什么适合我：{direction['why']}",
                "",
            ]
        )
    return lines


def _mvp_section(items: list[dict[str, Any]]) -> list[str]:
    lines = ["## 5. 可以立刻执行的 MVP", ""]
    if not items:
        lines.append("今天没有足够的新线索选择 MVP。")
        return lines

    seed = items[0]
    name = f"{seed.get('product_name')} Insight Clipper"
    lines.extend(
        [
            f"- MVP 名称：{name}",
            f"- 目标用户：{seed.get('target_user')}",
            f"- 一句话价值主张：把类似「{seed.get('product_name')}」的公开产品线索自动转成可执行的独立开发机会。",
            "- 首屏功能：输入 URL 或选择当天扫描条目，立即得到评分、痛点、复刻方向和 MVP 建议。",
            "- 核心流程：采集链接 -> 提取标题/摘要 -> 关键词评分 -> 生成结构化机会卡片 -> 收藏/导出。",
            "- 数据结构：items(id, title, url, source, summary, score, type, first_seen, last_seen, notes, status)。",
            "- 技术栈建议：Python 抓取与评分 + SQLite/JSON 缓存 + Markdown 报告；后续加 FastAPI/Next.js 看板。",
            "- 3 天版本：完成本地 CLI、配置化站点、日报输出和缓存去重。",
            "- 7 天版本：增加 Web 看板、收藏、备注、Notion/Markdown 导出和失败重试面板。",
            "- 30 天版本：接入 LLM 深度分析、个性化关键词订阅、趋势曲线、团队共享和付费墙。",
        ]
    )
    return lines


def _trend_keywords_section(items: list[dict[str, Any]], keywords_config: dict[str, Any]) -> list[str]:
    lines = ["## 6. 今日趋势关键词", ""]
    frequencies = keyword_frequency(items, keywords_config)
    if not frequencies:
        lines.append("暂无明显高频关键词。")
        return lines
    lines.append(", ".join(f"{term}({count})" for term, count in frequencies[:20]))
    return lines


def _source_index_section(items: list[dict[str, Any]]) -> list[str]:
    lines = ["## 7. 原始来源索引", ""]
    if not items:
        lines.append("暂无原始来源。")
        return lines

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        grouped[item.get("source", "未知来源")].append(item)

    for source in sorted(grouped):
        lines.append(f"### {source}")
        lines.append("")
        for item in grouped[source][:50]:
            marker = "新" if item.get("is_new") else f"重复 x{item.get('times_seen', 1)}"
            title = normalize_space(item.get("title", "Untitled"))
            lines.append(f"- [{title}]({item.get('url')}) - {marker} / {item.get('score', 0)}")
        lines.append("")
    return lines
