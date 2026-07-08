from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dateutil import parser as date_parser


CITY_HINTS = [
    "远程",
    "深圳",
    "广州",
    "杭州",
    "上海",
    "北京",
    "全国",
    "成都",
    "武汉",
    "南京",
    "苏州",
    "厦门",
    "珠海",
    "海外",
]


def parse_payloads(
    payloads: list[dict[str, Any]],
    keywords_config: dict[str, Any],
    target_companies_config: dict[str, Any],
    max_items_per_source: int = 80,
) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    for payload in payloads:
        source = payload["source"]
        source_type = source.get("source_type", "html")
        if source_type == "markdown" or "text/plain" in payload.get("content_type", ""):
            parsed = parse_markdown_payload(payload, keywords_config, target_companies_config)
        else:
            parsed = parse_html_payload(payload, keywords_config, target_companies_config, max_items_per_source)
        jobs.extend(parsed[:max_items_per_source])
    return jobs


def parse_html_payload(
    payload: dict[str, Any],
    keywords_config: dict[str, Any],
    target_companies_config: dict[str, Any],
    max_items: int,
) -> list[dict[str, Any]]:
    source = payload["source"]
    html = payload.get("content", "")
    base_url = payload.get("final_url") or source.get("url", "")
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    anchors = soup.find_all("a", href=True)
    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    mobile_terms = keywords_config.get("core", []) + keywords_config.get("roles", [])
    for anchor in anchors:
        title = normalize_text(anchor.get_text(" ", strip=True))
        if not title:
            continue
        href = urljoin(base_url, anchor.get("href", ""))
        if is_navigation_link(title, href):
            continue
        if href in seen_urls:
            continue
        seen_urls.add(href)

        parent_text = ""
        for parent in anchor.parents:
            if parent.name not in {"article", "li", "tr", "div", "section"}:
                continue
            candidate_text = normalize_text(parent.get_text(" ", strip=True))
            if 0 < len(candidate_text) <= 900:
                parent_text = candidate_text
                break
        combined = normalize_text(" ".join([title, parent_text, source.get("company", ""), source.get("name", "")]))
        title_has_mobile_term = contains_any(title, mobile_terms)
        local_has_mobile_term = contains_any(parent_text, mobile_terms)
        relaxed_source = source.get("is_search_engine") or source.get("category") in {
            "技术社区/内推",
            "远程/兼职/外包",
        }
        if not title_has_mobile_term and not (relaxed_source and local_has_mobile_term):
            continue

        if not looks_like_job(combined, keywords_config):
            continue

        job = build_job(
            raw_title=title,
            raw_text=combined,
            url=href,
            source=source,
            target_companies_config=target_companies_config,
        )
        if job:
            candidates.append(job)
        if len(candidates) >= max_items:
            break

    return candidates


def parse_markdown_payload(
    payload: dict[str, Any],
    keywords_config: dict[str, Any],
    target_companies_config: dict[str, Any],
) -> list[dict[str, Any]]:
    source = payload["source"]
    base_url = payload.get("final_url") or source.get("url", "")
    jobs: list[dict[str, Any]] = []
    for line in payload.get("content", "").splitlines():
        clean_line = normalize_text(line)
        if not looks_like_job(clean_line, keywords_config):
            continue
        link_match = re.search(r"\[([^\]]+)\]\(([^)]+)\)", line)
        if link_match:
            title = normalize_text(link_match.group(1))
            url = urljoin(base_url, link_match.group(2))
        else:
            title = clean_line[:120]
            url = base_url
        job = build_job(
            raw_title=title,
            raw_text=clean_line,
            url=url,
            source=source,
            target_companies_config=target_companies_config,
        )
        if job:
            jobs.append(job)
    return jobs


def build_job(
    raw_title: str,
    raw_text: str,
    url: str,
    source: dict[str, Any],
    target_companies_config: dict[str, Any],
) -> dict[str, Any] | None:
    title = clean_title(raw_title, raw_text)
    if not title:
        return None

    source_company = source.get("company", "")
    company = source_company or extract_company(raw_text, target_companies_config)
    city = extract_city(raw_text)
    remote = contains_any(raw_text, ["远程", "远程办公", "全职远程", "可远程", "居家办公", "Remote", "WFH", "不限地点"])
    salary = extract_salary(raw_text)
    published_at, updated_at = extract_dates(raw_text)
    keywords = extract_keywords(raw_text)
    source_category = source.get("category", "")

    return {
        "company": company or "未知公司",
        "title": title,
        "city": city or ("远程" if remote else "未知"),
        "remote": remote,
        "salary": salary,
        "experience": extract_experience(raw_text),
        "source": source.get("name", ""),
        "source_category": source_category,
        "url": url,
        "source_links": [url],
        "published_at": published_at,
        "updated_at": updated_at,
        "keywords": keywords,
        "raw_text": raw_text[:1200],
        "fetched_from": source.get("url", ""),
        "is_official": source_category == "公司官网职位页",
        "is_referral": any(token in raw_text for token in ["内推", "推荐", "refer", "referral"]),
        "is_search_engine": bool(source.get("is_search_engine")),
    }


def looks_like_job(text: str, keywords_config: dict[str, Any]) -> bool:
    if not text or contains_any(text, keywords_config.get("negative_filters", [])):
        return False
    has_mobile_term = contains_any(text, keywords_config.get("core", []) + keywords_config.get("roles", []))
    if not has_mobile_term:
        return False
    if contains_any(text, ["招聘网", "人才网", "找工作", "职位大全", "招聘频道", "网站地图"]):
        return False
    return True


