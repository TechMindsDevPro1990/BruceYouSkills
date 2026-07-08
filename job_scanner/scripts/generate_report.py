from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any


def write_outputs(
    run_date: date,
    jobs: list[dict[str, Any]],
    source_status: dict[str, Any],
    output_dir: Path,
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    md_path = output_dir / f"{run_date.isoformat()}_iOS机会日报.md"
    json_path = output_dir / f"{run_date.isoformat()}_iOS机会日报.json"

    md_path.write_text(generate_markdown(run_date, jobs, source_status), encoding="utf-8")
    json_path.write_text(
        json.dumps(
            {
                "date": run_date.isoformat(),
                "jobs": [json_job(job) for job in jobs],
                "source_status": source_status,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return md_path, json_path


def generate_markdown(run_date: date, jobs: list[dict[str, Any]], source_status: dict[str, Any]) -> str:
    top_jobs = jobs[:10]
    top_three = jobs[:3]
    remote_jobs = [job for job in jobs if job.get("remote")][:20]
    shenzhen_jobs = [job for job in jobs if "深圳" in job.get("city", "") or "深圳" in job.get("raw_text", "")][:20]
    official_jobs = [job for job in jobs if job.get("is_official")][:20]
    community_jobs = [
        job
        for job in jobs
        if any(token in job.get("source_category", "") for token in ["技术社区", "远程/兼职"])
        or job.get("is_referral")
    ][:20]
    risky_jobs = [
        job
        for job in jobs
        if job.get("score", 0) < 55 or job.get("risk_flags")
    ][:20]

    lines: list[str] = [f"# iOS机会日报 - {run_date.isoformat()}", ""]
    lines.extend(["## 1. 今日结论", ""])
    for conclusion in build_conclusions(jobs, source_status):
        lines.append(f"- {conclusion}")
    lines.append("")

    lines.extend(["## 2. 今日 Top 10 岗位", ""])
    lines.extend(
        table(
            ["排名", "分数", "公司", "岗位", "城市/远程", "薪资", "来源", "更新时间", "推荐动作"],
            [
                [
                    str(index),
                    str(job.get("score", 0)),
                    job.get("company", ""),
                    link(job.get("title", ""), job.get("url", "")),
                    job.get("city", "未知"),
                    job.get("salary", "未知"),
                    job.get("source", ""),
                    job.get("updated_at", "时间未知"),
                    job.get("recommend_action", ""),
                ]
                for index, job in enumerate(top_jobs, start=1)
            ],
        )
    )
    lines.append("")

    lines.extend(["## 3. 最推荐投递 Top 3", ""])
    if top_three:
        for index, job in enumerate(top_three, start=1):
            lines.extend(render_top_job(index, job))
    else:
        lines.append("今天没有抓到可推荐岗位。")
    lines.append("")

    lines.extend(["## 4. 远程机会", ""])
    lines.extend(
        table(
            ["公司", "岗位", "薪资", "技术栈", "来源", "链接", "匹配度"],
            [
                [
                    job.get("company", ""),
                    job.get("title", ""),
                    job.get("salary", ""),
                    "、".join(job.get("keywords", [])[:6]),
                    job.get("source", ""),
                    link("打开", job.get("url", "")),
                    str(job.get("score", 0)),
                ]
                for job in remote_jobs
            ],
        )
    )
    lines.append("")

    lines.extend(["## 5. 深圳机会", ""])
    lines.extend(
        table(
            ["公司", "岗位", "薪资", "技术栈", "来源", "链接", "匹配度"],
            [
                [
                    job.get("company", ""),
                    job.get("title", ""),
                    job.get("salary", ""),
                    "、".join(job.get("keywords", [])[:6]),
                    job.get("source", ""),
                    link("打开", job.get("url", "")),
                    str(job.get("score", 0)),
                ]
                for job in shenzhen_jobs
            ],
        )
    )
    lines.append("")

    lines.extend(["## 6. 公司官网新岗位", ""])
    lines.extend(
        table(
            ["公司", "岗位", "城市", "更新时间", "链接", "是否适合"],
            [
                [
                    job.get("company", ""),
                    job.get("title", ""),
                    job.get("city", ""),
                    job.get("updated_at", ""),
                    link("打开", job.get("url", "")),
                    "是" if job.get("score", 0) >= 70 else "待核验",
                ]
                for job in official_jobs
            ],
        )
    )
    lines.append("")

    lines.extend(["## 7. 内推 / 社区机会", ""])
    lines.extend(
        table(
            ["来源", "公司", "岗位", "联系方式/内推方式", "风险判断", "链接"],
            [
                [
                    job.get("source", ""),
                    job.get("company", ""),
                    job.get("title", ""),
                    "见原帖",
                    "、".join(job.get("risk_flags", [])) or "低",
                    link("打开", job.get("url", "")),
                ]
                for job in community_jobs
            ],
        )
    )
    lines.append("")

    lines.extend(["## 8. 可疑 / 低质量岗位", ""])
    lines.extend(
        table(
            ["公司/来源", "岗位", "原因", "链接"],
            [
                [
                    job.get("company", "") + " / " + job.get("source", ""),
                    job.get("title", ""),
                    "、".join(job.get("risk_flags", [])) or f"分数较低：{job.get('score', 0)}",
                    link("打开", job.get("url", "")),
                ]
                for job in risky_jobs
            ],
        )
    )
    lines.append("")

    lines.extend(["## 9. 今日新增关键词", ""])
    keyword_counts = Counter(keyword for job in jobs for keyword in job.get("keywords", []))
    if keyword_counts:
        for keyword, _ in keyword_counts.most_common(10):
            lines.append(f"- {keyword}")
    else:
        lines.append("- 今天没有足够岗位可提取新关键词。")
    lines.append("")

    lines.extend(["## 10. 明日搜索建议", ""])
    for suggestion in tomorrow_suggestions(jobs, source_status):
        lines.append(f"- {suggestion}")
    lines.append("")

    lines.extend(["## 抓取状态摘要", ""])
    lines.extend(render_status_summary(source_status))
    lines.append("")
    return "\n".join(lines)


def build_conclusions(jobs: list[dict[str, Any]], source_status: dict[str, Any]) -> list[str]:
    ok_count = sum(1 for item in source_status.get("sources", {}).values() if item.get("status") == "ok")
    failed_count = sum(1 for item in source_status.get("sources", {}).values() if item.get("status") != "ok")
    remote_count = sum(1 for job in jobs if job.get("remote"))
    shenzhen_count = sum(1 for job in jobs if "深圳" in job.get("city", "") or "深圳" in job.get("raw_text", ""))
    official_count = sum(1 for job in jobs if job.get("is_official"))
    strong = [job for job in jobs if job.get("score", 0) >= 80]
    conclusions = [
        f"本次成功抓取 {ok_count} 个来源，{failed_count} 个来源失败或被拦截，失败项已写入 source_status。",
        f"共筛出 {len(jobs)} 条 iOS / Flutter 相关机会，其中远程 {remote_count} 条，深圳 {shenzhen_count} 条，官网来源 {official_count} 条。",
    ]
    if strong:
        names = "、".join(f"{job.get('company')} - {job.get('title')}" for job in strong[:3])
        conclusions.append(f"今天优先核验：{names}。")
    else:
        conclusions.append("今天暂未出现 80 分以上强匹配岗位，建议重点核验官网和内推来源。")
    if remote_count:
        conclusions.append("远程机会需要额外检查是否全职、是否外包驻场以及薪资是否明确。")
    if shenzhen_count:
        conclusions.append("深圳机会优先关注智能硬件、影像、AI、音视频和客户端架构方向。")
    return conclusions[:5]


def render_top_job(index: int, job: dict[str, Any]) -> list[str]:
    return [
        f"### {index}. {job.get('company', '')} - {job.get('title', '')}",
        "",
        f"- 分数：{job.get('score', 0)}",
        f"- 来源：{job.get('source', '')}",
        f"- 原始链接：{job.get('url', '')}",
        f"- 城市：{job.get('city', '')}",
        f"- 薪资：{job.get('salary', '')}",
        f"- 工作方式：{'远程' if job.get('remote') else '现场/未说明'}",
        f"- 技术关键词：{'、'.join(job.get('keywords', [])[:10]) or '待核验'}",
        f"- JD 摘要：{job.get('raw_text', '')[:220]}",
        f"- 为什么适合我：{job.get('match_reason', '')}",
        f"- 风险点：{'、'.join(job.get('risk_flags', [])) or '暂未发现明显风险'}",
        f"- 建议投递话术：你好，我长期从事 iOS / Flutter / 移动端架构相关工作，关注性能优化、稳定性治理、组件化和混编落地。看到该岗位与我的经验匹配，希望进一步沟通岗位职责和团队情况。",
        f"- 是否建议今天投递：{'是' if job.get('score', 0) >= 70 else '否'}",
        "",
    ]


def tomorrow_suggestions(jobs: list[dict[str, Any]], source_status: dict[str, Any]) -> list[str]:
    suggestions = []
    if sum(1 for job in jobs if job.get("remote")) < 3:
        suggestions.append("加强“全职远程 iOS / Flutter / 客户端架构”关键词，并重点看 V2EX、GitHub 远程仓库和电鸭。")
    if sum(1 for job in jobs if "深圳" in job.get("city", "") or "深圳" in job.get("raw_text", "")) < 5:
        suggestions.append("加强“深圳 南山 智能硬件 iOS / Flutter / 音视频 / AI App”组合搜索。")
    if any(item.get("status") != "ok" for item in source_status.get("sources", {}).values()):
        suggestions.append("对失败的动态招聘站点改用官网职位页、RSS、sitemap 或手动搜索结果补充。")
    suggestions.append("优先复查官网来源岗位，确认 JD 更新时间、部门和投递入口。")
    return suggestions[:5]


def render_status_summary(source_status: dict[str, Any]) -> list[str]:
    rows = []
    for source_id, item in sorted(source_status.get("sources", {}).items()):
        if item.get("status") == "ok":
            continue
        rows.append(
            [
                source_id,
                item.get("name", ""),
                item.get("status", ""),
                item.get("reason", "") or "",
                item.get("notes", ""),
            ]
        )
    if not rows:
        return ["所有来源本次均抓取成功。"]
    return table(["来源 ID", "名称", "状态", "原因", "备注"], rows)


def table(headers: list[str], rows: list[list[str]]) -> list[str]:
    escaped_headers = [escape_cell(item) for item in headers]
    lines = [
        "| " + " | ".join(escaped_headers) + " |",
        "| " + " | ".join("---:" if header in {"分数", "排名", "匹配度"} else "---" for header in headers) + " |",
    ]
    if not rows:
        lines.append("| " + " | ".join("无" if index == 0 else "" for index, _ in enumerate(headers)) + " |")
        return lines
    for row in rows:
        padded = row + [""] * (len(headers) - len(row))
        lines.append("| " + " | ".join(escape_cell(str(item)) for item in padded[: len(headers)]) + " |")
    return lines


def link(label: str, url: str) -> str:
    if not url:
        return escape_cell(label)
    safe_label = escape_cell(label or "打开")
    safe_url = url.replace(")", "%29").replace(" ", "%20")
    return f"[{safe_label}]({safe_url})"


def escape_cell(value: str) -> str:
    return (value or "").replace("|", "\\|").replace("\n", " ").strip()


def json_job(job: dict[str, Any]) -> dict[str, Any]:
    return {
        "company": job.get("company", ""),
        "title": job.get("title", ""),
        "city": job.get("city", ""),
        "remote": bool(job.get("remote")),
        "salary": job.get("salary", ""),
        "experience": job.get("experience", ""),
        "source": job.get("source", ""),
        "url": job.get("url", ""),
        "source_links": job.get("source_links", [job.get("url", "")]),
        "published_at": job.get("published_at", ""),
        "updated_at": job.get("updated_at", ""),
        "keywords": job.get("keywords", []),
        "score": job.get("score", 0),
        "match_reason": job.get("match_reason", ""),
        "risk_flags": job.get("risk_flags", []),
        "recommend_action": job.get("recommend_action", ""),
    }
