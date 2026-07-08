from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode

import requests


def build_sources(
    sites_config: dict[str, Any],
    target_companies_config: dict[str, Any],
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Return configured sources plus one conservative search-engine query per target company."""
    sources = [source.copy() for source in sites_config.get("sources", []) if source.get("enabled", True)]

    search_config = target_companies_config.get("search_engine", {})
    if search_config.get("enabled", True):
        provider = search_config.get("provider", "duckduckgo_html")
        template = search_config.get("query_template", "{company} iOS Flutter 客户端 招聘")
        max_companies = int(search_config.get("max_companies_per_run", 24))
        companies = target_companies_config.get("companies", [])[:max_companies]
        for company in companies:
            company_name = company.get("name", "").strip()
            if not company_name:
                continue
            query = template.format(company=company_name)
            if provider == "duckduckgo_html":
                url = "https://duckduckgo.com/html/?" + urlencode({"q": query})
            else:
                url = "https://duckduckgo.com/html/?" + urlencode({"q": query})
            sources.append(
                {
                    "id": "company_search_" + _slug(company_name),
                    "name": company_name + " 搜索引擎",
                    "category": "目标公司搜索",
                    "source_type": "html",
                    "url": url,
                    "company": company_name,
                    "is_search_engine": True,
                    "notes": "通过公开搜索结果补充公司官网/招聘平台线索。",
                }
            )

    if limit is not None:
        return sources[: max(0, limit)]
    return sources


def fetch_all_sources(
    sites_config: dict[str, Any],
    target_companies_config: dict[str, Any],
    logger,
    limit: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    request_config = sites_config.get("request", {})
    timeout = int(request_config.get("timeout_seconds", 20))
    delay = float(request_config.get("delay_seconds", 1.0))
    user_agent = request_config.get("user_agent", "DailyIOSJobScanner/1.0")

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.5",
        }
    )

    payloads: list[dict[str, Any]] = []
    status: dict[str, Any] = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "sources": {},
    }

    sources = build_sources(sites_config, target_companies_config, limit=limit)
    for index, source in enumerate(sources, start=1):
        source_id = source.get("id") or f"source_{index}"
        url = source.get("url", "")
        started = time.monotonic()
        logger.info("Fetching %s: %s", source_id, url)

        if not url:
            status["sources"][source_id] = _source_status(source, "failed", "missing_url", 0, None, 0)
            continue

        try:
            response = session.get(url, timeout=timeout, allow_redirects=True)
            elapsed_ms = int((time.monotonic() - started) * 1000)
            content_type = response.headers.get("content-type", "")
            text = response.text if response.ok else ""

            if response.ok and text.strip():
                payloads.append(
                    {
                        "source": source,
                        "content": text,
                        "content_type": content_type,
                        "fetched_at": datetime.now(timezone.utc).isoformat(),
                        "final_url": response.url,
                    }
                )
                status["sources"][source_id] = _source_status(
                    source,
                    "ok",
                    None,
                    response.status_code,
                    response.url,
                    elapsed_ms,
                    content_length=len(text),
                )
            else:
                reason = f"http_{response.status_code}"
                status["sources"][source_id] = _source_status(
                    source,
                    "failed",
                    reason,
                    response.status_code,
                    response.url,
                    elapsed_ms,
                    content_length=len(text),
                )
                logger.warning("Source %s failed: %s", source_id, reason)
        except requests.RequestException as exc:
            elapsed_ms = int((time.monotonic() - started) * 1000)
            status["sources"][source_id] = _source_status(
                source,
                "failed",
                type(exc).__name__,
                0,
                None,
                elapsed_ms,
                error=str(exc)[:300],
            )
            logger.warning("Source %s exception: %s", source_id, exc)

        if index < len(sources) and delay > 0:
            time.sleep(delay)

    return payloads, status


def _source_status(
    source: dict[str, Any],
    status: str,
    reason: str | None,
    http_status: int,
    final_url: str | None,
    elapsed_ms: int,
    content_length: int = 0,
    error: str | None = None,
) -> dict[str, Any]:
    data = {
        "name": source.get("name", ""),
        "category": source.get("category", ""),
        "url": source.get("url", ""),
        "status": status,
        "reason": reason,
        "http_status": http_status,
        "final_url": final_url,
        "elapsed_ms": elapsed_ms,
        "content_length": content_length,
        "notes": source.get("notes", ""),
    }
    if error:
        data["error"] = error
    return data


def _slug(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in value).strip("_")
