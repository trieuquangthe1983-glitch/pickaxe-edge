"""The learning loop — track, aggregate, evaluate, optimize.

Input: content items + their measured outcomes (from campaign_store).
Output: a structured diagnosis the operator (and the next day's plan) can act on.

Design principle: be HONEST about engagement quality. A post with 100k
impressions and 5 comments is worse than one with 2k impressions and 50
comments — depth beats reach for building a real audience. So the core metric
is an *engagement rate* weighted toward active engagement (comments, shares)
over passive (impressions), mirroring the edge_scorer philosophy.

Pure functions over plain dicts so this is trivially testable and has no DB
dependency — the store hands it `items_with_outcomes(...)` rows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median
from typing import Iterable

# Weights: active engagement counts far more than passive impressions.
_W_LIKE = 1.0
_W_COMMENT = 4.0
_W_SHARE = 6.0


def _weighted_engagement(row: dict) -> float | None:
    """Weighted engagement count. None if the post has no recorded outcome."""
    if row.get("likes") is None and row.get("comments") is None \
            and row.get("shares") is None and row.get("impressions") is None:
        return None
    likes = row.get("likes") or 0
    comments = row.get("comments") or 0
    shares = row.get("shares") or 0
    return _W_LIKE * likes + _W_COMMENT * comments + _W_SHARE * shares


def _engagement_rate(row: dict) -> float | None:
    """Weighted engagement per 1k impressions. None if no impressions recorded."""
    we = _weighted_engagement(row)
    if we is None:
        return None
    impressions = row.get("impressions") or 0
    if impressions <= 0:
        # No impression data — fall back to raw weighted engagement so the
        # post still ranks, just on an absolute basis.
        return we
    return we / impressions * 1000.0


@dataclass(frozen=True)
class DimensionStat:
    dimension: str          # 'platform' | 'format' | 'hook' | 'topic'
    key: str                # the actual value (e.g. 'twitter')
    n_posts: int
    avg_engagement_rate: float
    total_followers_delta: int
    verdict: str            # 'winner' | 'neutral' | 'loser'


@dataclass(frozen=True)
class LearningReport:
    campaign_id: str
    n_posted: int
    n_with_outcomes: int
    baseline_engagement_rate: float       # median across posts with outcomes
    by_platform: tuple[DimensionStat, ...]
    by_format: tuple[DimensionStat, ...]
    by_hook: tuple[DimensionStat, ...]
    by_topic: tuple[DimensionStat, ...]
    total_followers_delta: int
    recommendations: tuple[str, ...]

    @property
    def has_signal(self) -> bool:
        return self.n_with_outcomes >= 3


def _aggregate(rows: list[dict], dim_key: str, baseline: float) -> list[DimensionStat]:
    """Group rows by a dimension, compute avg engagement rate + winner/loser verdict."""
    groups: dict[str, list[float]] = {}
    followers: dict[str, int] = {}
    for r in rows:
        rate = _engagement_rate(r)
        if rate is None:
            continue
        key = str(r.get(dim_key) or "(none)")
        groups.setdefault(key, []).append(rate)
        followers[key] = followers.get(key, 0) + (r.get("followers_delta") or 0)

    stats: list[DimensionStat] = []
    for key, rates in groups.items():
        avg = sum(rates) / len(rates)
        # winner if comfortably above baseline, loser if comfortably below
        if baseline > 0 and avg >= 1.25 * baseline:
            verdict = "winner"
        elif baseline > 0 and avg <= 0.75 * baseline:
            verdict = "loser"
        else:
            verdict = "neutral"
        stats.append(DimensionStat(
            dimension=dim_key, key=key, n_posts=len(rates),
            avg_engagement_rate=round(avg, 3),
            total_followers_delta=followers.get(key, 0),
            verdict=verdict,
        ))
    stats.sort(key=lambda s: s.avg_engagement_rate, reverse=True)
    return stats


def _recommendations(
    report_parts: dict,
    *,
    n_with_outcomes: int,
    phase_name: str | None,
) -> list[str]:
    recs: list[str] = []
    if n_with_outcomes < 3:
        recs.append(
            f"Only {n_with_outcomes} posts have outcome data. Keep shipping and "
            "logging — the learner needs >=3 measured posts to find a signal."
        )
        return recs

    by_platform = report_parts["platform"]
    by_format = report_parts["format"]
    by_hook = report_parts["hook"]
    by_topic = report_parts["topic"]

    # Winners to double down on
    top_format = next((s for s in by_format if s.verdict == "winner"), None)
    if top_format:
        recs.append(
            f"DOUBLE DOWN: '{top_format.key}' format averages "
            f"{top_format.avg_engagement_rate} engagement/1k — produce more of it."
        )
    top_hook = next((s for s in by_hook if s.verdict == "winner"), None)
    if top_hook:
        recs.append(
            f"REPEAT HOOK: the opener '{top_hook.key[:50]}...' is winning — "
            "reuse its structure across topics."
        )
    top_platform = by_platform[0] if by_platform else None
    if top_platform and len(by_platform) > 1:
        recs.append(
            f"CONCENTRATE: '{top_platform.key}' is your strongest platform "
            f"({top_platform.avg_engagement_rate}/1k). Shift effort here before expanding."
        )

    # Losers to cut
    dead_topics = [s.key for s in by_topic if s.verdict == "loser"]
    if dead_topics:
        recs.append(
            f"CUT: bottom-quartile topics returning weak engagement: "
            f"{', '.join(dead_topics[:3])}. Stop producing these."
        )
    dead_formats = [s.key for s in by_format if s.verdict == "loser"]
    if dead_formats:
        recs.append(
            f"DROP FORMAT: {', '.join(dead_formats)} underperform — reallocate "
            "that production time to your winning format."
        )

    if not any(r.startswith(("DOUBLE DOWN", "REPEAT HOOK")) for r in recs):
        recs.append(
            "NO CLEAR WINNER YET: nothing is beating baseline by 25%+. Keep "
            "varying hooks within your best platform until one breaks out."
        )

    if phase_name:
        recs.append(f"(You are in phase {phase_name} — align actions to its exit criteria.)")
    return recs


def evaluate(
    rows: Iterable[dict],
    *,
    campaign_id: str,
    phase_name: str | None = None,
) -> LearningReport:
    """Run the full track->aggregate->evaluate->optimize pass.

    `rows` are items_with_outcomes(...) dicts. Posts without outcomes are
    counted but excluded from rate stats.
    """
    rows = list(rows)
    posted = [r for r in rows if r.get("status") == "posted"]
    with_outcomes = [r for r in rows if _weighted_engagement(r) is not None]

    rates = [_engagement_rate(r) for r in with_outcomes]
    rates = [x for x in rates if x is not None]
    baseline = median(rates) if rates else 0.0

    by_platform = _aggregate(with_outcomes, "target_platform", baseline)
    by_format = _aggregate(with_outcomes, "target_format", baseline)
    by_hook = _aggregate(with_outcomes, "hook", baseline)
    by_topic = _aggregate(with_outcomes, "topic", baseline)

    total_followers = sum(r.get("followers_delta") or 0 for r in with_outcomes)

    recs = _recommendations(
        {"platform": by_platform, "format": by_format,
         "hook": by_hook, "topic": by_topic},
        n_with_outcomes=len(with_outcomes),
        phase_name=phase_name,
    )

    return LearningReport(
        campaign_id=campaign_id,
        n_posted=len(posted),
        n_with_outcomes=len(with_outcomes),
        baseline_engagement_rate=round(baseline, 3),
        by_platform=tuple(by_platform),
        by_format=tuple(by_format),
        by_hook=tuple(by_hook),
        by_topic=tuple(by_topic),
        total_followers_delta=total_followers,
        recommendations=tuple(recs),
    )


def render_learning_markdown(report: LearningReport) -> str:
    lines = [
        f"# Learning report — `{report.campaign_id}`",
        "",
        f"- Posts marked posted: **{report.n_posted}**",
        f"- Posts with outcome data: **{report.n_with_outcomes}**",
        f"- Baseline engagement rate (median): **{report.baseline_engagement_rate}/1k**",
        f"- Net followers delta: **{report.total_followers_delta:+d}**",
        "",
        "## What to do next",
        "",
    ]
    for r in report.recommendations:
        lines.append(f"- {r}")
    lines.append("")

    def _table(title: str, stats: tuple[DimensionStat, ...]) -> list[str]:
        if not stats:
            return []
        out = [f"### {title}", "", "| Key | Posts | Eng/1k | Followers | Verdict |",
               "|---|---|---|---|---|"]
        for s in stats:
            key = s.key if len(s.key) <= 40 else s.key[:37] + "..."
            out.append(
                f"| {key} | {s.n_posts} | {s.avg_engagement_rate} "
                f"| {s.total_followers_delta:+d} | {s.verdict} |"
            )
        out.append("")
        return out

    lines += _table("By platform", report.by_platform)
    lines += _table("By format", report.by_format)
    lines += _table("By topic", report.by_topic)
    return "\n".join(lines)
