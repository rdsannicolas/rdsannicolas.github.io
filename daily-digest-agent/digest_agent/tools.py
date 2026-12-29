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


def _letters(text: str) -> str:
    """Letters and digits only, so quote styles and spacing don't matter."""
    return "".join(char for char in text.casefold() if char.isalnum())


def _label_start(text: str, end: int) -> int:
    """Find the "[" that opens the link label closed by the "]" at `end`."""
    depth = 0
    for i in range(end, -1, -1):
        depth += {"]": 1, "[": -1}.get(text[i], 0)
        if depth == 0:
            return i
    return 0


class DigestTools:
    def __init__(self, config: Config, storage, today: str):
        self.config = config
        self.storage = storage
        self.today = today
        self.headlines: dict[str, str] = {}  # every story found: URL -> headline
        self.opened: set[str] = set()  # URLs that were read successfully
        self.reads_in_progress = 0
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
        stories, failed = find_stories(
            chosen, self.config.lookback_days, self.config.skip_sites
        )
        with self._lock:
            self.headlines.update({story.url: story.title for story in stories})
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
            if url not in self.headlines:
                raise ValueError("Only URLs returned by search_stories can be read")
            if len(self.opened) + self.reads_in_progress >= self.config.max_articles:
                raise ValueError("Article limit reached. Write the digest from what you have.")
            self.reads_in_progress += 1
        try:
            text = fetch_article(url)
            with self._lock:
                self.opened.add(url)
            return text
        finally:
            with self._lock:
                self.reads_in_progress -= 1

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
        problems = self._link_problems(markdown)
        if problems:
            raise ValueError("Not saved. Fix these and try again:\n- " + "\n- ".join(problems))
        self.saved_to = self.storage.save(self.today, markdown.strip() + "\n")
        return f"Saved to {self.saved_to}"

    def _link_problems(self, markdown: str) -> list[str]:
        """Every link must be an opened story, labelled with its original headline."""
        problems = []
        rest = markdown
        for url in sorted(self.opened, key=len, reverse=True):
            target = f"]({url})"
            while (end := rest.find(target)) != -1:
                start = _label_start(rest, end)
                label = rest[start + 1 : end]
                if _letters(label) != _letters(self.headlines[url]):
                    problems.append(f"Use the headline {self.headlines[url]!r}, not {label!r}")
                rest = rest[:start] + rest[end + len(target) :]
        for url in sorted(set(LINK.findall(rest) + BARE_URL.findall(rest))):
            problems.append(f"Remove {url}: it is not a story you opened with read_article")
        return problems