def is_navigation_link(title: str, href: str) -> bool:
    bad_title_terms = [
        "首页",
        "登录",
        "注册",
        "App下载",
        "APP下载",
        "关于我们",
        "帮助中心",
        "招聘网",
        "人才网",
        "找工作",
        "城市招聘",
        "职位大全",
        "网站地图",
        "意见反馈",
        "隐私政策",
        "用户协议",
    ]
    if contains_any(title, bad_title_terms):
        return True
    bad_href_parts = ["/city-", "/career/", "/about", "/help", "/privacy", "/terms", "/login", "/register"]
    lowered = href.lower()
    return any(part in lowered for part in bad_href_parts)


def clean_title(raw_title: str, raw_text: str) -> str:
    title = normalize_text(raw_title)
    title = re.sub(r"^[\-\s|·•#\d.]+", "", title)
    if len(title) < 2:
        title = normalize_text(raw_text)[:80]
    if len(title) > 90:
        title = title[:90].rstrip() + "..."
    return title


def extract_company(text: str, target_companies_config: dict[str, Any]) -> str:
    for company in target_companies_config.get("companies", []):
        aliases = [company.get("name", "")] + company.get("aliases", [])
        if contains_any(text, aliases):
            return company.get("name", "")

    patterns = [
        r"公司[:：]\s*([\u4e00-\u9fa5A-Za-z0-9·（）()_\-]{2,30})",
        r"([\u4e00-\u9fa5A-Za-z0-9·（）()_\-]{2,30})\s*(?:招聘|内推|社招)",
        r"(?:加入|join)\s+([\u4e00-\u9fa5A-Za-z0-9·（）()_\-]{2,30})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            value = normalize_text(match.group(1))
            invalid_company_terms = [
                "岗位",
                "职位",
                "招聘",
                "内推",
                "工程师",
                "正在",
                "查看",
                "申请",
                "发布",
                "本科",
                "大专",
                "硕士",
                "博士",
                "学历",
                "经验",
            ]
            if not contains_any(value, invalid_company_terms):
                return value
    return ""


def extract_city(text: str) -> str:
    found = [city for city in CITY_HINTS if city in text]
    if not found:
        return ""
    if "远程" in found:
        return "远程"
    return " / ".join(dict.fromkeys(found[:3]))


def extract_salary(text: str) -> str:
    patterns = [
        r"(\d{1,3})\s*[kK]\s*[-~到]\s*(\d{1,3})\s*[kK](?:\s*[·xX*]\s*\d{1,2})?",
        r"(\d{1,3})\s*[-~到]\s*(\d{1,3})\s*[kK]",
        r"(\d{1,3})\s*[kK]\+?",
        r"月薪[:：]?\s*(\d{1,3})\s*[-~到]\s*(\d{1,3})\s*[千kK]",
        r"年薪[:：]?\s*(\d{2,4})\s*[-~到]\s*(\d{2,4})\s*万",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return normalize_text(match.group(0))
    return "未知"


def extract_experience(text: str) -> str:
    patterns = [
        r"\d+\s*[-到~]\s*\d+\s*年",
        r"\d+\s*年(?:以上|经验)?",
        r"经验不限",
        r"不限经验",
        r"资深",
        r"高级",
        r"专家",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return normalize_text(match.group(0))
    return "未知"


def extract_dates(text: str) -> tuple[str, str]:
    parsed = parse_date_from_text(text)
    if parsed:
        return parsed, parsed
    return "时间未知", "时间未知"


def parse_date_from_text(text: str) -> str:
    now = datetime.now()
    if re.search(r"刚刚|今天|今日|小时前|分钟前", text):
        return now.date().isoformat()
    if "昨天" in text:
        return (now - timedelta(days=1)).date().isoformat()

    rel_match = re.search(r"(\d+)\s*天前", text)
    if rel_match:
        return (now - timedelta(days=int(rel_match.group(1)))).date().isoformat()

    date_patterns = [
        r"20\d{2}[-/.年]\d{1,2}[-/.月]\d{1,2}",
        r"\d{1,2}[-/.月]\d{1,2}(?:日)?",
    ]
    for pattern in date_patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        raw = match.group(0).replace("年", "-").replace("月", "-").replace("日", "")
        try:
            if raw.count("-") == 1 or raw.count("/") == 1 or raw.count(".") == 1:
                raw = f"{now.year}-{raw}"
            return date_parser.parse(raw, fuzzy=True).date().isoformat()
        except (ValueError, OverflowError):
            continue
    return ""


def extract_keywords(text: str) -> list[str]:
    interesting = [
        "Objective-C",
        "ObjC",
        "Swift",
        "SwiftUI",
        "UIKit",
        "Flutter",
        "Dart",
        "iOS",
        "客户端",
        "移动端",
        "架构",
        "组件化",
        "模块化",
        "性能优化",
        "稳定性",
        "启动优化",
        "内存优化",
        "音视频",
        "IM",
        "WebSocket",
        "长连接",
        "蓝牙",
        "IoT",
        "智能硬件",
        "影像",
        "图片处理",
        "AI剪辑",
        "AI Native App",
        "SDK",
        "CI/CD",
        "远程",
        "深圳",
    ]
    return [term for term in interesting if term.lower() in text.lower()]


def contains_any(text: str, terms: list[str]) -> bool:
    lowered = text.lower()
    return any(term and term.lower() in lowered for term in terms)


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()
