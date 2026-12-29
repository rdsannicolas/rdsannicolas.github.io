"""Offline tests: no network, no AWS, no cost."""

import io
import json
from types import SimpleNamespace

import boto3
import httpx
import pytest
from botocore.stub import Stubber

from digest_agent import lambda_handler, sources, tools
from digest_agent.agent import RunResult, run_agent
from digest_agent.config import PROJECT_DIR, load_config
from digest_agent.mailer import send_digest, to_html
from digest_agent.site import build_site
from digest_agent.sources import Story
from digest_agent.storage import LocalStorage, S3Storage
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
    monkeypatch.setattr(tools, "find_stories", lambda topic, days, skip: ([STORY], ["down.example"]))
    monkeypatch.setattr(tools, "fetch_article", lambda url: "article text")
    return DigestTools(config, LocalStorage(tmp_path), "2026-12-28")


def test_agent_researches_and_saves(config, kit, tmp_path):
    digest = f"# Digest\n\n[{STORY.title}]({URL})"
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


def test_article_limit_counts_only_opened_articles(kit, config, monkeypatch):
    def blocked(url):
        raise httpx.HTTPError("403")

    urls = [f"https://example.com/{n}" for n in range(config.max_articles + 1)]
    kit.headlines = dict.fromkeys(urls, "News")
    with monkeypatch.context() as patch:
        patch.setattr(tools, "fetch_article", blocked)
        with pytest.raises(httpx.HTTPError):
            kit.read_article(url=urls[0])
    assert not kit.opened
    for url in urls[:-1]:
        kit.read_article(url=url)
    with pytest.raises(ValueError, match="limit"):
        kit.read_article(url=urls[-1])


@pytest.mark.parametrize(
    "bad",
    [
        "[x](https://made-up.example/)",
        "[x](javascript:alert)",
        "see https://made-up.example/",
        f"[{STORY.title}]({URL}/extra)",
        f"[{STORY.title}, half the cost of its predecessor]({URL})",
    ],
)
def test_bad_links_are_rejected(kit, bad):
    kit.search_stories(topic="AI Security")
    kit.read_article(url=URL)
    with pytest.raises(ValueError, match="Not saved"):
        kit.save_digest(markdown=bad)
    assert kit.saved_to is None


def test_unopened_story_is_rejected(kit):
    kit.search_stories(topic="AI Security")
    with pytest.raises(ValueError, match="not a story you opened"):
        kit.save_digest(markdown=f"[{STORY.title}]({URL})")


def test_headline_may_contain_brackets_and_other_quotes(kit):
    kit.headlines = {URL: "AI \u2018costs\u2019 soar [pdf]"}
    kit.opened = {URL}
    kit.save_digest(markdown=f"### [AI 'costs' soar [pdf]]({URL})")
    assert kit.saved_to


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
    assert sources.find_stories(topic, 7, []) == ([STORY], topic.feeds)
    monkeypatch.setattr(sources, "_from_hacker_news", lambda queries, since: ([], False))
    with pytest.raises(RuntimeError, match="Every source failed"):
        sources.find_stories(topic, 7, [])


def test_skipped_sites_are_never_shown(config, monkeypatch):
    urls = ["https://www.ft.com/a", "https://FT.com/b", "https://notft.com/c"]
    found = [Story("AI security news", url, "2026-12-28", "Example") for url in urls]
    monkeypatch.setattr(sources, "_from_feed", lambda *args: [])
    monkeypatch.setattr(sources, "_from_hacker_news", lambda queries, since: (found, True))
    stories, _ = sources.find_stories(config.topics[1], 7, ["ft.com"])
    assert [story.url for story in stories] == ["https://notft.com/c"]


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


