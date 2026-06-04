"""SQLite snapshot store for trend velocity + buyer dashboard persistence.

Two responsibilities, one schema, one connection — kept deliberately simple:

1. `snapshots` + `snapshot_signals` — capture PlatformSignal lists over time
   so we can compute trend velocity (rising / falling topics).
2. `entitlements` — persist verified token payloads so the Buyer Dashboard
   remembers them across sessions. Tokens themselves are NEVER stored — we
   keep a SHA-256 hash so revealing the DB does not leak refreshable tokens.

Path resolution:
- Env var `PICKAXE_DB_PATH` overrides everything.
- Tests inject `db_path` directly.
- Default: `~/.pickaxe-edge/snapshots.db` (created on first use).

Streamlit Cloud has ephemeral disk, so the snapshot store only meaningfully
persists on Render / local dev / Docker-with-volume. Buyer Dashboard
entitlements work everywhere — buyers re-enter tokens if state is lost.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .types import Platform, PlatformSignal


def default_db_path() -> str:
    env = os.environ.get("PICKAXE_DB_PATH")
    if env:
        return env
    home = Path.home() / ".pickaxe-edge"
    home.mkdir(parents=True, exist_ok=True)
    return str(home / "snapshots.db")


def _ensure_parent_dir(db_path: str) -> None:
    """Create the DB's parent directory if missing, so sqlite can open the file.

    Prevents 'unable to open database file' when PICKAXE_DB_PATH points at a
    directory that doesn't exist yet (e.g. a fresh Render disk, or a path copied
    from another OS). Failures are swallowed — the connect attempt will surface
    a clear error if the path is truly unusable.
    """
    try:
        parent = Path(db_path).expanduser().parent
        if str(parent):
            parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass


_SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    niche        TEXT NOT NULL,
    captured_at  INTEGER NOT NULL,
    source       TEXT NOT NULL DEFAULT 'merged'
);
CREATE INDEX IF NOT EXISTS idx_snapshots_niche_time
    ON snapshots(niche, captured_at);

CREATE TABLE IF NOT EXISTS snapshot_signals (
    snapshot_id      INTEGER NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    platform         TEXT NOT NULL,
    topic            TEXT NOT NULL,
    engagement_score REAL NOT NULL,
    supply_count     INTEGER NOT NULL,
    sample_size      INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshot_signals_topic
    ON snapshot_signals(snapshot_id, platform, topic);

CREATE TABLE IF NOT EXISTS entitlements (
    token_hash   TEXT PRIMARY KEY,
    email        TEXT NOT NULL,
    niche        TEXT NOT NULL,
    issued_at    INTEGER NOT NULL,
    expires_at   INTEGER NOT NULL,
    last_seen    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entitlements_email
    ON entitlements(email);

CREATE TABLE IF NOT EXISTS used_payments (
    tx_hash     TEXT PRIMARY KEY,   -- on-chain tx, lowercased; redeemed once
    email       TEXT NOT NULL,
    niche       TEXT NOT NULL,
    redeemed_at INTEGER NOT NULL
);
"""


@contextmanager
def _connect(db_path: str):
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(_SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


# ---------------- snapshot API ----------------

@dataclass(frozen=True)
class TrendVelocity:
    niche: str
    platform: Platform
    topic: str
    slope_per_day: float       # change in engagement_score per day
    first_score: float
    last_score: float
    samples: int
    span_days: float           # time between first and last snapshot
    direction: str             # 'rising' / 'falling' / 'flat'


def save_snapshot(
    signals: Iterable[PlatformSignal],
    *,
    niche: str,
    captured_at: int | None = None,
    source: str = "merged",
    db_path: str | None = None,
) -> int:
    """Persist one snapshot of signals. Returns the snapshot id."""
    if captured_at is None:
        captured_at = int(time.time())
    path = db_path or default_db_path()
    rows = [
        (s.platform, s.topic, s.engagement_score, s.supply_count, s.sample_size)
        for s in signals if s.niche == niche
    ]
    with _connect(path) as conn:
        cur = conn.execute(
            "INSERT INTO snapshots (niche, captured_at, source) VALUES (?, ?, ?)",
            (niche, captured_at, source),
        )
        sid = cur.lastrowid
        if rows:
            conn.executemany(
                "INSERT INTO snapshot_signals "
                "(snapshot_id, platform, topic, engagement_score, supply_count, sample_size) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [(sid, *r) for r in rows],
            )
    return sid


def count_snapshots(niche: str, *, db_path: str | None = None) -> int:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "SELECT COUNT(*) FROM snapshots WHERE niche = ?", (niche,),
        )
        return int(cur.fetchone()[0])


