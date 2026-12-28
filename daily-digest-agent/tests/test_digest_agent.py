"""Offline tests: no network, no AWS, no cost."""

import json

import httpx
import pytest

from digest_agent import sources, tools
from digest_agent.agent import run_agent
from digest_agent.config import load_config
from digest_agent.sources import Story
from digest_agent.storage import LocalStorage
from digest_agent.tools import DigestTools
from strands.models.model import Model

URL = "https://example.com/story_(one)"
STORY = Story("AI security news", URL, "2026-12-28", "Example")


class ScriptedModel(Model):
    """Stands in for Claude: plays back a fixed list of tool calls, then finishes."""

    def __init__(self, calls):
        self.calls = list(calls)
        self.seen = []

    def update_config(self, **config): ...
    def get_config(self):
        return {}

    def structured_output(self, *args, **kwargs):
        raise NotImplementedError

    async def stream(self, messages, *args, **kwargs):
        self.seen = [dict(message) for message in messages]
        yield {"messageStart": {"role": "assistant"}}
        if self.calls:
            name, args_ = self.calls.pop(0)
            start = {"toolUse": {"name": name, "toolUseId": f"id{len(messages)}"}}
            yield {"contentBlockStart": {"start": start}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(args_)}}}}
            stop = "tool_use"
        else:
            yield {"contentBlockDelta": {"delta": {"text": "Done."}}}
            stop = "end_turn"
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": stop}}
        usage = {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}
        yield {"metadata": {"usage": usage, "metrics": {"latencyMs": 1}}}


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def kit(config, tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "find_stories", lambda topic, days: ([STORY], ["down.example"]))
    monkeypatch.setattr(tools, "fetch_article", lambda url: "article text")
    return DigestTools(config, LocalStorage(tmp_path), "2026-12-28")


def test_agent_researches_and_saves(config, kit, tmp_path):
    digest = f"# Digest\n\n[News]({URL})"
    model = ScriptedModel(
        [
            ("search_stories", {"topic": "AI Security"}),
            ("read_article", {"url": URL}),
            ("get_past_digests", {}),
            ("save_digest", {"markdown": digest}),
        ]
    )
    result = run_agent(config, LocalStorage(tmp_path), "2026-12-28", model=model)
    assert result.stop_reason == "end_turn"
    assert result.articles_opened == 1
    assert (tmp_path / "2026-12-28.md").read_text() == digest + "\n"


def test_agent_stops_at_turn_limit(config, kit, tmp_path):
    model = ScriptedModel([("get_past_digests", {})] * 100)
    result = run_agent(config, LocalStorage(tmp_path), "2026-12-28", model=model)
    assert result.stop_reason == "limit_turns"
    assert len(model.calls) == 100 - config.max_turns
    assert result.saved_to is None


def test_only_found_urls_can_be_read(kit):
    with pytest.raises(ValueError, match="Only URLs"):
        kit.read_article(url="https://evil.example/")


def test_article_limit(kit, config):
    kit.search_stories(topic="ai costs")
    for _ in range(config.max_articles):
        kit.read_article(url=URL)
    with pytest.raises(ValueError, match="limit"):
        kit.read_article(url=URL)


@pytest.mark.parametrize(
    "bad",
    ["[x](https://made-up.example/)", "[x](javascript:alert)", "see https://made-up.example/",
     f"[x]({URL}/extra)"],
)
def test_unknown_links_are_rejected(kit, bad):
    kit.search_stories(topic="AI Security")
    with pytest.raises(ValueError, match="links"):
        kit.save_digest(markdown=bad)
    assert kit.saved_to is None


def test_unknown_topic_is_rejected(kit):
    with pytest.raises(ValueError, match="AI Costs"):
        kit.search_stories(topic="Sports")


def test_matching_uses_whole_words(config):
    security = next(t for t in config.topics if t.name == "AI Security")
    assert sources.matches(security, "New prompt injection attack on LLMs")
    assert not sources.matches(security, "Airline said security is fine")


def test_failed_source_is_skipped(config, monkeypatch):
    def broken(*args):
        raise httpx.ConnectError("reset")

    topic = config.topics[1]
    monkeypatch.setattr(sources, "_from_feed", broken)
    monkeypatch.setattr(sources, "_from_hacker_news", lambda queries, since: ([STORY], True))
    assert sources.find_stories(topic, 7) == ([STORY], topic.feeds)
    monkeypatch.setattr(sources, "_from_hacker_news", lambda queries, since: ([], False))
    with pytest.raises(RuntimeError, match="Every source failed"):
        sources.find_stories(topic, 7)


def test_hacker_news_keeps_stories_found_before_a_failure(monkeypatch):
    hit = {"title": "AI security", "url": URL, "created_at": "2026-12-28T00:00:00Z"}

    def get(url, params):
        if params["query"] == "second":
            raise httpx.ReadTimeout("slow")
        return httpx.Response(200, json={"hits": [hit]})

    monkeypatch.setattr(sources, "_get", get)
    stories, complete = sources._from_hacker_news(["first", "second"], 0)
    assert [story.url for story in stories] == [URL]
    assert not complete


def test_teaser_article_is_not_mistaken_for_the_story():
    page = f"<article>Teaser</article><div class='articlebody'>{'Real story. ' * 100}</div>"
    text = sources._main_text(sources.BeautifulSoup(page, "html.parser"))
    assert text.startswith("Real story.")


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://169.254.169.254/", "http://[::1]/"])
def test_private_addresses_are_refused(url):
    with pytest.raises(ValueError, match="not a public address"):
        sources.fetch_article(url)


def test_dropped_connection_is_retried(monkeypatch):
    replies = [httpx.ReadTimeout("slow"), httpx.ConnectError("reset"), None]

    def flaky(url, **kwargs):
        error = replies.pop(0)
        if error:
            raise error
        return httpx.Response(200, request=httpx.Request("GET", url))

    monkeypatch.setattr(sources._client, "get", flaky)
    monkeypatch.setattr(sources.time, "sleep", lambda seconds: None)
    assert sources._get("https://example.com/").status_code == 200


def test_agent_is_told_about_failed_sources(kit):
    found = json.loads(kit.search_stories(topic="AI Security"))
    assert found["unavailable_sources"] == ["down.example"]


def test_past_digests_exclude_today(tmp_path):
    storage = LocalStorage(tmp_path)
    for day in ("2026-12-26", "2026-12-27", "2026-12-28"):
        storage.save(day, day)
    assert list(storage.recent(before="2026-12-28")) == ["2026-12-27", "2026-12-26"]
