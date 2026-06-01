"""Daily brief + publisher tests."""

import json
from datetime import date

import pytest

from core.arbitrage_engine import find_opportunities
from core.campaign import build_campaign
from core.publisher import (
    DryRunPublisher,
    MarkdownQueuePublisher,
    PostDraft,
    WebhookPublisher,
    briefs_for_date,
    draft_for_entry,
    publisher_from_env,
)
from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.sources import get_signals

START = date(2026, 5, 23)


def _campaign():
    opps = find_opportunities(
        get_signals("crypto_trading"), niche="crypto_trading", max_results=30,
    )
    return build_campaign(CRYPTO_TRADING_CONTENT, opps, today=START)


def test_briefs_for_date_returns_posts_on_a_posting_day():
    camp = _campaign()
    # find the first calendar entry that's a real post
    real = [e for e in camp.calendar.entries
            if not (e.topic.startswith("[") and e.topic.endswith("]"))]
    assert real, "expected at least one real posting entry"
    target = date.fromisoformat(real[0].date_iso)
    drafts = briefs_for_date(camp, target)
    assert len(drafts) >= 1
    assert all(isinstance(d, PostDraft) for d in drafts)


def test_briefs_skip_rest_day_markers():
    camp = _campaign()
    # find a rest/plan entry
    rest = [e for e in camp.calendar.entries if e.topic == "[rest / plan]"]
    if rest:
        target = date.fromisoformat(rest[0].date_iso)
        drafts = briefs_for_date(camp, target)
        # rest days produce no drafts
        assert all(d.topic != "[rest / plan]" for d in drafts)


def test_draft_to_text_contains_hook_and_cta():
    camp = _campaign()
    entry = next(e for e in camp.calendar.entries
                 if not (e.topic.startswith("[") and e.topic.endswith("]")))
    draft = draft_for_entry(camp, entry)
    text = draft.to_text()
    assert "HOOK:" in text
    assert "CTA:" in text
    assert draft.topic in text


def test_dry_run_publisher_is_noop_ok():
    camp = _campaign()
    entry = next(e for e in camp.calendar.entries
                 if not (e.topic.startswith("[") and e.topic.endswith("]")))
    draft = draft_for_entry(camp, entry)
    res = DryRunPublisher().publish(draft)
    assert res.ok and res.backend == "dry_run"


def test_markdown_queue_publisher_appends(tmp_path):
    camp = _campaign()
    entry = next(e for e in camp.calendar.entries
                 if not (e.topic.startswith("[") and e.topic.endswith("]")))
    draft = draft_for_entry(camp, entry)
    qpath = tmp_path / "queue.txt"
    pub = MarkdownQueuePublisher(path=str(qpath))
    res = pub.publish(draft)
    assert res.ok
    content = qpath.read_text(encoding="utf-8")
    assert draft.topic in content
    # second publish appends, doesn't overwrite
    pub.publish(draft)
    assert qpath.read_text(encoding="utf-8").count(draft.topic) >= 2


def test_webhook_publisher_posts_json_via_injected_fetch():
    camp = _campaign()
    entry = next(e for e in camp.calendar.entries
                 if not (e.topic.startswith("[") and e.topic.endswith("]")))
    draft = draft_for_entry(camp, entry)

    captured = {}
    def fake_fetch(url, payload):
        captured["url"] = url
        captured["payload"] = json.loads(payload.decode("utf-8"))

    pub = WebhookPublisher(webhook_url="https://hook.example/post")
    res = pub.publish(draft, fetch=fake_fetch)
    assert res.ok
    assert captured["url"] == "https://hook.example/post"
    assert captured["payload"]["topic"] == draft.topic


def test_webhook_publisher_fails_without_url():
    draft = PostDraft(
        campaign_id="c", niche="n", date_iso="2026-05-23",
        target_platform="twitter", source_platform="reddit", topic="t",
        target_format="thread", hook="h", body_outline=("a",), cta="c",
        estimated_minutes=30,
    )
    res = WebhookPublisher(webhook_url="").publish(draft)
    assert not res.ok


def test_webhook_publisher_reports_fetch_failure():
    draft = PostDraft(
        campaign_id="c", niche="n", date_iso="2026-05-23",
        target_platform="twitter", source_platform="reddit", topic="t",
        target_format="thread", hook="h", body_outline=("a",), cta="c",
        estimated_minutes=30,
    )
    def boom(url, payload):
        raise RuntimeError("network down")
    res = WebhookPublisher(webhook_url="https://x").publish(draft, fetch=boom)
    assert not res.ok and "failed" in res.detail


def test_publisher_from_env_defaults_to_dry_run():
    assert publisher_from_env({}).name == "dry_run"


def test_publisher_from_env_selects_markdown_queue():
    pub = publisher_from_env({"PICKAXE_PUBLISHER": "markdown_queue",
                              "PICKAXE_QUEUE_PATH": "/tmp/q.txt"})
    assert pub.name == "markdown_queue"


def test_publisher_from_env_selects_webhook():
    pub = publisher_from_env({"PICKAXE_PUBLISHER": "webhook",
                              "PICKAXE_PUBLISH_WEBHOOK": "https://x"})
    assert pub.name == "webhook"