def compute_velocities(
    niche: str,
    *,
    window_days: int = 90,
    min_samples: int = 2,
    db_path: str | None = None,
    now_unix: int | None = None,
) -> list[TrendVelocity]:
    """Compute per-(platform, topic) velocity over the last `window_days`.

    Slope is OLS on engagement_score vs time-in-days. Topics with fewer than
    `min_samples` distinct snapshots in the window are skipped.
    """
    path = db_path or default_db_path()
    if now_unix is None:
        now_unix = int(time.time())
    since = now_unix - window_days * 86400

    with _connect(path) as conn:
        cur = conn.execute(
            """
            SELECT s.captured_at, ss.platform, ss.topic, ss.engagement_score
              FROM snapshots s
              JOIN snapshot_signals ss ON ss.snapshot_id = s.id
             WHERE s.niche = ?
               AND s.captured_at >= ?
             ORDER BY s.captured_at ASC
            """,
            (niche, since),
        )
        rows = cur.fetchall()

    grouped: dict[tuple[str, str], list[tuple[int, float]]] = {}
    for ts, platform, topic, score in rows:
        grouped.setdefault((platform, topic), []).append((int(ts), float(score)))

    out: list[TrendVelocity] = []
    for (platform, topic), pts in grouped.items():
        if len(pts) < min_samples:
            continue
        pts.sort()
        xs = [(t - pts[0][0]) / 86400.0 for t, _ in pts]   # days from first
        ys = [s for _, s in pts]
        n = len(pts)
        mean_x = sum(xs) / n
        mean_y = sum(ys) / n
        num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
        den = sum((x - mean_x) ** 2 for x in xs)
        slope = num / den if den > 0 else 0.0
        span = xs[-1]
        direction = (
            "rising"  if slope >  0.001 else
            "falling" if slope < -0.001 else
            "flat"
        )
        out.append(TrendVelocity(
            niche=niche, platform=platform, topic=topic,  # type: ignore[arg-type]
            slope_per_day=round(slope, 6),
            first_score=round(ys[0], 4),
            last_score=round(ys[-1], 4),
            samples=n,
            span_days=round(span, 2),
            direction=direction,
        ))
    return out


def rising_topics(
    niche: str,
    *,
    top_n: int = 10,
    db_path: str | None = None,
    window_days: int = 90,
    now_unix: int | None = None,
) -> list[TrendVelocity]:
    vels = compute_velocities(
        niche, db_path=db_path, window_days=window_days, now_unix=now_unix,
    )
    vels.sort(key=lambda v: v.slope_per_day, reverse=True)
    return [v for v in vels if v.direction == "rising"][:top_n]


def falling_topics(
    niche: str,
    *,
    top_n: int = 10,
    db_path: str | None = None,
    window_days: int = 90,
    now_unix: int | None = None,
) -> list[TrendVelocity]:
    vels = compute_velocities(
        niche, db_path=db_path, window_days=window_days, now_unix=now_unix,
    )
    vels.sort(key=lambda v: v.slope_per_day)
    return [v for v in vels if v.direction == "falling"][:top_n]


# ---------------- entitlement API ----------------

def _token_hash(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class StoredEntitlement:
    email: str
    niche: str
    issued_at: int
    expires_at: int
    last_seen: int


def upsert_entitlement(
    raw_token: str,
    *,
    email: str,
    niche: str,
    issued_at: int,
    expires_at: int,
    now_unix: int | None = None,
    db_path: str | None = None,
) -> None:
    """Store / refresh an entitlement. Token is hashed; raw is never written."""
    path = db_path or default_db_path()
    last_seen = now_unix if now_unix is not None else int(time.time())
    with _connect(path) as conn:
        conn.execute(
            """
            INSERT INTO entitlements
                (token_hash, email, niche, issued_at, expires_at, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(token_hash) DO UPDATE SET
                last_seen = excluded.last_seen,
                expires_at = excluded.expires_at
            """,
            (_token_hash(raw_token), email, niche, issued_at, expires_at, last_seen),
        )


def list_entitlements_for_email(
    email: str, *, db_path: str | None = None,
) -> list[StoredEntitlement]:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "SELECT email, niche, issued_at, expires_at, last_seen "
            "FROM entitlements WHERE email = ? ORDER BY last_seen DESC",
            (email,),
        )
        return [
            StoredEntitlement(
                email=r[0], niche=r[1],
                issued_at=int(r[2]), expires_at=int(r[3]), last_seen=int(r[4]),
            )
            for r in cur.fetchall()
        ]


def delete_entitlement(
    raw_token: str, *, db_path: str | None = None,
) -> bool:
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "DELETE FROM entitlements WHERE token_hash = ?",
            (_token_hash(raw_token),),
        )
        return cur.rowcount > 0


# ---------------- crypto-payment anti-replay API ----------------

def is_payment_used(tx_hash: str, *, db_path: str | None = None) -> bool:
    """True if this on-chain tx has already been redeemed for a pack."""
    path = db_path or default_db_path()
    with _connect(path) as conn:
        cur = conn.execute(
            "SELECT 1 FROM used_payments WHERE tx_hash = ?",
            ((tx_hash or "").strip().lower(),),
        )
        return cur.fetchone() is not None


def mark_payment_used(
    tx_hash: str, email: str, niche: str,
    *, now_unix: int | None = None, db_path: str | None = None,
) -> None:
    """Record a redeemed tx. Idempotent (INSERT OR IGNORE on the PK)."""
    path = db_path or default_db_path()
    ts = now_unix if now_unix is not None else int(time.time())
    with _connect(path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO used_payments (tx_hash, email, niche, redeemed_at) "
            "VALUES (?, ?, ?, ?)",
            ((tx_hash or "").strip().lower(), email, niche, ts),
        )
