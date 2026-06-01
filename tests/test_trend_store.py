"""Tests for trend_store — SQLite snapshot + entitlement persistence."""

from __future__ import annotations

import pytest

from core.trend_store import (
    StoredEntitlement,
    compute_velocities,
    count_snapshots,
    delete_entitlement,
    falling_topics,
    list_entitlements_for_email,
    rising_topics,
    save_snapshot,
    upsert_entitlement,
)
from core.types import PlatformSignal


@pytest.fixture
def db(tmp_path):
    return str(tmp_path / "test.db")


def _sig(platform, topic, score, supply=5, sample=10, niche="ai_engineering"):
    return PlatformSignal(
        platform=platform, niche=niche, topic=topic,
        engagement_score=score, supply_count=supply, sample_size=sample,
    )


# ---------------- snapshot tests ----------------

def test_save_snapshot_returns_id_and_counts(db):
    sid = save_snapshot(
        [_sig("reddit", "llm", 0.5)], niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    assert sid > 0
    assert count_snapshots("ai_engineering", db_path=db) == 1


def test_compute_velocity_rising(db):
    save_snapshot(
        [_sig("reddit", "llm", 0.3)],
        niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    save_snapshot(
        [_sig("reddit", "llm", 0.8)],
        niche="ai_engineering",
        captured_at=1700000000 + 10 * 86400, db_path=db,
    )
    vels = compute_velocities(
        "ai_engineering", db_path=db, now_unix=1700000000 + 11 * 86400,
    )
    assert len(vels) == 1
    v = vels[0]
    assert v.direction == "rising"
    assert v.slope_per_day > 0
    assert v.first_score == 0.3
    assert v.last_score == 0.8


def test_compute_velocity_falling(db):
    save_snapshot(
        [_sig("reddit", "x", 0.8)],
        niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    save_snapshot(
        [_sig("reddit", "x", 0.2)],
        niche="ai_engineering",
        captured_at=1700000000 + 10 * 86400, db_path=db,
    )
    vels = compute_velocities(
        "ai_engineering", db_path=db, now_unix=1700000000 + 11 * 86400,
    )
    assert vels[0].direction == "falling"
    assert vels[0].slope_per_day < 0


def test_compute_velocity_flat(db):
    for i in range(3):
        save_snapshot(
            [_sig("reddit", "x", 0.5)],
            niche="ai_engineering",
            captured_at=1700000000 + i * 86400, db_path=db,
        )
    vels = compute_velocities(
        "ai_engineering", db_path=db, now_unix=1700000000 + 10 * 86400,
    )
    assert vels[0].direction == "flat"


def test_compute_skips_topics_below_min_samples(db):
    save_snapshot(
        [_sig("reddit", "x", 0.5)],
        niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    vels = compute_velocities(
        "ai_engineering", db_path=db, now_unix=1700000000 + 10 * 86400,
    )
    assert vels == []


def test_window_excludes_old_snapshots(db):
    save_snapshot(
        [_sig("reddit", "x", 0.3)],
        niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    save_snapshot(
        [_sig("reddit", "x", 0.8)],
        niche="ai_engineering",
        # 200 days later — outside default 90d window if now is at end
        captured_at=1700000000 + 200 * 86400, db_path=db,
    )
    vels = compute_velocities(
        "ai_engineering", db_path=db,
        window_days=90,
        now_unix=1700000000 + 201 * 86400,
    )
    # Only the recent one is in-window -> not enough samples -> empty
    assert vels == []


def test_rising_and_falling_helpers(db):
    save_snapshot(
        [_sig("reddit", "up", 0.2), _sig("reddit", "down", 0.9)],
        niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    save_snapshot(
        [_sig("reddit", "up", 0.9), _sig("reddit", "down", 0.2)],
        niche="ai_engineering",
        captured_at=1700000000 + 10 * 86400, db_path=db,
    )
    now = 1700000000 + 11 * 86400
    rising = rising_topics("ai_engineering", db_path=db, now_unix=now)
    falling = falling_topics("ai_engineering", db_path=db, now_unix=now)
    assert [v.topic for v in rising] == ["up"]
    assert [v.topic for v in falling] == ["down"]


def test_save_snapshot_filters_by_niche(db):
    save_snapshot(
        [_sig("reddit", "a", 0.5, niche="ai_engineering"),
         _sig("reddit", "b", 0.5, niche="crypto_trading")],
        niche="ai_engineering",
        captured_at=1700000000, db_path=db,
    )
    # Only the ai_engineering signal should be persisted to this snapshot
    vels = compute_velocities(
        "ai_engineering", db_path=db,
        min_samples=1, now_unix=1700000000 + 1,
    )
    # min_samples=1 so the single record is included
    assert {v.topic for v in vels} == {"a"}


# ---------------- entitlement tests ----------------

def test_upsert_and_list_entitlements(db):
    upsert_entitlement(
        "raw-token-A",
        email="alice@example.com",
        niche="ai_engineering",
        issued_at=1700000000,
        expires_at=1700000000 + 90 * 86400,
        now_unix=1700000005,
        db_path=db,
    )
    rows = list_entitlements_for_email("alice@example.com", db_path=db)
    assert len(rows) == 1
    assert rows[0].niche == "ai_engineering"
    assert rows[0].email == "alice@example.com"


def test_upsert_updates_existing_token(db):
    upsert_entitlement(
        "raw-token-A", email="a@x.com", niche="ai_engineering",
        issued_at=1, expires_at=100, now_unix=10, db_path=db,
    )
    upsert_entitlement(
        "raw-token-A", email="a@x.com", niche="ai_engineering",
        issued_at=1, expires_at=200, now_unix=50, db_path=db,
    )
    rows = list_entitlements_for_email("a@x.com", db_path=db)
    assert len(rows) == 1
    assert rows[0].expires_at == 200
    assert rows[0].last_seen == 50


def test_token_is_not_stored_in_plaintext(db):
    raw = "secret-token-do-not-leak"
    upsert_entitlement(
        raw, email="a@x.com", niche="ai_engineering",
        issued_at=1, expires_at=100, db_path=db,
    )
    # Read raw DB file to confirm the secret string is not present.
    with open(db, "rb") as f:
        contents = f.read()
    assert raw.encode("utf-8") not in contents


def test_delete_entitlement(db):
    upsert_entitlement(
        "tok", email="a@x.com", niche="ai_engineering",
        issued_at=1, expires_at=100, db_path=db,
    )
    assert delete_entitlement("tok", db_path=db) is True
    assert list_entitlements_for_email("a@x.com", db_path=db) == []
