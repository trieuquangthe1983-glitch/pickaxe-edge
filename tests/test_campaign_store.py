"""campaign_store SQLite persistence tests (isolated temp DB)."""

import pytest

from core import campaign_store as cs


@pytest.fixture()
def db(tmp_path):
    return str(tmp_path / "test.db")


def test_save_and_get_campaign(db):
    cs.save_campaign(
        campaign_id="c1", niche="crypto_trading", title="T",
        created_on="2026-05-23", primary_topic="btc etf",
        target_platform="linkedin", horizon_days=90, goal_posts=60, db_path=db,
    )
    got = cs.get_campaign("c1", db_path=db)
    assert got is not None
    assert got["niche"] == "crypto_trading"
    assert got["target_platform"] == "linkedin"
    assert got["status"] == "active"


def test_get_missing_campaign_returns_none(db):
    assert cs.get_campaign("nope", db_path=db) is None


def test_list_campaigns(db):
    cs.save_campaign(campaign_id="c1", niche="n1", title="T1",
                     created_on="2026-05-01", primary_topic="t",
                     target_platform="twitter", horizon_days=90, goal_posts=60, db_path=db)
    cs.save_campaign(campaign_id="c2", niche="n2", title="T2",
                     created_on="2026-05-02", primary_topic="t",
                     target_platform="reddit", horizon_days=90, goal_posts=60, db_path=db)
    rows = cs.list_campaigns(db_path=db)
    assert len(rows) == 2
    # newest first
    assert rows[0]["campaign_id"] == "c2"


def test_add_item_and_list(db):
    cs.save_campaign(campaign_id="c1", niche="n", title="T",
                     created_on="2026-05-23", primary_topic="t",
                     target_platform="twitter", horizon_days=90, goal_posts=60, db_path=db)
    iid = cs.add_content_item(
        campaign_id="c1", date_iso="2026-05-23", target_platform="twitter",
        source_platform="reddit", topic="btc etf", target_format="thread",
        hook="The basis curve...", db_path=db,
    )
    assert iid > 0
    items = cs.list_items("c1", db_path=db)
    assert len(items) == 1
    assert items[0].topic == "btc etf"
    assert items[0].status == "planned"


def test_mark_item_status_and_url(db):
    cs.save_campaign(campaign_id="c1", niche="n", title="T",
                     created_on="2026-05-23", primary_topic="t",
                     target_platform="twitter", horizon_days=90, goal_posts=60, db_path=db)
    iid = cs.add_content_item(
        campaign_id="c1", date_iso="2026-05-23", target_platform="twitter",
        source_platform="reddit", topic="t", target_format="thread", hook="h", db_path=db,
    )
    cs.mark_item_status(iid, "posted", url="https://x.com/p/1", db_path=db)
    items = cs.list_items("c1", db_path=db)
    assert items[0].status == "posted"
    assert items[0].url == "https://x.com/p/1"


def test_record_outcome_upsert(db):
    cs.save_campaign(campaign_id="c1", niche="n", title="T",
                     created_on="2026-05-23", primary_topic="t",
                     target_platform="twitter", horizon_days=90, goal_posts=60, db_path=db)
    iid = cs.add_content_item(
        campaign_id="c1", date_iso="2026-05-23", target_platform="twitter",
        source_platform="reddit", topic="t", target_format="thread", hook="h", db_path=db,
    )
    cs.record_outcome(iid, impressions=1000, likes=50, comments=10, db_path=db)
    outs = cs.list_outcomes("c1", db_path=db)
    assert len(outs) == 1 and outs[0].impressions == 1000
    # upsert overwrites
    cs.record_outcome(iid, impressions=2000, likes=80, db_path=db)
    outs = cs.list_outcomes("c1", db_path=db)
    assert len(outs) == 1 and outs[0].impressions == 2000


def test_items_with_outcomes_left_join(db):
    cs.save_campaign(campaign_id="c1", niche="n", title="T",
                     created_on="2026-05-23", primary_topic="t",
                     target_platform="twitter", horizon_days=90, goal_posts=60, db_path=db)
    i1 = cs.add_content_item(
        campaign_id="c1", date_iso="2026-05-23", target_platform="twitter",
        source_platform="reddit", topic="a", target_format="thread", hook="h1", db_path=db,
    )
    i2 = cs.add_content_item(
        campaign_id="c1", date_iso="2026-05-24", target_platform="linkedin",
        source_platform="reddit", topic="b", target_format="post", hook="h2", db_path=db,
    )
    cs.record_outcome(i1, impressions=1000, likes=50, comments=10, db_path=db)
    rows = cs.items_with_outcomes("c1", db_path=db)
    assert len(rows) == 2
    by_id = {r["item_id"]: r for r in rows}
    assert by_id[i1]["impressions"] == 1000
    assert by_id[i2]["impressions"] is None  # no outcome yet