def test_s3_storage():
    storage = S3Storage("bucket", boto3.client("s3", region_name="us-west-2"))
    with Stubber(storage.client) as s3:
        s3.add_response(
            "put_object",
            {},
            {
                "Bucket": "bucket",
                "Key": "digests/2026-12-28.md",
                "Body": b"today",
                "ContentType": "text/markdown; charset=utf-8",
            },
        )
        s3.add_response(
            "list_objects_v2",
            {"Contents": [{"Key": f"digests/2026-12-{day}.md"} for day in (26, 27, 28)]},
            {"Bucket": "bucket", "Prefix": "digests/"},
        )
        for day in (27, 26):
            s3.add_response(
                "get_object",
                {"Body": io.BytesIO(str(day).encode())},
                {"Bucket": "bucket", "Key": f"digests/2026-12-{day}.md"},
            )
        assert storage.save("2026-12-28", "today") == "s3://bucket/digests/2026-12-28.md"
        assert storage.recent("2026-12-28") == {"2026-12-27": "27", "2026-12-26": "26"}


@pytest.fixture
def lambda_env(monkeypatch):
    monkeypatch.setenv("DIGEST_BUCKET", "bucket")
    monkeypatch.setenv("DIGEST_EMAIL", "me@example.com")
    monkeypatch.setenv("DIGEST_TIMEZONE", "America/Los_Angeles")
    storage = SimpleNamespace(read=lambda day: f"digest for {day}")
    monkeypatch.setattr(lambda_handler, "S3Storage", lambda bucket: storage)
    sent = []
    monkeypatch.setattr(lambda_handler, "send_digest", lambda *args: sent.append(args))
    return sent


def test_lambda_emails_the_saved_digest(monkeypatch, lambda_env):
    def run(config, storage, today):
        return RunResult(f"s3://bucket/digests/{today}.md", "end_turn", 1, 1, 1)

    monkeypatch.setattr(lambda_handler, "run_agent", run)
    lambda_handler.handler({}, None)
    [(address, day, markdown)] = lambda_env
    assert address == "me@example.com"
    assert markdown == f"digest for {day}"


def test_lambda_fails_loudly_when_nothing_is_saved(monkeypatch, lambda_env):
    result = RunResult(None, "limit_turns", 1, 1, 0)
    monkeypatch.setattr(lambda_handler, "run_agent", lambda *args: result)
    with pytest.raises(RuntimeError, match="limit_turns"):
        lambda_handler.handler({}, None)
    assert not lambda_env


def test_email_is_formatted_and_sent():
    client = boto3.client("sesv2", region_name="us-west-2")
    calls = []
    client.meta.events.register(
        "provide-client-params.sesv2.SendEmail", lambda params, **_: calls.append(params)
    )
    with Stubber(client) as ses:
        ses.add_response("send_email", {"MessageId": "1"})
        send_digest("me@example.com", "2026-12-29", f"# Hi\n\n[News]({URL})", client)
    body = calls[0]["Content"]["Simple"]["Body"]
    assert "<h1>Hi</h1>" in body["Html"]["Data"]
    assert f'<a href="{URL}">News</a>' in body["Html"]["Data"]
    assert calls[0]["Destination"] == {"ToAddresses": ["me@example.com"]}


def test_email_drops_html_and_images():
    html = to_html("<script>bad()</script>\n\n![pixel](https://example.com/p.png)")
    assert "<script>" not in html
    assert "<img" not in html


def test_site_has_a_labelled_page_per_digest_and_a_list(tmp_path):
    source, output = tmp_path / "in", tmp_path / "out"
    source.mkdir()
    (source / "2026-12-28.md").write_text("# Older")
    (source / "2026-12-29.md").write_text(f"# Newer {{x}}\n\n[News]({URL})\n\n<script>bad()</script>")
    (source / "notes.md").write_text("private")
    assert build_site(source, output) == 2
    page = (output / "2026-12-29.html").read_text()
    assert "<h1>Newer {x}</h1>" in page
    assert f'<a href="{URL}">News</a>' in page
    assert "Written by an AI agent" in page
    assert "<script>" not in page
    index = (output / "index.html").read_text()
    assert index.index("December 29, 2026") < index.index("December 28, 2026")
    assert not (output / "notes.html").exists()


def test_empty_site_is_not_published(tmp_path):
    with pytest.raises(RuntimeError, match="No digests"):
        build_site(tmp_path, tmp_path / "out")


def test_template_allows_the_configured_model(config):
    template = (PROJECT_DIR / "template.yaml").read_text()
    assert f"Default: {config.model_id.removeprefix('us.')}\n" in template
