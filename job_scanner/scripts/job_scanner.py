from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

from fetch_sources import fetch_all_sources
from generate_report import write_outputs
from parse_jobs import parse_payloads
from score_jobs import prepare_jobs


ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
CACHE_DIR = ROOT / "cache"
OUTPUT_DIR = ROOT / "output" / "jobs"
LOG_DIR = ROOT / "logs"


def main() -> int:
    args = parse_args()
    run_date = parse_run_date(args.date)
    logger = setup_logger()

    sites_config = load_json(CONFIG_DIR / "sites.json")
    keywords_config = load_json(CONFIG_DIR / "keywords.json")
    target_companies_config = load_json(CONFIG_DIR / "target_companies.json")
    scoring_rules = load_json(CONFIG_DIR / "scoring_rules.json")
    seen_cache = load_json(CACHE_DIR / "seen_jobs.json", default={})

    logger.info("Starting daily iOS job scan for %s", run_date.isoformat())
    payloads, source_status = fetch_all_sources(
        sites_config,
        target_companies_config,
        logger,
        limit=args.limit_sources,
    )

    max_items = int(sites_config.get("request", {}).get("max_items_per_source", 80))
    parsed_jobs = parse_payloads(payloads, keywords_config, target_companies_config, max_items_per_source=max_items)
    jobs, next_seen_cache = prepare_jobs(
        parsed_jobs,
        keywords_config,
        scoring_rules,
        target_companies_config,
        seen_cache,
        run_date,
        include_stale=args.include_stale,
    )

    if args.dry_run:
        print(
            json.dumps(
                {
                    "date": run_date.isoformat(),
                    "sources_ok": sum(
                        1 for item in source_status.get("sources", {}).values() if item.get("status") == "ok"
                    ),
                    "sources_failed": sum(
                        1 for item in source_status.get("sources", {}).values() if item.get("status") != "ok"
                    ),
                    "parsed_jobs": len(parsed_jobs),
                    "scored_jobs": len(jobs),
                    "top_jobs": [
                        {
                            "score": job.get("score"),
                            "company": job.get("company"),
                            "title": job.get("title"),
                            "source": job.get("source"),
                            "url": job.get("url"),
                        }
                        for job in jobs[:5]
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        logger.info("Dry run finished: %s parsed, %s scored", len(parsed_jobs), len(jobs))
        return 0

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (CACHE_DIR / "source_status.json").write_text(
        json.dumps(source_status, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (CACHE_DIR / "seen_jobs.json").write_text(
        json.dumps(next_seen_cache, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    md_path, json_path = write_outputs(run_date, jobs, source_status, OUTPUT_DIR)

    logger.info("Finished scan: %s parsed, %s scored", len(parsed_jobs), len(jobs))
    logger.info("Markdown report: %s", md_path)
    logger.info("JSON report: %s", json_path)
    print(f"Markdown report: {md_path}")
    print(f"JSON report: {json_path}")
    print(f"Jobs scored: {len(jobs)}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Daily iOS / Flutter job scanner")
    parser.add_argument("--date", help="Report date, default: today. Format: YYYY-MM-DD")
    parser.add_argument("--limit-sources", type=int, help="Only fetch first N sources. Useful for quick verification.")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and score without writing reports/cache.")
    parser.add_argument("--include-stale", action="store_true", help="Include jobs older than 3 days if a date is detected.")
    return parser.parse_args()


def parse_run_date(value: str | None) -> date:
    if not value:
        return date.today()
    return datetime.strptime(value, "%Y-%m-%d").date()


def setup_logger() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("job_scanner")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    file_handler = logging.FileHandler(LOG_DIR / "job_scanner.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stderr)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    return logger


def load_json(path: Path, default: Any | None = None) -> Any:
    if default is None:
        default = {}
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON file: {path}: {exc}") from exc


if __name__ == "__main__":
    raise SystemExit(main())
