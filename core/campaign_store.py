"""SQLite persistence for the self-mining loop.

Three tables, one connection, same conventions as trend_store.py:
- campaigns       : the committed dig (one row per campaign).
- content_items   : every post planned/published (the daily record).
- outcomes        : measured results per content item (the feedback signal).

Path resolution mirrors trend_store: PICKAXE_DB_PATH env overrides; tests inject
db_path; default ~/.pickaxe-edge/snapshots.db (shared file, separate tables).
"""

from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Optional

from .trend_store import _ensure_parent_dir, default_db_path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id   TEXT PRIMARY KEY,
    niche         TEXT NOT NULL,
    title         TEXT NOT NULL,
    created_on    TEXT NOT NULL,
    primary_topic TEXT NOT NULL,
    target_platform TEXT NOT NULL,
    horizon_days  INTEGER NOT NULL,
    goal_posts    INTEGER NOT NULL,
    status        TEXT NOT NULL DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS content_items (
    item_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
    date_iso        TEXT NOT NULL,
    target_platform TEXT NOT NULL,
    source_platform TEXT NOT NULL,
    topic           TEXT NOT NULL,
    target_format   TEXT NOT NULL,
    hook            TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'planned',  -- planned/posted/skipped
    url             TEXT,
    created_at      INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_items_campaign ON content_items(campaign_id, date_iso);

CREATE TABLE IF NOT EXISTS outcomes (
    item_id      INTEGER PRIMARY KEY REFERENCES content_items(item_id) ON DELETE CASCADE,
    impressions  INTEGER NOT NULL DEFAULT 0,
    likes        INTEGER NOT NULL DEFAULT 0,
    comments     INTEGER NOT NULL DEFAULT 0,
    shares       INTEGER NOT NULL DEFAULT 0,
    followers_delta INTEGER NOT NULL DEFAULT 0,
    captured_at  INTEGER NOT NULL
);
"""


@contextmanager
def _connect(db_path: str):
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(_SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


# ----------------------------- dataclasses -----------------------------

@dataclass(frozen=True)
class StoredItem:
    item_id: int
    campaign_id: str
    date_iso: str
    target_platform: str
    source_platform: str
    topic: str
    target_format: str
    hook: str
    status: str
    url: Optional[str]


@dataclass(frozen=True)
class StoredOutcome:
    item_id: int
    impressions: int
    likes: int
    comments: int
    shares: int
    followers_delta: int
    captured_at: int


# ----------------------------- campaign API -----------------------------

def save_campaign(
    *,
    campaign_id: str, niche: str, title: str, created_on: str,
    primary_topic: str, target_platform: str,
    horizon_days: int, goal_posts: int, status: str = "active",
    db_path: str | None = None,
) -> None:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        conn.execute(
            """
            INSERT INTO campaigns
              (campaign_id, niche, title, created_on, primary_topic,
               target_platform, horizon_days, goal_posts, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(campaign_id) DO UPDATE SET
              status = excluded.status,
              goal_posts = excluded.goal_posts,
              horizon_days = excluded.horizon_days
            """,
            (campaign_id, niche, title, created_on, primary_topic,
             target_platform, horizon_days, goal_posts, status),
        )


def get_campaign(campaign_id: str, *, db_path: str | None = None) -> dict | None:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "SELECT campaign_id, niche, title, created_on, primary_topic, "
            "target_platform, horizon_days, goal_posts, status "
            "FROM campaigns WHERE campaign_id = ?", (campaign_id,),
        )
        r = cur.fetchone()
        if not r:
            return None
        return {
            "campaign_id": r[0], "niche": r[1], "title": r[2], "created_on": r[3],
            "primary_topic": r[4], "target_platform": r[5],
            "horizon_days": int(r[6]), "goal_posts": int(r[7]), "status": r[8],
        }


def list_campaigns(*, db_path: str | None = None) -> list[dict]:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "SELECT campaign_id, niche, title, created_on, status "
            "FROM campaigns ORDER BY created_on DESC"
        )
        return [
            {"campaign_id": r[0], "niche": r[1], "title": r[2],
             "created_on": r[3], "status": r[4]}
            for r in cur.fetchall()
        ]


# ----------------------------- content item API -----------------------------

def add_content_item(
    *,
    campaign_id: str, date_iso: str, target_platform: str, source_platform: str,
    topic: str, target_format: str, hook: str,
    status: str = "planned", url: str | None = None,
    now_unix: int | None = None, db_path: str | None = None,
) -> int:
    path = db_path or default_db_path()
    created = now_unix if now_unix is not None else int(time.time())
    with _connect(path) as conn:
        cur = conn.execute(
            """
            INSERT INTO content_items
              (campaign_id, date_iso, target_platform, source_platform,
               topic, target_format, hook, status, url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (campaign_id, date_iso, target_platform, source_platform,
             topic, target_format, hook, status, url, created),
        )
        return int(cur.lastrowid)


def mark_item_status(
    item_id: int, status: str, *, url: str | None = None, db_path: str | None = None,
) -> None:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        if url is not None:
            conn.execute(
                "UPDATE content_items SET status = ?, url = ? WHERE item_id = ?",
                (status, url, item_id),
            )
        else:
            conn.execute(
                "UPDATE content_items SET status = ? WHERE item_id = ?",
                (status, item_id),
            )


def list_items(campaign_id: str, *, db_path: str | None = None) -> list[StoredItem]:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "SELECT item_id, campaign_id, date_iso, target_platform, source_platform, "
            "topic, target_format, hook, status, url "
            "FROM content_items WHERE campaign_id = ? ORDER BY date_iso, item_id",
            (campaign_id,),
        )
        return [
            StoredItem(
                item_id=int(r[0]), campaign_id=r[1], date_iso=r[2],
                target_platform=r[3], source_platform=r[4], topic=r[5],
                target_format=r[6], hook=r[7], status=r[8], url=r[9],
            )
            for r in cur.fetchall()
        ]


# ----------------------------- outcome API -----------------------------

def record_outcome(
    item_id: int, *,
    impressions: int = 0, likes: int = 0, comments: int = 0,
    shares: int = 0, followers_delta: int = 0,
    now_unix: int | None = None, db_path: str | None = None,
) -> None:
    path = db_path or default_db_path()
    captured = now_unix if now_unix is not None else int(time.time())
    with _connect(path) as conn:
        conn.execute(
            """
            INSERT INTO outcomes
              (item_id, impressions, likes, comments, shares, followers_delta, captured_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(item_id) DO UPDATE SET
              impressions = excluded.impressions,
              likes = excluded.likes,
              comments = excluded.comments,
              shares = excluded.shares,
              followers_delta = excluded.followers_delta,
              captured_at = excluded.captured_at
            """,
            (item_id, impressions, likes, comments, shares, followers_delta, captured),
        )


def list_outcomes(campaign_id: str, *, db_path: str | None = None) -> list[StoredOutcome]:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            """
            SELECT o.item_id, o.impressions, o.likes, o.comments, o.shares,
                   o.followers_delta, o.captured_at
              FROM outcomes o
              JOIN content_items ci ON ci.item_id = o.item_id
             WHERE ci.campaign_id = ?
            """,
            (campaign_id,),
        )
        return [
            StoredOutcome(
                item_id=int(r[0]), impressions=int(r[1]), likes=int(r[2]),
                comments=int(r[3]), shares=int(r[4]), followers_delta=int(r[5]),
                captured_at=int(r[6]),
            )
            for r in cur.fetchall()
        ]


def items_with_outcomes(campaign_id: str, *, db_path: str | None = None) -> list[dict]:
    """Join content_items LEFT JOIN outcomes — the learner's raw input."""
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            """
            SELECT ci.item_id, ci.target_platform, ci.source_platform, ci.topic,
                   ci.target_format, ci.hook, ci.status, ci.date_iso,
                   o.impressions, o.likes, o.comments, o.shares, o.followers_delta
              FROM content_items ci
              LEFT JOIN outcomes o ON o.item_id = ci.item_id
             WHERE ci.campaign_id = ?
             ORDER BY ci.date_iso, ci.item_id
            """,
            (campaign_id,),
        )
        rows = []
        for r in cur.fetchall():
            rows.append({
                "item_id": int(r[0]), "target_platform": r[1],
                "source_platform": r[2], "topic": r[3], "target_format": r[4],
                "hook": r[5], "status": r[6], "date_iso": r[7],
                "impressions": int(r[8]) if r[8] is not None else None,
                "likes": int(r[9]) if r[9] is not None else None,
                "comments": int(r[10]) if r[10] is not None else None,
                "shares": int(r[11]) if r[11] is not None else None,
                "followers_delta": int(r[12]) if r[12] is not None else None,
            })
        return rows
