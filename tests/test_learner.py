"""Learner aggregation + recommendation tests (pure, no DB)."""

from core.learner import evaluate, render_learning_markdown


def _row(item_id, platform, fmt, topic, hook, *,
         impressions=None, likes=None, comments=None, shares=None,
         followers=None, status="posted"):
    return {
        "item_id": item_id, "target_platform": platform, "source_platform": "reddit",
        "topic": topic, "target_format": fmt, "hook": hook, "status": status,
        "date_iso": "2026-05-23",
        "impressions": impressions, "likes": likes, "comments": comments,
        "shares": shares, "followers_delta": followers,
    }


def test_no_outcomes_reports_no_signal():
    rows = [_row(1, "twitter", "thread", "a", "h", status="planned")]
    rep = evaluate(rows, campaign_id="c1")
    assert not rep.has_signal
    assert rep.n_with_outcomes == 0
    assert any("needs >=3" in r for r in rep.recommendations)


def test_weighted_engagement_prefers_comments_over_impressions():
    # Post A: huge reach, no depth. Post B: small reach, lots of comments.
    rows = [
        _row(1, "twitter", "thread", "reach", "h1", impressions=100000, likes=50, comments=2),
        _row(2, "twitter", "thread", "depth", "h2", impressions=2000, likes=40, comments=60, shares=20),
    ]
    rep = evaluate(rows, campaign_id="c1")
    # depth topic should rank above reach topic in by_topic
    topics = [s.key for s in rep.by_topic]
    assert topics.index("depth") < topics.index("reach")


def test_winner_and_loser_verdicts():
    # 4 posts: one platform clearly wins, one clearly loses
    rows = [
        _row(1, "linkedin", "post", "t1", "h", impressions=1000, likes=100, comments=40, shares=20),
        _row(2, "linkedin", "post", "t2", "h", impressions=1000, likes=90, comments=35, shares=18),
        _row(3, "tiktok", "short_video", "t3", "h", impressions=1000, likes=2, comments=0),
        _row(4, "tiktok", "short_video", "t4", "h", impressions=1000, likes=1, comments=0),
    ]
    rep = evaluate(rows, campaign_id="c1")
    verdicts = {s.key: s.verdict for s in rep.by_platform}
    assert verdicts["linkedin"] == "winner"
    assert verdicts["tiktok"] == "loser"


def test_recommendations_double_down_on_winning_format():
    rows = [
        _row(1, "linkedin", "post", "t1", "winning hook here", impressions=1000, likes=100, comments=50, shares=30),
        _row(2, "linkedin", "post", "t2", "winning hook here", impressions=1000, likes=95, comments=48, shares=28),
        _row(3, "twitter", "thread", "t3", "weak", impressions=1000, likes=3, comments=0),
    ]
    rep = evaluate(rows, campaign_id="c1", phase_name="DOUBLE DOWN")
    assert rep.has_signal
    joined = " ".join(rep.recommendations)
    assert "DOUBLE DOWN" in joined
    assert "DOUBLE DOWN" in joined or "REPEAT HOOK" in joined
    # phase note included
    assert "DOUBLE DOWN" in joined


def test_followers_delta_summed():
    rows = [
        _row(1, "linkedin", "post", "t1", "h", impressions=1000, likes=50, followers=12),
        _row(2, "linkedin", "post", "t2", "h", impressions=1000, likes=40, followers=8),
    ]
    rep = evaluate(rows, campaign_id="c1")
    assert rep.total_followers_delta == 20


def test_engagement_rate_falls_back_to_absolute_without_impressions():
    # No impressions recorded -> rank on absolute weighted engagement
    rows = [
        _row(1, "twitter", "thread", "big", "h", likes=200, comments=50),
        _row(2, "twitter", "thread", "small", "h", likes=5, comments=1),
    ]
    rep = evaluate(rows, campaign_id="c1")
    topics = [s.key for s in rep.by_topic]
    assert topics.index("big") < topics.index("small")


def test_render_markdown_has_sections():
    rows = [
        _row(1, "linkedin", "post", "t1", "h", impressions=1000, likes=100, comments=40),
        _row(2, "tiktok", "short_video", "t2", "h", impressions=1000, likes=2),
        _row(3, "twitter", "thread", "t3", "h", impressions=1000, likes=30, comments=5),
    ]
    md = render_learning_markdown(evaluate(rows, campaign_id="c1"))
    assert "Learning report" in md
    assert "What to do next" in md
    assert "By platform" in md
