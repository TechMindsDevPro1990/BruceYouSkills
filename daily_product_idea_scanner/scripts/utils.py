from __future__ import annotations

import hashlib
from html import unescape
import json
import logging
from logging.handlers import RotatingFileHandler
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from zoneinfo import ZoneInfo


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT_DIR / "config"
OUTPUT_DIR = ROOT_DIR / "output"
DAILY_DIR = OUTPUT_DIR / "daily"
ARCHIVE_DIR = OUTPUT_DIR / "archive"
CACHE_DIR = ROOT_DIR / "cache"
LOG_DIR = ROOT_DIR / "logs"
CACHE_FILE = CACHE_DIR / "seen_items.json"
DEFAULT_TIMEZONE = "Asia/Shanghai"


TRACKING_QUERY_PREFIXES = ("utm_",)
TRACKING_QUERY_KEYS = {
    "ref",
    "ref_src",
    "source",
    "fbclid",
    "gclid",
    "igshid",
    "mc_cid",
    "mc_eid",
}


def ensure_dirs() -> None:
    for path in (DAILY_DIR, ARCHIVE_DIR, CACHE_DIR, LOG_DIR):
        path.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default: Any | None = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    tmp_path.replace(path)


def setup_logging(verbose: bool = False) -> logging.Logger:
    ensure_dirs()
    logger = logging.getLogger("daily_product_idea_scanner")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        LOG_DIR / "scanner.log",
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG if verbose else logging.INFO)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger


def now_iso(tz_name: str = DEFAULT_TIMEZONE) -> str:
    return datetime.now(ZoneInfo(tz_name)).isoformat(timespec="seconds")


def today_string(tz_name: str = DEFAULT_TIMEZONE) -> str:
    return datetime.now(ZoneInfo(tz_name)).strftime("%Y-%m-%d")


def normalize_space(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def strip_html_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    return normalize_space(unescape(text))


def canonicalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if not parsed.scheme or not parsed.netloc:
        return url.strip()

    query_items = []
    for key, value in parse_qsl(parsed.query, keep_blank_values=True):
        low_key = key.lower()
        if low_key in TRACKING_QUERY_KEYS or any(low_key.startswith(prefix) for prefix in TRACKING_QUERY_PREFIXES):
            continue
        query_items.append((key, value))

    clean_path = parsed.path.rstrip("/") or "/"
    clean_query = urlencode(query_items, doseq=True)
    cleaned = parsed._replace(path=clean_path, query=clean_query, fragment="")
    return urlunparse(cleaned)


def stable_item_id(item: dict[str, Any]) -> str:
    url = canonicalize_url(str(item.get("url") or ""))
    title = normalize_space(str(item.get("title") or "")).lower()
    source = str(item.get("source_id") or "")
    raw = url if url else f"{source}:{title}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def clamp(value: float, lower: int = 0, upper: int = 100) -> int:
    return int(max(lower, min(upper, round(value))))


def unique_keep_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        normalized = normalize_space(value)
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(normalized)
    return result


def markdown_escape(value: Any) -> str:
    text = normalize_space(str(value or ""))
    return text.replace("|", "\\|")


def truncate(value: str, max_len: int = 180) -> str:
    text = normalize_space(value)
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"
