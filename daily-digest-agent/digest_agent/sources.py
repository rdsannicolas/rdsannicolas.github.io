"""Finds stories and downloads articles. No AI in here."""

import calendar
import ipaddress
import logging
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlsplit

import feedparser
import httpx
from bs4 import BeautifulSoup

from .config import Topic

log = logging.getLogger(__name__)

HN_SEARCH = "https://hn.algolia.com/api/v1/search_by_date"
HEADERS = {"User-Agent": "daily-digest-agent/0.1"}
ATTEMPTS = 3
MIN_ARTICLE_CHARS = 500
MIN_PAGE_CHARS = 300
MAX_DOWNLOAD_BYTES = 3_000_000
MAX_ARTICLE_CHARS = 8_000

# Shared so that repeat requests to a site reuse one connection.
_client = httpx.Client(
    headers=HEADERS,
    timeout=15,
    follow_redirects=True,
    limits=httpx.Limits(keepalive_expiry=60),
)


@dataclass(frozen=True)
class Story:
    title: str
    url: str
    published: str  # YYYY-MM-DD
    source: str
    summary: str = ""


def _get(url: str, params: dict | None = None) -> httpx.Response:
    """Download a feed or search result, trying again if the connection fails."""
    for attempt in range(ATTEMPTS):
        try:
            response = _client.get(url, params=params)
            response.raise_for_status()
            return response
        except httpx.TransportError:
            if attempt == ATTEMPTS - 1:
                raise
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def _plain(html: str) -> str:
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)


def matches(topic: Topic, text: str) -> bool:
    """True if the text has a whole word from every one of the topic's lists."""
    return all(
        re.search(rf"\b(?:{'|'.join(map(re.escape, words))})\b", text, re.IGNORECASE)
        for words in topic.match
    )


def is_skipped(url: str, skip_sites: list[str]) -> bool:
    """True if the URL is on one of the sites, or on a subdomain of one."""
    host = (urlsplit(url).hostname or "").rstrip(".")
    return any(host == site or host.endswith(f".{site}") for site in skip_sites)


def _from_hacker_news(queries: list[str], since: float) -> tuple[list[Story], bool]:
    """Search one query at a time so they share a connection.

    Returns the stories and whether every search worked. Stops at the first
    failure, because the rest would only wait for the same broken connection.
    """
    stories: list[Story] = []
    for query in queries:
        try:
            response = _get(
                HN_SEARCH,
                {
                    "query": query,
                    "tags": "story",
                    "hitsPerPage": 50,
                    "numericFilters": f"created_at_i>{int(since)},points>2",
                },
            )
        except httpx.HTTPError as error:
            log.warning("Hacker News search %r failed: %s", query, error)
            return stories, False
        stories += [
            Story(hit["title"], hit["url"], hit["created_at"][:10], "Hacker News")
            for hit in response.json()["hits"]
            if hit.get("url") and hit.get("title")
        ]
    return stories, True


def _from_feed(url: str, since: float) -> list[Story]:
    response = _get(url)
    feed = feedparser.parse(response.content)
    stories = []
    for entry in feed.entries:
        when = entry.get("published_parsed") or entry.get("updated_parsed")
        if not when or not entry.get("link") or calendar.timegm(when) < since:
            continue
        stories.append(
            Story(
                title=_plain(entry.get("title", "")),
                url=entry.link,
                published=time.strftime("%Y-%m-%d", when),
                source=_plain(feed.feed.get("title", url)),
                summary=_plain(entry.get("summary", ""))[:400],
            )
        )
    return stories


def find_stories(
    topic: Topic, lookback_days: int, skip_sites: list[str], limit: int = 25
) -> tuple[list[Story], list[str]]:
    """Recent stories on a topic, newest first, and the sources that failed."""
    since = datetime.now(UTC).timestamp() - lookback_days * 86_400
    found: list[Story] = []
    failed: list[str] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        searches = pool.submit(_from_hacker_news, topic.searches, since)
        feeds = [(url, pool.submit(_from_feed, url, since)) for url in topic.feeds]

        stories, complete = searches.result()
        found += stories
        if not complete:
            failed.append("Hacker News")
        for url, future in feeds:
            try:
                found += future.result()
            except Exception as error:  # one bad feed must not end the run
                log.warning("Skipped feed %s: %s", url, error)
                failed.append(url)

    if not found and len(failed) == len(topic.feeds) + 1:
        raise RuntimeError(f"Every source failed for {topic.name}")
    unique = {
        s.url: s
        for s in reversed(found)
        if matches(topic, f"{s.title} {s.summary}") and not is_skipped(s.url, skip_sites)
    }
    stories = sorted(unique.values(), key=lambda s: s.published, reverse=True)
    return stories[:limit], failed


def _require_public_address(request: httpx.Request) -> None:
    """Refuse private addresses. Runs again on every redirect."""
    if request.url.scheme not in ("http", "https"):
        raise ValueError("Only http and https links can be read")
    for info in socket.getaddrinfo(request.url.host, None):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError(f"{request.url.host} is not a public address")


def _main_text(soup: BeautifulSoup) -> str:
    """The longest article-like block, or the whole page if none is substantial.

    Pages often have several <article> tags, and the first can be a small teaser.
    """
    blocks = soup.select("article, main, [itemprop=articleBody], .articlebody")
    texts = [re.sub(r"\s+", " ", block.get_text(" ", strip=True)) for block in blocks]
    longest = max(texts, key=len, default="")
    if len(longest) >= MIN_ARTICLE_CHARS:
        return longest
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def fetch_article(url: str) -> str:
    """Download a page and return its main text."""
    with (
        httpx.Client(
            headers=HEADERS,
            timeout=20,
            follow_redirects=True,
            transport=httpx.HTTPTransport(retries=3),
            event_hooks={"request": [_require_public_address]},
        ) as client,
        client.stream("GET", url) as response,
    ):
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "html" not in content_type and "text/plain" not in content_type:
            raise ValueError(f"Not a readable page ({content_type or 'unknown type'})")
        body = b""
        for chunk in response.iter_bytes():
            body += chunk
            if len(body) > MAX_DOWNLOAD_BYTES:
                break

    soup = BeautifulSoup(body, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()
    text = _main_text(soup)
    if len(text) < MIN_PAGE_CHARS:
        raise ValueError("The page has almost no text; it may need a login or JavaScript")
    if len(text) > MAX_ARTICLE_CHARS:
        text = text[:MAX_ARTICLE_CHARS] + " [article cut off here]"
    return text
