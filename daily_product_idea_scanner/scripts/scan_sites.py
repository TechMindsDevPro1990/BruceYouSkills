from __future__ import annotations

import logging
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .extract_items import parse_html, parse_rss
from .utils import normalize_space


class SiteScanner:
    def __init__(self, request_config: dict[str, Any], logger: logging.Logger):
        self.request_config = request_config
        self.logger = logger
        self.timeout = int(request_config.get("timeout_seconds", 20))
        self.retry_times = int(request_config.get("retry_times", 1))
        self.delay_seconds = float(request_config.get("delay_seconds", 1.2))
        self.headers = {
            "User-Agent": request_config.get(
                "user_agent",
                "DailyProductIdeaScanner/1.0 (+local personal research)",
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    def scan_all(
        self,
        sites: list[dict[str, Any]],
        limit_sites: set[str] | None = None,
        max_items_per_site: int | None = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        all_items: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        for site in sites:
            if not site.get("enabled", True):
                continue
            if limit_sites and site["id"] not in limit_sites:
                continue

            site_items, site_errors = self.scan_site(site, max_items_per_site=max_items_per_site)
            all_items.extend(site_items)
            errors.extend(site_errors)

        return all_items, errors

    def scan_site(
        self,
        site: dict[str, Any],
        max_items_per_site: int | None = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        site_items: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        for fetcher in site.get("fetchers", []):
            if max_items_per_site is not None and len(site_items) >= max_items_per_site:
                break
            try:
                self.logger.info("Scanning %s - %s", site["name"], fetcher.get("name", fetcher.get("url")))
                content = self._fetch(fetcher["url"])
                if not content:
                    continue

                if fetcher.get("type") == "rss":
                    items = parse_rss(content, site, fetcher)
                elif fetcher.get("type") == "html":
                    items = parse_html(content.decode("utf-8", errors="replace"), site, fetcher)
                else:
                    raise ValueError(f"Unsupported fetcher type: {fetcher.get('type')}")

                if max_items_per_site is not None:
                    remaining = max_items_per_site - len(site_items)
                    items = items[:remaining]
                site_items.extend(items)
                self.logger.info("Collected %s items from %s - %s", len(items), site["name"], fetcher.get("name", ""))
            except Exception as exc:  # noqa: BLE001 - each fetcher must fail independently.
                error = {
                    "site_id": site.get("id"),
                    "site": site.get("name"),
                    "fetcher": fetcher.get("name", ""),
                    "url": fetcher.get("url", ""),
                    "error": normalize_space(str(exc)),
                }
                errors.append(error)
                self.logger.exception(
                    "Failed scanning %s - %s (%s)",
                    site.get("name"),
                    fetcher.get("name", ""),
                    fetcher.get("url", ""),
                )
            finally:
                time.sleep(self.delay_seconds)

        return _dedupe_site_items(site_items), errors

    def _fetch(self, url: str) -> bytes:
        last_exc: Exception | None = None
        for attempt in range(self.retry_times + 1):
            try:
                request = Request(url, headers=self.headers)
                with urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - configured public URLs only.
                    status = getattr(response, "status", 200)
                    if status >= 400:
                        raise RuntimeError(f"HTTP {status}")
                    return response.read()
            except HTTPError as exc:
                last_exc = exc
                if exc.code in {403, 429}:
                    self.logger.warning("HTTP %s from %s; skipping retry", exc.code, url)
                    break
                if attempt < self.retry_times:
                    sleep_seconds = min(5, 1 + attempt * 2)
                    self.logger.warning("Retrying %s after error: %s", url, exc)
                    time.sleep(sleep_seconds)
            except (URLError, TimeoutError, OSError, RuntimeError) as exc:
                last_exc = exc
                if attempt < self.retry_times:
                    sleep_seconds = min(5, 1 + attempt * 2)
                    self.logger.warning("Retrying %s after error: %s", url, exc)
                    time.sleep(sleep_seconds)
        raise RuntimeError(f"request failed: {last_exc}") from last_exc


def _dedupe_site_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in items:
        key = item.get("url", "").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result
