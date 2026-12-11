#!/usr/bin/env python3
"""Generate a static, attributed cybersecurity news roundup from RSS feeds."""

from __future__ import annotations

import email.utils
import html
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = ROOT / "news.html"
MAX_FEED_BYTES = 2_000_000
MAX_ITEMS_PER_FEED = 5
MAX_ITEMS = 15
FEEDS = (
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/"),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews"),
    ("KrebsOnSecurity", "https://krebsonsecurity.com/feed/"),
)
USER_AGENT = "0DayNovaNewsRoundup/1.0 (+https://github.com/CypherionX/0daynova)"
ITEMS_START = "<!-- NEWS_ITEMS_START -->"
ITEMS_END = "<!-- NEWS_ITEMS_END -->"
SCHEMA_START = "<!-- NEWS_SCHEMA_START -->"
SCHEMA_END = "<!-- NEWS_SCHEMA_END -->"
UPDATED_START = "<!-- NEWS_UPDATED_START -->"
UPDATED_END = "<!-- NEWS_UPDATED_END -->"


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def plain_text(value: str) -> str:
    parser = TextExtractor()
    parser.feed(html.unescape(value))
    parser.close()
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def child_text(element: ET.Element, *names: str) -> str:
    for name in names:
        for child in element.iter():
            if local_name(child.tag) == name.lower():
                value = "".join(child.itertext()).strip()
                if value:
                    return value
    return ""


def safe_https_url(value: str) -> str:
    candidate = html.unescape(value.strip())
    parsed = urlsplit(candidate)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return ""
    return candidate


def item_link(element: ET.Element) -> str:
    for child in element.iter():
        if local_name(child.tag) != "link":
            continue
        href = safe_https_url(child.attrib.get("href", ""))
        if href and child.attrib.get("rel", "alternate").lower() not in {"self", "enclosure"}:
            return href
        if child.text:
            href = safe_https_url(child.text)
            if href:
                return href

    return safe_https_url(child_text(element, "guid", "id"))


def parse_date(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def fetch_feed(source: str, url: str) -> list[dict[str, object]]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=25) as response:
        payload = response.read(MAX_FEED_BYTES + 1)
    if len(payload) > MAX_FEED_BYTES:
        raise ValueError(f"{source} feed exceeded {MAX_FEED_BYTES} bytes")

    root = ET.fromstring(payload)
    entries = [item for item in root.iter() if local_name(item.tag) in {"item", "entry"}]
    articles: list[dict[str, object]] = []
    seen_urls: set[str] = set()

    for entry in entries:
        title = plain_text(child_text(entry, "title"))
        link = item_link(entry)
        if not title or not link or link in seen_urls:
            continue
        seen_urls.add(link)

        published_raw = child_text(entry, "pubdate", "published", "updated", "date", "issued")
        articles.append(
            {
                "title": title,
                "url": link,
                "source": source,
                "published": parse_date(published_raw),
            }
        )
        if len(articles) == MAX_ITEMS_PER_FEED:
            break
    return articles


def iso_date(value: datetime) -> str:
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def display_date(value: datetime | None) -> str:
    if value is None:
        return "Date not provided"
    return value.strftime("%b %d, %Y").replace(" 0", " ")


def render_item(article: dict[str, object]) -> str:
    title = html.escape(str(article["title"]), quote=True)
    url = html.escape(str(article["url"]), quote=True)
    source = html.escape(str(article["source"]), quote=True)
    published = article["published"]

    if isinstance(published, datetime):
        date_markup = (
            f'<time class="news-date" datetime="{iso_date(published)}">'
            f"{display_date(published)}</time>"
        )
    else:
        date_markup = '<span class="news-date">Date not provided</span>'

    return (
        '<article class="news-card">'
        '<div class="news-card-meta">'
        f'<span class="news-source">{source}</span>{date_markup}'
        "</div>"
        "<div>"
        f'<h3><a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a></h3>'
        f'<a class="news-original" href="{url}" target="_blank" rel="noopener noreferrer">'
        f"Read original at {source} <span aria-hidden=\"true\">↗</span></a>"
        "</div>"
        "</article>"
    )


def render_schema(articles: list[dict[str, object]]) -> str:
    list_items = []
    for position, article in enumerate(articles, start=1):
        list_items.append(
            {
                "@type": "ListItem",
                "position": position,
                "name": article["title"],
                "url": article["url"],
            }
        )
    schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Cybersecurity News & Advisories | 0DayNova",
        "description": (
            "A daily, source-linked roundup of cybersecurity headlines from trusted publishers."
        ),
        "dateModified": iso_date(datetime.now(timezone.utc)),
        "mainEntity": {"@type": "ItemList", "itemListElement": list_items},
    }
    return json.dumps(schema, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")


def replace_region(document: str, start_marker: str, end_marker: str, content: str) -> str:
    start = document.index(start_marker) + len(start_marker)
    end = document.index(end_marker, start)
    return document[:start] + content + document[end:]


def update_page(articles: list[dict[str, object]]) -> None:
    template = PAGE_PATH.read_text(encoding="utf-8")
    markers = (ITEMS_START, ITEMS_END, SCHEMA_START, SCHEMA_END, UPDATED_START, UPDATED_END)
    if any(marker not in template for marker in markers):
        raise ValueError("News page is missing one or more generator placeholders")

    now = datetime.now(timezone.utc)
    updated = (
        f'<time id="news-updated" datetime="{iso_date(now)}">'
        f'{now.strftime("%b %d, %Y UTC").replace(" 0", " ")}</time>'
    )
    markup = "\n          ".join(render_item(article) for article in articles)
    schema = (
        '<script type="application/ld+json">\n'
        f"      {render_schema(articles)}\n"
        "    </script>"
    )
    page = replace_region(template, ITEMS_START, ITEMS_END, markup)
    page = replace_region(page, SCHEMA_START, SCHEMA_END, schema)
    page = replace_region(page, UPDATED_START, UPDATED_END, updated)
    PAGE_PATH.write_text(page, encoding="utf-8", newline="\n")


def main() -> int:
    articles: list[dict[str, object]] = []
    failed_sources: list[str] = []

    for source, url in FEEDS:
        try:
            fetched = fetch_feed(source, url)
        except (OSError, ET.ParseError, ValueError, urllib.error.URLError) as error:
            print(f"Warning: could not read {source} feed: {error}", file=sys.stderr)
            failed_sources.append(source)
            continue
        if not fetched:
            print(f"Warning: {source} feed contained no usable entries", file=sys.stderr)
            failed_sources.append(source)
            continue
        articles.extend(fetched)

    if not articles:
        print("Error: no configured news feeds produced usable articles; page unchanged.", file=sys.stderr)
        return 1

    articles.sort(
        key=lambda item: item["published"] or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    articles = articles[:MAX_ITEMS]
    update_page(articles)

    print(f"Generated {len(articles)} news entries from {len(FEEDS) - len(failed_sources)} feeds.")
    if failed_sources:
        print(f"Feeds unavailable this run: {', '.join(failed_sources)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
