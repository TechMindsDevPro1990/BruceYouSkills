from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from .analyze_ideas import analyze_items
from .generate_report import generate_markdown_report, write_report
from .scan_sites import SiteScanner
from .utils import (
    ARCHIVE_DIR,
    CACHE_FILE,
    CONFIG_DIR,
    DAILY_DIR,
    ensure_dirs,
    load_json,
    now_iso,
    save_json_atomic,
    setup_logging,
    stable_item_id,
    today_string,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scan public product/tool sites and generate a daily idea report.")
    parser.add_argument("--date", default=today_string(), help="Report date in YYYY-MM-DD. Defaults to today in Asia/Shanghai.")
    parser.add_argument("--limit-sites", default="", help="Comma-separated site ids for testing, e.g. v2ex,github_trending.")
    parser.add_argument("--max-items-per-site", type=int, default=None, help="Optional cap used for quick local tests.")
    parser.add_argument("--no-update-cache", action="store_true", help="Generate report without writing seen_items cache.")
    parser.add_argument("--verbose", action="store_true", help="Print debug logs to terminal.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ensure_dirs()
    logger = setup_logging(verbose=args.verbose)
    logger.info("Starting daily product idea scan for %s", args.date)

    sites_config = load_json(CONFIG_DIR / "sites.json", default={})
    keywords_config = load_json(CONFIG_DIR / "keywords.json", default={})
    scoring_rules = load_json(CONFIG_DIR / "scoring_rules.json", default={})
    cache = load_json(CACHE_FILE, default={"version": 1, "items": {}})

    sites = sites_config.get("sites", [])
    limit_sites = {part.strip() for part in args.limit_sites.split(",") if part.strip()} or None

    scanner = SiteScanner(sites_config.get("request", {}), logger)
    raw_items, errors = scanner.scan_all(
        sites,
        limit_sites=limit_sites,
        max_items_per_site=args.max_items_per_site,
    )
    logger.info("Collected %s raw items with %s fetch errors", len(raw_items), len(errors))

    analyzed_items = analyze_items(raw_items, keywords_config, scoring_rules)
    prepared_items = _apply_cache(analyzed_items, cache)

    min_score = int(scoring_rules.get("min_report_score", 35))
    duplicate_min_score = int(scoring_rules.get("duplicate_min_score", 55))
    new_items = [
        item
        for item in prepared_items
        if item.get("is_new") and item.get("score", 0) >= min_score
    ]
    duplicate_items = [
        item
        for item in prepared_items
        if not item.get("is_new") and item.get("score", 0) >= duplicate_min_score
    ]

    report = generate_markdown_report(
        report_date=args.date,
        new_items=new_items,
        duplicate_items=duplicate_items,
        all_items=prepared_items,
        keywords_config=keywords_config,
        scoring_rules=scoring_rules,
        errors=errors,
    )

    report_path = DAILY_DIR / f"{args.date}_product_ideas.md"
    _archive_existing_report(report_path)
    write_report(report_path, report)
    logger.info("Report written to %s", report_path)

    if not args.no_update_cache:
        _update_cache(prepared_items, cache)
        save_json_atomic(CACHE_FILE, cache)
        logger.info("Cache updated: %s", CACHE_FILE)
    else:
        logger.info("Cache update skipped by --no-update-cache")

    if errors:
        logger.warning("%s fetchers failed; see logs/scanner.log for details", len(errors))

    print(f"Report: {report_path}")
    print(f"New high-signal items: {len(new_items)}")
    print(f"Duplicate high-signal items: {len(duplicate_items)}")
    print(f"Fetch errors: {len(errors)}")
    return 0


def _apply_cache(items: list[dict[str, Any]], cache: dict[str, Any]) -> list[dict[str, Any]]:
    seen_items = cache.setdefault("items", {})
    result = []
    current_seen: set[str] = set()

    for item in items:
        item_id = stable_item_id(item)
        if item_id in current_seen:
            continue
        current_seen.add(item_id)

        cached = seen_items.get(item_id)
        enriched = dict(item)
        enriched["id"] = item_id
        enriched["is_new"] = cached is None
        enriched["first_seen"] = cached.get("first_seen") if cached else None
        enriched["last_seen"] = now_iso()
        enriched["times_seen"] = int(cached.get("times_seen", 0)) + 1 if cached else 1
        result.append(enriched)

    return sorted(result, key=lambda x: x.get("score", 0), reverse=True)


def _update_cache(items: list[dict[str, Any]], cache: dict[str, Any]) -> None:
    cache["version"] = 1
    cache["updated_at"] = now_iso()
    seen_items = cache.setdefault("items", {})

    for item in items:
        item_id = item["id"]
        cached = seen_items.get(item_id, {})
        first_seen = cached.get("first_seen") or now_iso()
        seen_items[item_id] = {
            "title": item.get("title"),
            "url": item.get("url"),
            "source": item.get("source"),
            "first_seen": first_seen,
            "last_seen": now_iso(),
            "times_seen": item.get("times_seen", 1),
            "last_score": item.get("score", 0),
            "last_type": item.get("type", ""),
        }


def _archive_existing_report(report_path: Path) -> None:
    if not report_path.exists():
        return
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_path = ARCHIVE_DIR / f"{report_path.stem}_{stamp}{report_path.suffix}"
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(report_path), str(archive_path))


if __name__ == "__main__":
    raise SystemExit(main())
