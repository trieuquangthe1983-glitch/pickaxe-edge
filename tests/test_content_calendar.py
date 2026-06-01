"""Tests for content_calendar generator."""

from __future__ import annotations

from datetime import date

import pytest

from core.content_calendar import (
    CalendarEntry,
    build_calendar,
    render_calendar_markdown,
)
from core.types import ArbitrageOpportunity
from core.vertical_pack import NicheContent


def _make_niche() -> NicheContent:
    return NicheContent(
        niche="testniche",
        title="Test pack",
        subtitle="testing",
        platform_hooks={
            "youtube":  ("YT-HOOK",),
            "tiktok":   ("TT-HOOK",),
            "twitter":  ("TW-HOOK",),
            "linkedin": ("LI-HOOK",),
            "reddit":   ("RD-HOOK",),
            "substack": ("SS-HOOK",),
        },
        platform_anti_hooks={},
        format_adaptations={},
        hot_topics=(),
        dead_topics=(),
        emerging_topics=(),
        edge_audit_questions=(),
        failure_modes=(),
        deep_dive_template_by_target={
            "twitter":  {"cta": "TW-CTA"},
            "youtube":  {"cta": "YT-CTA"},
            "linkedin": {"cta": "LI-CTA"},
            "tiktok":   {"cta": "TT-CTA"},
            "reddit":   {"cta": "RD-CTA"},
            "substack": {"cta": "SS-CTA"},
        },
    )


def _make_opps() -> list[ArbitrageOpportunity]:
    out = []
    targets = ("twitter", "linkedin", "youtube", "tiktok", "reddit", "substack")
    for i, tgt in enumerate(targets * 5):  # 30 opps
        out.append(ArbitrageOpportunity(
            topic=f"topic_{i}",
            source_platform="reddit" if tgt != "reddit" else "substack",
            target_platform=tgt,
            demand_at_source=0.7,
            supply_at_target=2,
            score=0.5 - i * 0.005,
            difficulty=0.3,
            rationale="r",
        ))
    return out


def test_calendar_emits_30_day_grid():
    cal = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    # Mon..Sun rotation means we always emit at least 1 entry per day
    # (rest days emit a planning entry).
    distinct_days = {e.day for e in cal.entries}
    assert len(distinct_days) == 30


def test_calendar_respects_rest_day():
    cal = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    sat_entries = [e for e in cal.entries if e.weekday == "Sat"]
    assert sat_entries, "Should still emit a planning row"
    for e in sat_entries:
        assert e.topic == "[rest / plan]"


def test_calendar_topic_target_pairs_unique():
    cal = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    pairs = [
        (e.topic, e.target_platform) for e in cal.entries
        if e.topic not in ("[rest / plan]", "[queue exhausted]")
    ]
    assert len(pairs) == len(set(pairs))


def test_calendar_hooks_match_target_platform():
    cal = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    expected = {
        "youtube": "YT-HOOK", "tiktok": "TT-HOOK", "twitter": "TW-HOOK",
        "linkedin": "LI-HOOK", "reddit": "RD-HOOK", "substack": "SS-HOOK",
    }
    for e in cal.entries:
        if e.topic in ("[rest / plan]", "[queue exhausted]"):
            continue
        assert e.hook == expected[e.target_platform], (
            f"Day {e.day}: wrong hook for {e.target_platform}"
        )


def test_calendar_empty_when_no_opps():
    cal = build_calendar([], _make_niche(), start_date=date(2026, 1, 5), days=7)
    # No opportunities -> non-rest days emit a "queue exhausted" prompt.
    posting = [e for e in cal.entries if e.topic != "[rest / plan]"]
    assert all(e.topic == "[queue exhausted]" for e in posting)


def test_render_markdown_includes_table():
    cal = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    md = render_calendar_markdown(cal)
    assert "| Day | Date | Target |" in md
    assert "Total production effort" in md


def test_calendar_estimated_minutes_positive():
    cal = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    posting = [e for e in cal.entries if e.topic != "[rest / plan]"]
    assert all(e.estimated_minutes > 0 for e in posting)


def test_calendar_deterministic():
    cal1 = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    cal2 = build_calendar(_make_opps(), _make_niche(), start_date=date(2026, 1, 5))
    assert cal1.entries == cal2.entries
