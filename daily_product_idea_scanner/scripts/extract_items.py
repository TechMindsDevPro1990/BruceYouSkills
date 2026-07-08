from __future__ import annotations

from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
import re
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

from .utils import canonicalize_url, normalize_space, strip_html_text, unique_keep_order


SKIP_LINK_PARTS = (
    "/login",
    "/signup",
    "/register",
    "/about",
    "/privacy",
    "/terms",
    "/advertise",
    "/tag/",
    "/tags/",
    "/topics/",
    "/users/",
    "javascript:",
    "mailto:",
)


class AnchorExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: list[dict[str, str]] = []
        self._current: dict[str, Any] | None = None
        self._depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): value or "" for key, value in attrs}
        if tag.lower() == "a" and attrs_dict.get("href"):
            self._current = {"href": attrs_dict.get("href", ""), "text_parts": []}
            self._depth = 1
        elif self._current is not None:
            self._depth += 1

    def handle_data(self, data: str) -> None:
        if self._current is not None:
            self._current["text_parts"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._current is None:
            return
        self._depth -= 1
        if tag.lower() == "a" or self._depth <= 0:
            text = normalize_space(unescape(" ".join(self._current.get("text_parts", []))))
            self.anchors.append({"href": self._current.get("href", ""), "text": text})
            self._current = None
            self._depth = 0


def parse_rss(content: bytes, site: dict[str, Any], fetcher: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError:
        return items

    entries = [node for node in root.iter() if _local_name(node.tag) in {"item", "entry"}]
    for entry in entries[: fetcher.get("max_items", 30)]:
        title = normalize_space(_child_text(entry, "title"))
        link = normalize_space(_entry_link(entry))
        if not title or not link:
            continue

        summary = strip_html_text(
            _child_text(entry, "summary")
            or _child_text(entry, "description")
            or _child_text(entry, "content")
            or _child_text(entry, "encoded")
        )
        published_at = _entry_datetime(_child_text(entry, "published") or _child_text(entry, "updated") or _child_text(entry, "pubDate"))
        tags = [
            normalize_space(category.get("term") or "".join(category.itertext()))
            for category in entry
            if _local_name(category.tag) == "category"
        ]

        items.append(
            _base_item(
                site=site,
                fetcher=fetcher,
                title=title,
                url=link,
                summary=summary,
                published_at=published_at,
                tags=tags,
            )
        )

    return _dedupe_items(items)


def parse_html(html: str, site: dict[str, Any], fetcher: dict[str, Any]) -> list[dict[str, Any]]:
    parser = fetcher.get("parser")
    if parser == "github_trending":
        return parse_github_trending(html, site, fetcher)
    if parser == "hacker_news":
        return parse_hacker_news(html, site, fetcher)
    return parse_generic_html(html, site, fetcher)


def parse_github_trending(html: str, site: dict[str, Any], fetcher: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    article_blocks = re.findall(
        r"<article\b[^>]*class=[\"'][^\"']*Box-row[^\"']*[\"'][^>]*>(.*?)</article>",
        html,
        flags=re.I | re.S,
    )

    for block in article_blocks:
        if len(items) >= fetcher.get("max_items", 30):
            break
        link_match = re.search(r"<h2\b.*?<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", block, flags=re.I | re.S)
        if not link_match:
            continue
        href = link_match.group(1)
        title = strip_html_text(link_match.group(2)).replace(" / ", "/").replace(" ", "")
        if not title or not href:
            continue
        parsed = urlparse(urljoin(fetcher["url"], href))
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) != 2:
            continue

        description_match = re.search(r"<p\b[^>]*>(.*?)</p>", block, flags=re.I | re.S)
        description = strip_html_text(description_match.group(1)) if description_match else "GitHub Trending repository"
        language_match = re.search(r'itemprop=["\']programmingLanguage["\'][^>]*>(.*?)</span>', block, flags=re.I | re.S)
        language = strip_html_text(language_match.group(1)) if language_match else ""
        stars_today_match = re.search(r"([0-9,]+\s+stars\s+today)", strip_html_text(block), flags=re.I)
        stars_today = stars_today_match.group(1) if stars_today_match else ""

        items.append(
            _base_item(
                site=site,
                fetcher=fetcher,
                title=title,
                url=urljoin(fetcher["url"], href),
                summary=description,
                tags=unique_keep_order(["GitHub Trending", language, stars_today]),
            )
        )

    return _dedupe_items(items)


def parse_hacker_news(html: str, site: dict[str, Any], fetcher: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    story_blocks = re.findall(
        r"(<tr\b[^>]*class=[\"']athing[^\"']*[\"'][^>]*>.*?</tr>\s*<tr\b[^>]*>.*?</tr>)",
        html,
        flags=re.I | re.S,
    )

    for block in story_blocks:
        if len(items) >= fetcher.get("max_items", 30):
            break
        title_match = re.search(r"<span\b[^>]*class=[\"']titleline[\"'][^>]*>\s*<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", block, flags=re.I | re.S)
        if not title_match:
            title_match = re.search(r"<a\b[^>]*class=[\"']storylink[\"'][^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", block, flags=re.I | re.S)
        if not title_match:
            continue
        href = title_match.group(1)
        title = strip_html_text(title_match.group(2))
        if not title or not href:
            continue
        if not _looks_like_hn_story(title, href):
            continue
        outbound_url = urljoin(fetcher["url"], href)
        item_id_match = re.search(r"<tr\b[^>]*class=[\"']athing[^\"']*[\"'][^>]*id=[\"']([^\"']+)[\"']", block, flags=re.I)
        item_id = item_id_match.group(1) if item_id_match else ""
        comments_url = f"https://news.ycombinator.com/item?id={item_id}" if item_id else outbound_url
        subtext = strip_html_text(re.sub(r"^.*?</tr>\s*<tr\b[^>]*>", "", block, flags=re.I | re.S))
        tags = unique_keep_order([fetcher.get("name", ""), "Hacker News"])

        items.append(
            _base_item(
                site=site,
                fetcher=fetcher,
                title=title,
                url=comments_url,
                summary=f"Outbound: {outbound_url}. {subtext}",
                tags=tags,
            )
        )

    return _dedupe_items(items)


def parse_generic_html(html: str, site: dict[str, Any], fetcher: dict[str, Any]) -> list[dict[str, Any]]:
    anchors = _extract_anchors(html)
    href_patterns = _selector_href_patterns(fetcher.get("selectors") or [])
    max_items = int(fetcher.get("max_items", 30))
    items: list[dict[str, Any]] = []

    for anchor in anchors:
        if len(items) >= max_items:
            break
        title = normalize_space(anchor.get("text", ""))
        href = normalize_space(anchor.get("href", ""))
        if href_patterns and not any(pattern in href for pattern in href_patterns):
            continue
        if not _looks_like_content_link(title, href):
            continue

        url = urljoin(fetcher["url"], href)
        if not _is_http_url(url):
            continue

        items.append(
            _base_item(
                site=site,
                fetcher=fetcher,
                title=title,
                url=url,
                summary=f"{site.get('name', '')} / {fetcher.get('name', '')}",
                tags=[fetcher.get("name", "")],
            )
        )

    return _dedupe_items(items)


def _base_item(
    site: dict[str, Any],
    fetcher: dict[str, Any],
    title: str,
    url: str,
    summary: str = "",
    published_at: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "title": normalize_space(title),
        "url": canonicalize_url(urljoin(fetcher.get("url", site.get("homepage", "")), url)),
        "summary": normalize_space(summary),
        "published_at": published_at,
        "tags": unique_keep_order(tags or []),
        "source_id": site["id"],
        "source": site["name"],
        "source_homepage": site.get("homepage", ""),
        "source_section": fetcher.get("name", ""),
        "language": site.get("language", ""),
    }


def _entry_datetime(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value).isoformat()
    except Exception:
        pass
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
    except Exception:
        pass
    return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child_text(entry: Any, child_name: str) -> str:
    for child in list(entry):
        if _local_name(child.tag) == child_name:
            return normalize_space("".join(child.itertext()))
    return ""


def _entry_link(entry: Any) -> str:
    for child in list(entry):
        if _local_name(child.tag) != "link":
            continue
        href = normalize_space(child.attrib.get("href", ""))
        text = normalize_space("".join(child.itertext()))
        return href or text
    return ""


def _looks_like_content_link(title: str, href: str) -> bool:
    if not title or not href:
        return False
    if len(title) < 4 or len(title) > 180:
        return False
    low_href = href.lower()
    low_title = title.lower()
    if any(part in low_href for part in SKIP_LINK_PARTS):
        return False
    if low_title in {"home", "login", "sign up", "pricing", "docs", "about", "more", "首页", "登录", "注册", "更多"}:
        return False
    return True


def _is_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _looks_like_hn_story(title: str, href: str) -> bool:
    low_title = title.lower()
    low_href = href.lower()
    if low_title in {"more", "past", "comments", "discuss", "hide", "favorite", "login", "new", "threads"}:
        return False
    if low_href.startswith(("news", "newest", "front", "show", "ask", "jobs", "submit", "login", "from?")):
        return False
    if low_href.startswith("item?id="):
        return False
    return _looks_like_content_link(title, href)


def _extract_anchors(html: str) -> list[dict[str, str]]:
    parser = AnchorExtractor()
    parser.feed(html)
    parser.close()
    return parser.anchors


def _selector_href_patterns(selectors: list[str]) -> list[str]:
    patterns: list[str] = []
    for selector in selectors:
        patterns.extend(re.findall(r'href\*=["\\\']([^"\\\']+)["\\\']', selector))
    return unique_keep_order(patterns)


def _dedupe_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in items:
        key = item["url"].lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result
