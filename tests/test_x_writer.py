"""X thread writer tests."""

from datetime import date

from core.arbitrage_engine import find_opportunities
from core.campaign import build_campaign
from core.publisher import briefs_for_date, draft_for_entry
from core.x_writer import (
    PLATFORM_LIMITS,
    ComposedPost,
    TWEET_LIMIT,
    XPost,
    compose_for_platform,
    compose_linkedin_post,
    compose_reddit_post,
    compose_x_thread,
)
from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.sources import get_signals

START = date(2026, 5, 23)


def _first_draft():
    opps = find_opportunities(
        get_signals("crypto_trading"), niche="crypto_trading", max_results=30,
    )
    camp = build_campaign(CRYPTO_TRADING_CONTENT, opps, today=START)
    real = [e for e in camp.calendar.entries
            if not (e.topic.startswith("[") and e.topic.endswith("]"))]
    return draft_for_entry(camp, real[0])


def test_compose_returns_xpost_with_tweets():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    assert isinstance(post, XPost)
    assert len(post.tweets) >= 3


def test_every_tweet_within_limit():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    assert post.over_limit() == ()
    assert post.is_postable()
    assert all(len(t) <= TWEET_LIMIT for t in post.tweets)


def test_char_counts_match_tweets():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    assert post.char_counts() == tuple(len(t) for t in post.tweets)


def test_fill_slots_flagged():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    # The honest composer leaves explicit [fill: ...] slots for real data.
    assert post.fill_slots(), "expected at least one [fill:] slot to flag"


def test_alt_hooks_pulled_from_pack():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    assert post.alt_hooks == CRYPTO_TRADING_CONTENT.platform_hooks["twitter"]


def test_operator_notes_warn_against_fabrication():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    joined = " ".join(post.operator_notes).lower()
    assert "invent" in joined or "fabricat" in joined


def test_deterministic():
    d = _first_draft()
    assert compose_x_thread(d, CRYPTO_TRADING_CONTENT).tweets == \
        compose_x_thread(d, CRYPTO_TRADING_CONTENT).tweets


def test_works_without_niche_content():
    """Composer degrades gracefully with no pack (no alt hooks / notes from pack)."""
    post = compose_x_thread(_first_draft(), None)
    assert post.tweets
    assert post.alt_hooks == ()
    assert post.is_postable()


def test_paste_text_is_numbered_and_has_counts():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    text = post.to_paste_text()
    assert "Tweet 1/" in text
    assert "chars)" in text
    assert post.topic in text


def test_to_dict_roundtrips_tweets():
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    d = post.to_dict()
    assert d["tweets"] == list(post.tweets)
    assert d["niche"] == post.niche


def test_to_post_to_x_json_shape():
    """Must match the post_to_x.py queue format: {'name', 'tweets'}."""
    post = compose_x_thread(_first_draft(), CRYPTO_TRADING_CONTENT)
    j = post.to_post_to_x_json()
    assert set(j.keys()) == {"name", "tweets"}
    assert j["tweets"] == list(post.tweets)
    assert post.topic in j["name"]


# ---------------- LinkedIn / Reddit composers ----------------

def test_linkedin_post_within_limit_and_flags_fill():
    post = compose_linkedin_post(_first_draft(), CRYPTO_TRADING_CONTENT)
    assert isinstance(post, ComposedPost)
    assert post.platform == "linkedin"
    assert post.is_postable()
    assert len(post.body) <= PLATFORM_LIMITS["linkedin"]
    assert post.fill_slots()


def test_reddit_post_has_title_and_body():
    post = compose_reddit_post(_first_draft(), CRYPTO_TRADING_CONTENT)
    assert post.platform == "reddit"
    assert post.title and post.body
    assert len(post.title) <= PLATFORM_LIMITS["reddit_title"]
    assert post.is_postable()


def test_composers_warn_against_fabrication():
    for fn in (compose_linkedin_post, compose_reddit_post):
        post = fn(_first_draft(), CRYPTO_TRADING_CONTENT)
        assert "invent" in " ".join(post.operator_notes).lower()


def test_dispatch_returns_correct_type():
    d = _first_draft()
    assert isinstance(compose_for_platform(d, CRYPTO_TRADING_CONTENT, "twitter"), XPost)
    assert isinstance(compose_for_platform(d, CRYPTO_TRADING_CONTENT, "linkedin"), ComposedPost)
    assert isinstance(compose_for_platform(d, CRYPTO_TRADING_CONTENT, "reddit"), ComposedPost)
    # Unsupported platform falls back to an X thread.
    assert isinstance(compose_for_platform(d, CRYPTO_TRADING_CONTENT, "tiktok"), XPost)


def test_dispatch_defaults_to_native_target():
    d = _first_draft()
    out = compose_for_platform(d, CRYPTO_TRADING_CONTENT)  # no platform arg
    # native target of the first real entry; just assert it produced something valid
    assert out.is_postable()


def test_single_unit_paste_text_renders():
    post = compose_reddit_post(_first_draft(), CRYPTO_TRADING_CONTENT)
    text = post.to_paste_text()
    assert "TITLE" in text and "BODY" in text


def test_composers_degrade_without_pack():
    d = _first_draft()
    assert compose_linkedin_post(d, None).is_postable()
    assert compose_reddit_post(d, None).is_postable()
