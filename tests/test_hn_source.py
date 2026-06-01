"""Tests for hn_source — HN Algolia integration."""

from __future__ import annotations

from data.hn_source import (
    HN_RELEVANT_NICHES,
    merge_hn_into_reddit,
    refresh_hn_signals,
    search_hn,
)
from core.types import PlatformSignal


def _fake_fetch_factory(payload):
    def _fetch(url):
        return payload
    return _fetch


def _hits(*specs):
    return {"hits": [
        {"points": p, "num_comments": c, "author": a}
        for p, c, a in specs
    ]}


def test_returns_none_for_irrelevant_niche():
    sig = search_hn(
        "longevity", "fasting", fetch=_fake_fetch_factory(_hits((50, 10, "x"))),
    )
    assert sig is None


def test_returns_none_when_no_hits():
    sig = search_hn(
        "ai_engineering", "llm", fetch=_fake_fetch_factory({"hits": []}),
    )
    assert sig is None


def test_returns_signal_for_relevant_niche():
    sig = search_hn(
        "ai_engineering", "llm",
        fetch=_fake_fetch_factory(_hits(
            (100, 20, "u1"), (50, 30, "u2"), (200, 10, "u1"),
        )),
    )
    assert sig is not None
    assert sig.platform == "reddit"
    assert sig.niche == "ai_engineering"
    assert sig.topic == "llm"
    assert sig.supply_count == 2  # unique authors
    assert sig.sample_size == 3
    assert 0.0 <= sig.engagement_score <= 1.0


def test_engagement_higher_for_higher_points():
    high = search_hn(
        "ai_engineering", "x",
        fetch=_fake_fetch_factory(_hits((500, 100, "a"), (400, 80, "b"))),
    )
    low = search_hn(
        "ai_engineering", "x",
        fetch=_fake_fetch_factory(_hits((5, 2, "a"), (3, 1, "b"))),
    )
    assert high.engagement_score > low.engagement_score


def test_returns_none_when_fetch_raises():
    def boom(url):
        raise RuntimeError("network")
    sig = search_hn("ai_engineering", "topic", fetch=boom)
    assert sig is None


def test_refresh_skips_topics_returning_none():
    def fake(url):
        if "good" in url:
            return _hits((50, 10, "u1"))
        return {"hits": []}
    out = refresh_hn_signals("ai_engineering", ["good", "bad"], fetch=fake)
    assert len(out) == 1
    assert out[0].topic == "good"


def test_merge_into_reddit_combines_signals():
    reddit_sig = PlatformSignal(
        platform="reddit", niche="ai_engineering", topic="llm",
        engagement_score=0.4, supply_count=5, sample_size=10,
    )
    hn_sig = PlatformSignal(
        platform="reddit", niche="ai_engineering", topic="llm",
        engagement_score=0.8, supply_count=3, sample_size=20,
    )
    merged = merge_hn_into_reddit([reddit_sig], [hn_sig], "ai_engineering")
    assert len(merged) == 1
    m = merged[0]
    assert m.supply_count == 8
    assert m.sample_size == 30
    # weighted avg: (0.4*10 + 0.8*20) / 30 = 0.6666...
    assert abs(m.engagement_score - 0.6667) < 0.001


def test_merge_appends_unmatched_hn_topics():
    reddit_sig = PlatformSignal(
        platform="reddit", niche="ai_engineering", topic="llm",
        engagement_score=0.4, supply_count=5, sample_size=10,
    )
    hn_sig = PlatformSignal(
        platform="reddit", niche="ai_engineering", topic="vector_db",
        engagement_score=0.7, supply_count=3, sample_size=15,
    )
    merged = merge_hn_into_reddit([reddit_sig], [hn_sig], "ai_engineering")
    assert len(merged) == 2
    topics = sorted(s.topic for s in merged)
    assert topics == ["llm", "vector_db"]


def test_merge_preserves_non_reddit_signals():
    yt = PlatformSignal(
        platform="youtube", niche="ai_engineering", topic="llm",
        engagement_score=0.5, supply_count=20, sample_size=50,
    )
    hn_sig = PlatformSignal(
        platform="reddit", niche="ai_engineering", topic="llm",
        engagement_score=0.7, supply_count=3, sample_size=15,
    )
    merged = merge_hn_into_reddit([yt], [hn_sig], "ai_engineering")
    assert len(merged) == 2
    assert any(s.platform == "youtube" for s in merged)
    assert any(s.platform == "reddit" for s in merged)


def test_hn_relevant_niches_is_frozen():
    assert isinstance(HN_RELEVANT_NICHES, frozenset)
    assert "ai_engineering" in HN_RELEVANT_NICHES
