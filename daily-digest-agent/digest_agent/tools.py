"""The four tools the agent can choose from.

Claude reads each docstring to decide when to use a tool. The rules that matter
are enforced here in code, because web pages can contain text that tries to
trick an AI into ignoring its instructions.
"""

import json
import re
from dataclasses import asdict
from threading import Lock

from strands import tool

from .config import Config
from .sources import fetch_article, find_stories

LINK = re.compile(r"\]\(\s*<?([^\s)>]+)")
BARE_URL = re.compile(r"https?://[^\s)>\]\"']+")


class DigestTools:
    def __init__(self, config: Config, storage, today: str):
        self.config = config
        self.storage = storage
        self.today = today
        self.known_urls: set[str] = set()
        self.articles_opened = 0
        self.saved_to: str | None = None
        self._lock = Lock()  # the agent may call tools at the same time

    def all(self) -> list:
        return [self.search_stories, self.read_article, self.get_past_digests, self.save_digest]

    @tool
    def search_stories(self, topic: str) -> str:
        """Find recent stories on one of the configured topics.

        Args:
            topic: The exact topic name, such as "AI Security".
        """
        by_name = {t.name.lower(): t for t in self.config.topics}
        chosen = by_name.get(topic.strip().lower())
        if chosen is None:
            raise ValueError(f"Unknown topic. Choose from: {[t.name for t in self.config.topics]}")
        stories, failed = find_stories(chosen, self.config.lookback_days)
        with self._lock:
            self.known_urls.update(story.url for story in stories)
        return json.dumps(
            {"stories": [asdict(story) for story in stories], "unavailable_sources": failed},
            ensure_ascii=False,
        )

    @tool
    def read_article(self, url: str) -> str:
        """Read the text of one story. The number of articles per run is limited.

        Args:
            url: A URL returned by search_stories.
        """
        with self._lock:
            if url not in self.known_urls:
                raise ValueError("Only URLs returned by search_stories can be read")
            if self.articles_opened >= self.config.max_articles:
                raise ValueError("Article limit reached. Write the digest from what you have.")
            self.articles_opened += 1
        return fetch_article(url)

    @tool
    def get_past_digests(self) -> str:
        """Get the most recent earlier digests, to avoid repeating stories."""
        return json.dumps(self.storage.recent(before=self.today), ensure_ascii=False)

    @tool
    def save_digest(self, markdown: str) -> str:
        """Save the finished digest. Call this once, at the end.

        Args:
            markdown: The whole digest in Markdown.
        """
        if not markdown.strip():
            raise ValueError("The digest is empty")
        text = markdown
        for url in sorted(self.known_urls, key=len, reverse=True):
            text = text.replace(f"({url})", "()")
        unknown = sorted({u for u in LINK.findall(text) + BARE_URL.findall(text)})
        if unknown:
            raise ValueError(f"Remove or fix links that search_stories did not return: {unknown}")
        self.saved_to = self.storage.save(self.today, markdown.strip() + "\n")
        return f"Saved to {self.saved_to}"
