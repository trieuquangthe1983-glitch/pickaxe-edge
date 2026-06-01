"""Weekly review composition tests (pure, no email)."""

from datetime import date

from core.weekly_review import build_review, compose_body, compose_subject
from core.learner import evaluate


def _row(item_id, platform, fmt, topic, hook, *, impressions=None, likes=None,
         comments=None, shares=None, followers=None, status="posted"):
    return {
        "item_id": item_id, "target_platform": platform, "source_platform": "substack",
        "topic": topic, "target_format": fmt, "hook": hook, "status": status,
        "date_iso": "2026-05-23", "impressions": impressions, "likes": likes,
        "comments": comments, "shares": shares, "followers_delta": followers,
    }


WEEK = date(2026, 5, 23)


def test_subject_highlights_top_platform_when_signal():
    rows = [
        _row(1, "linkedin", "post", "t1", "h", impressions=1000, likes=100, comments=40, followers=10),
        _row(2, "linkedin", "post", "t2", "h", impressions=1000, likes=90, comments=35, followers=8),
        _row(3, "twitter", "thread", "t3", "h", impressions=1000, likes=5, comments=0),
    ]
    rep = evaluate(rows, campaign_id="c1")
    subj = compose_subject("crypto_trading", rep, WEEK)
    assert "crypto_trading" in subj
    assert "linkedin" in subj
    assert "followers" in subj


def test_subject_falls_back_without_signal():
    rows = [_row(1, "linkedin", "post", "t", "h", status="planned")]
    rep = evaluate(rows, campaign_id="c1")
    subj = compose_subject("crypto_trading", rep, WEEK)
    assert "keep shipping" in subj


def test_body_contains_recommendations_and_tables():
    rows = [
        _row(1, "linkedin", "post", "t1", "winning hook", impressions=1000, likes=100, comments=50, shares=30, followers=12),
        _row(2, "linkedin", "post", "t2", "winning hook", impressions=1000, likes=95, comments=48, shares=28, followers=9),
        _row(3, "tiktok", "short_video", "t3", "weak", impressions=5000, likes=3),
    ]
    rep = evaluate(rows, campaign_id="c1", phase_name="DOUBLE DOWN")
    body = compose_body(niche="crypto_trading", campaign_id="c1", report=rep,
                        week_of=WEEK, phase_name="DOUBLE DOWN", app_url="https://x.app")
    assert "WHAT TO DO NEXT WEEK" in body
    assert "BY PLATFORM" in body
    assert "DOUBLE DOWN" in body
    assert "https://x.app/Self_Mining" in body


def test_build_review_returns_subject_and_body():
    rows = [
        _row(1, "linkedin", "post", "t1", "h", impressions=1000, likes=80, comments=30),
        _row(2, "linkedin", "post", "t2", "h", impressions=1000, likes=70, comments=25),
        _row(3, "substack", "longform_text", "t3", "h", impressions=500, likes=40, comments=20),
    ]
    subject, body = build_review(rows, niche="crypto_trading", campaign_id="c1", week_of=WEEK)
    assert subject and body
    assert "weekly dig review" in body


def test_body_handles_empty_outcomes_gracefully():
    rows = [_row(1, "linkedin", "post", "t", "h", status="planned")]
    rep = evaluate(rows, campaign_id="c1")
    body = compose_body(niche="n", campaign_id="c1", report=rep, week_of=WEEK)
    assert "Posts logged" in body
    # no crash, no platform table when there's nothing
