from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timedelta
from typing import Any


def prepare_jobs(
    jobs: list[dict[str, Any]],
    keywords_config: dict[str, Any],
    scoring_rules: dict[str, Any],
    target_companies_config: dict[str, Any],
    seen_cache: dict[str, Any],
    run_date: date,
    include_stale: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    filtered = [
        job
        for job in jobs
        if not is_must_filter(job, keywords_config)
        and (include_stale or is_recent_or_unknown(job, run_date, days=3))
    ]
    deduped = dedupe_jobs(filtered)
    next_seen_cache = update_seen_metadata(deduped, seen_cache, run_date)

    scored: list[dict[str, Any]] = []
    for job in deduped:
        score_job(job, keywords_config, scoring_rules, target_companies_config, run_date)
        scored.append(job)

    scored.sort(key=lambda item: item.get("score", 0), reverse=True)
    return scored, next_seen_cache


def dedupe_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    for job in jobs:
        key = dedupe_key(job)
        if key not in groups:
            groups[key] = job.copy()
            groups[key]["source_links"] = list(dict.fromkeys(job.get("source_links", [job.get("url", "")])))
            groups[key]["sources"] = [job.get("source", "")]
            groups[key]["duplicate_sources"] = 1
            continue

        current = groups[key]
        current["source_links"] = list(
            dict.fromkeys(current.get("source_links", []) + job.get("source_links", [job.get("url", "")]))
        )
        current["sources"] = list(dict.fromkeys(current.get("sources", []) + [job.get("source", "")]))
        current["source"] = " / ".join([source for source in current["sources"] if source])
        current["duplicate_sources"] = len(current["sources"])
        current["keywords"] = sorted(set(current.get("keywords", []) + job.get("keywords", [])))
        current["raw_text"] = (current.get("raw_text", "") + " " + job.get("raw_text", ""))[:1800]
        if current.get("company") == "未知公司" and job.get("company") != "未知公司":
            current["company"] = job.get("company", "")
        if current.get("salary") == "未知" and job.get("salary") != "未知":
            current["salary"] = job.get("salary", "")
        if current.get("city") == "未知" and job.get("city") != "未知":
            current["city"] = job.get("city", "")
        if current.get("published_at") == "时间未知" and job.get("published_at") != "时间未知":
            current["published_at"] = job.get("published_at", "")
            current["updated_at"] = job.get("updated_at", "")
        current["is_official"] = bool(current.get("is_official") or job.get("is_official"))
        current["is_referral"] = bool(current.get("is_referral") or job.get("is_referral"))
    return list(groups.values())


def update_seen_metadata(
    jobs: list[dict[str, Any]],
    seen_cache: dict[str, Any],
    run_date: date,
) -> dict[str, Any]:
    next_cache = dict(seen_cache)
    today = run_date.isoformat()
    active_keys: set[str] = set()
    for job in jobs:
        key = stable_job_key(job)
        active_keys.add(key)
        record = next_cache.get(key, {})
        seen_count = int(record.get("seen_count", 0)) + 1
        first_seen = record.get("first_seen", today)
        next_cache[key] = {
            "first_seen": first_seen,
            "last_seen": today,
            "seen_count": seen_count,
            "company": job.get("company", ""),
            "title": job.get("title", ""),
            "city": job.get("city", ""),
            "salary": job.get("salary", ""),
            "url": job.get("url", ""),
        }
        job["seen_key"] = key
        job["first_seen"] = first_seen
        job["seen_count"] = seen_count

    for key, record in list(next_cache.items()):
        last_seen = record.get("last_seen", today)
        try:
            if key not in active_keys and date.fromisoformat(last_seen) < run_date - timedelta(days=45):
                del next_cache[key]
        except ValueError:
            continue

    return next_cache


def score_job(
    job: dict[str, Any],
    keywords_config: dict[str, Any],
    scoring_rules: dict[str, Any],
    target_companies_config: dict[str, Any],
    run_date: date,
) -> None:
    weights = scoring_rules.get("weights", {})
    bonuses = scoring_rules.get("bonuses", {})
    penalties = scoring_rules.get("penalties", {})
    thresholds = scoring_rules.get("thresholds", {})
    text = job_text(job)

    risk_flags: list[str] = []
    match_reasons: list[str] = []
    score = 0

    tech_matches = unique_matches(text, keywords_config.get("core", []))
    score += min(weights.get("technical_match", 25), len(tech_matches) * 4)
    if tech_matches:
        match_reasons.append("技术关键词匹配：" + "、".join(tech_matches[:8]))

    seniority_terms = ["高级", "资深", "专家", "架构", "负责人", "Leader", "lead", "基础架构"]
    seniority_hits = unique_matches(text, seniority_terms + keywords_config.get("roles", []))
    score += min(weights.get("seniority_match", 15), len(seniority_hits) * 5)
    if seniority_hits:
        match_reasons.append("级别匹配：" + "、".join(seniority_hits[:4]))

    if job.get("remote"):
        score += weights.get("location_match", 15)
        match_reasons.append("地点匹配：远程")
    elif "深圳" in job.get("city", "") or contains_any(text, keywords_config.get("shenzhen", [])):
        score += min(weights.get("location_match", 15), 12)
        match_reasons.append("地点匹配：深圳")
    elif contains_any(text, keywords_config.get("target_cities", [])):
        score += min(weights.get("location_match", 15), 8)

    salary_floor = salary_floor_k(job.get("salary", ""))
    if salary_floor >= thresholds.get("high_salary_k", 30):
        score += weights.get("salary", 10)
        match_reasons.append("薪资达到 30K+")
    elif salary_floor >= thresholds.get("low_salary_k", 20):
        score += 6
    elif salary_floor > 0:
        score += 2
    else:
        score += 4

    business_hits = unique_matches(text, keywords_config.get("business", []))
    score += min(weights.get("business_match", 10), len(business_hits) * 4)
    if business_hits:
        match_reasons.append("业务方向匹配：" + "、".join(business_hits[:5]))

    if job.get("is_official"):
        score += weights.get("company_quality", 10)
        match_reasons.append("来源为公司官网")
    elif is_target_company(job.get("company", ""), text, target_companies_config):
        score += 8
        match_reasons.append("目标公司相关")
    else:
        score += 4

    authenticity = weights.get("jd_authenticity", 10)
    if job.get("company") == "未知公司":
        authenticity -= 4
        risk_flags.append("公司名未知")
    if len(job.get("raw_text", "")) < 80:
        authenticity -= 3
        risk_flags.append("岗位描述偏短")
    if job.get("salary") == "未知":
        authenticity -= 1
    score += max(0, authenticity)

    recency = recency_days(job, run_date)
    if recency == 0:
        score += weights.get("urgency", 5)
    elif recency is not None and recency <= 3:
        score += 3
    else:
        score += 1

    if job.get("remote") and contains_any(text, ["全职", "full-time", "full time"]):
        score += bonuses.get("remote_full_time", 15)
    elif job.get("remote"):
        score += 8

    if "深圳" in job.get("city", "") or contains_any(text, keywords_config.get("shenzhen", [])):
        score += bonuses.get("shenzhen", 12)
    if contains_all(text, ["Flutter", "iOS"]):
        score += bonuses.get("flutter_ios_hybrid", 12)
    if contains_any(text, ["Objective-C", "ObjC"]) and "swift" in text.lower():
        score += bonuses.get("objc_and_swift", 8)
    if contains_any(text, ["移动端架构", "客户端架构", "负责人", "Leader", "基础架构"]):
        score += bonuses.get("mobile_architecture_or_lead", 12)
    if business_hits:
        score += bonuses.get("target_business", 10)
    if salary_floor >= thresholds.get("high_salary_k", 30):
        score += bonuses.get("salary_over_30k", 8)
    if job.get("is_official"):
        score += bonuses.get("official_career_site", 10)
    if job.get("is_referral"):
        score += bonuses.get("referral_link", 8)
    if recency == 0:
        score += bonuses.get("published_within_24h", 10)
    elif recency is not None and recency <= 3:
        score += bonuses.get("published_within_3d", 5)
    elif recency is None:
        score += penalties.get("unknown_time", -5)
        risk_flags.append("更新时间未知")

    if contains_any(text, ["外包", "驻场"]):
        score += penalties.get("outsourcing_onsite", -20)
        risk_flags.append("外包/驻场风险")
    if salary_floor and salary_floor < thresholds.get("low_salary_k", 20):
        score += penalties.get("salary_under_20k", -15)
        risk_flags.append("薪资低于 20K")
    if pure_android(text):
        score += penalties.get("android_only", -15)
        risk_flags.append("更像 Android 岗")
    if contains_any(text, ["初级Flutter", "Flutter初级", "Flutter 实习", "实习生"]):
        score += penalties.get("junior_flutter_only", -15)
        risk_flags.append("偏初级")
    if len(job.get("raw_text", "")) < 80:
        score += penalties.get("vague_description", -10)
    if contains_any(text, ["猎头", "不透露公司", "某大厂", "某公司"]):
        score += penalties.get("headhunter_hidden_company", -10)
        risk_flags.append("猎头/公司信息不透明")
    if int(job.get("seen_count", 1)) >= thresholds.get("long_term_refresh_seen_count", 4):
        score += penalties.get("long_term_refresh", -10)
        risk_flags.append("长期重复刷新")
    if salary_floor and salary_floor < thresholds.get("low_salary_k", 20) and len(tech_matches) >= 6:
        score += penalties.get("low_salary_mixed_requirements", -15)
        risk_flags.append("要求过杂但薪资低")
    if contains_any(text, ["大小周", "996", "高强度加班", "抗压"]):
        score += penalties.get("heavy_overtime", -10)
        risk_flags.append("加班强度风险")
    if job.get("duplicate_sources", 1) > 1:
        score += 5
        match_reasons.append("多平台重复出现，可能真实在招")
    if job.get("is_search_engine"):
        risk_flags.append("搜索结果线索，需要打开原始页核验")

    score = max(0, min(100, round(score)))
    job["score"] = score
    job["match_reason"] = "；".join(match_reasons[:5]) or "命中 iOS/Flutter 相关关键词，需人工核验 JD。"
    job["risk_flags"] = sorted(set(risk_flags))
    job["recommend_action"] = recommend_action(score, job["risk_flags"])


def is_recent_or_unknown(job: dict[str, Any], run_date: date, days: int = 3) -> bool:
    recency = recency_days(job, run_date)
    return recency is None or recency <= days


def recency_days(job: dict[str, Any], run_date: date) -> int | None:
    for field in ("updated_at", "published_at"):
        value = job.get(field, "")
        if not value or value == "时间未知":
            continue
        try:
            return max(0, (run_date - date.fromisoformat(value[:10])).days)
        except ValueError:
            continue
    return None


def is_must_filter(job: dict[str, Any], keywords_config: dict[str, Any]) -> bool:
    text = job_text(job)
    if contains_any(text, keywords_config.get("negative_filters", [])):
        return True
    if pure_android(text):
        return True
    if contains_any(text, ["纯前端", "Web前端"]) and not contains_any(text, ["iOS", "Flutter", "客户端", "移动端"]):
        return True
    return False


def pure_android(text: str) -> bool:
    return contains_any(text, ["Android", "安卓"]) and not contains_any(
        text, ["iOS", "IOS", "Swift", "Objective-C", "ObjC", "Flutter", "客户端", "移动端"]
    )


def recommend_action(score: int, risk_flags: list[str]) -> str:
    if score >= 85 and not {"外包/驻场风险", "猎头/公司信息不透明"} & set(risk_flags):
        return "今天优先投递"
    if score >= 70:
        return "今天核验后投递"
    if score >= 55:
        return "加入观察清单"
    return "不建议投递"


def salary_floor_k(salary: str) -> int:
    if not salary or salary == "未知":
        return 0
    nums = [int(num) for num in re.findall(r"\d{1,4}", salary)]
    if not nums:
        return 0
    if "年薪" in salary or "万" in salary and max(nums) > 80:
        return max(1, min(nums) // 12)
    return min(nums)


def is_target_company(company: str, text: str, target_companies_config: dict[str, Any]) -> bool:
    combined = (company + " " + text).lower()
    for item in target_companies_config.get("companies", []):
        aliases = [item.get("name", "")] + item.get("aliases", [])
        if any(alias and alias.lower() in combined for alias in aliases):
            return True
    return False


def dedupe_key(job: dict[str, Any]) -> str:
    important = [
        normalize_key(job.get("company", "")),
        normalize_key(job.get("title", "")),
        normalize_key(job.get("city", "")),
        normalize_key(job.get("salary", "")),
    ]
    key = "|".join(important)
    if key.count("|") >= 3 and len(key.replace("|", "")) >= 8:
        return key
    return stable_job_key(job)


def stable_job_key(job: dict[str, Any]) -> str:
    raw = "|".join(
        [
            normalize_key(job.get("company", "")),
            normalize_key(job.get("title", "")),
            normalize_key(job.get("city", "")),
            normalize_key(job.get("salary", "")),
            normalize_key(job.get("url", "").split("?")[0]),
        ]
    )
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def normalize_key(value: str) -> str:
    return re.sub(r"[\s\-_/|｜:：,.，。()（）【】\[\]]+", "", (value or "").lower())


def job_text(job: dict[str, Any]) -> str:
    return " ".join(
        str(job.get(field, ""))
        for field in [
            "company",
            "title",
            "city",
            "salary",
            "experience",
            "source",
            "source_category",
            "raw_text",
        ]
    )


def unique_matches(text: str, terms: list[str]) -> list[str]:
    lowered = text.lower()
    matches = [term for term in terms if term and term.lower() in lowered]
    return list(dict.fromkeys(matches))


def contains_any(text: str, terms: list[str]) -> bool:
    lowered = text.lower()
    return any(term and term.lower() in lowered for term in terms)


def contains_all(text: str, terms: list[str]) -> bool:
    lowered = text.lower()
    return all(term.lower() in lowered for term in terms)
