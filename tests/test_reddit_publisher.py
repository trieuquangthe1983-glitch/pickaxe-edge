"""RedditPublisher tests — fully mocked (no network)."""

from core.publisher import PostDraft, RedditPublisher, publisher_from_env


def _draft(platform="reddit") -> PostDraft:
    return PostDraft(
        campaign_id="c1", niche="crypto_trading", date_iso="2026-05-23",
        target_platform=platform, source_platform="substack",
        topic="perp basis decay 101", target_format="discussion",
        hook="The basis curve is telling us something nobody's saying:",
        body_outline=("Claim", "Evidence", "Counter-argument", "CTA"),
        cta="What's your read on the term structure?",
        estimated_minutes=60,
    )


def _pub(**over) -> RedditPublisher:
    cfg = dict(client_id="cid", client_secret="csec", username="u",
               password="p", subreddit="CryptoCurrency")
    cfg.update(over)
    return RedditPublisher(**cfg)


def _ok_token(url, data, headers):
    assert url.endswith("/api/v1/access_token")
    assert headers["Authorization"].startswith("Basic ")
    return {"access_token": "tok123", "token_type": "bearer"}


def _ok_submit(url, data, headers):
    assert headers["Authorization"] == "bearer tok123"
    return {"json": {"errors": [], "data": {"url": "https://reddit.com/r/x/comments/abc"}}}


def test_skips_non_reddit_drafts():
    res = _pub().publish(_draft(platform="twitter"))
    assert not res.ok and "skipped" in res.detail


def test_missing_credentials_fails_clearly():
    res = _pub(client_id="").publish(_draft())
    assert not res.ok and "not fully configured" in res.detail


def test_posts_reddit_draft_successfully():
    res = _pub().publish(_draft(), fetch_token=_ok_token, fetch_submit=_ok_submit)
    assert res.ok
    assert "r/CryptoCurrency" in res.detail
    assert "reddit.com/r/x/comments/abc" in res.detail


def test_title_truncated_to_300():
    long_hook = "x" * 500
    d = _draft()
    d = PostDraft(**{**d.__dict__, "hook": long_hook})
    pub = _pub()
    assert len(pub._build_title(d)) == 300


def test_selftext_includes_outline_and_cta():
    text = _pub()._build_selftext(_draft())
    assert "1. Claim" in text
    assert "term structure" in text  # the CTA
    assert "Validated on substack" in text


def test_token_failure_surfaces():
    def bad_token(url, data, headers):
        return {"error": "invalid_grant"}  # no access_token
    res = _pub().publish(_draft(), fetch_token=bad_token, fetch_submit=_ok_submit)
    assert not res.ok and "failed" in res.detail


def test_reddit_rejection_surfaces():
    def reject(url, data, headers):
        return {"json": {"errors": [["RATELIMIT", "you are doing that too much", "ratelimit"]]}}
    res = _pub().publish(_draft(), fetch_token=_ok_token, fetch_submit=reject)
    assert not res.ok and "rejected" in res.detail
    assert "RATELIMIT" in res.detail


def test_submit_network_error_surfaces():
    def boom(url, data, headers):
        raise RuntimeError("connection reset")
    res = _pub().publish(_draft(), fetch_token=_ok_token, fetch_submit=boom)
    assert not res.ok and "failed" in res.detail


def test_publisher_from_env_builds_reddit():
    pub = publisher_from_env({
        "PICKAXE_PUBLISHER": "reddit",
        "REDDIT_CLIENT_ID": "cid", "REDDIT_CLIENT_SECRET": "csec",
        "REDDIT_USERNAME": "u", "REDDIT_PASSWORD": "p",
        "REDDIT_SUBREDDIT": "CryptoCurrency",
    })
    assert pub.name == "reddit"
    assert pub.subreddit == "CryptoCurrency"


def test_token_uses_password_grant_payload():
    captured = {}
    def cap_token(url, data, headers):
        captured["data"] = data.decode()
        return {"access_token": "t"}
    _pub().publish(_draft(), fetch_token=cap_token, fetch_submit=_ok_submit)
    assert "grant_type=password" in captured["data"]
    assert "username=u" in captured["data"]
