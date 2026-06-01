"""Self-Mining campaign engine — the contrarian core.

Instead of SELLING the arbitrage signal (and destroying it by distributing it),
the seller becomes customer #0: pick ONE real gap, commit to it, and execute a
phased roadmap until an audience is built in that gap. This simultaneously:
  - validates whether the arbitrage thesis is even TRUE (with real outcomes),
  - builds the distribution the seller currently lacks,
  - generates the case study that makes the product sellable,
  - produces real performance data for a defensible moat.

A `Campaign` commits to a niche + a small set of gaps (expandable) and carries a
deterministic 4-phase `Roadmap`. The roadmap is opinionated on purpose — it is
the "pre-built strategic framework" the operator follows day by day.

This module is pure logic (no I/O). Persistence lives in `campaign_store.py`,
daily execution in `publisher.py`, the feedback loop in `learner.py`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import TYPE_CHECKING, Iterable

from .types import ArbitrageOpportunity, Platform
from .content_calendar import ContentCalendar, build_calendar
from .audience_fit import audience_coherence, dig_quality

if TYPE_CHECKING:
    from .vertical_pack import NicheContent


# ----------------------------- Roadmap -----------------------------

@dataclass(frozen=True)
class Phase:
    """One stage of the dig roadmap."""
    name: str
    day_start: int               # 1-based inclusive
    day_end: int                 # inclusive
    objective: str
    kpi_target: str              # the single number that defines success
    exit_criteria: str           # what must be true to advance
    tactics: tuple[str, ...]

    def contains_day(self, day: int) -> bool:
        return self.day_start <= day <= self.day_end


@dataclass(frozen=True)
class Roadmap:
    phases: tuple[Phase, ...]

    def phase_for_day(self, day: int) -> Phase:
        for p in self.phases:
            if p.contains_day(day):
                return p
        # Past the last defined phase -> stay in the final (Expand) phase.
        return self.phases[-1]


def _default_roadmap(primary_gap: ArbitrageOpportunity) -> Roadmap:
    """The opinionated 4-phase dig framework. Days are inclusive ranges."""
    tgt = primary_gap.target_platform
    src = primary_gap.source_platform
    return Roadmap(phases=(
        Phase(
            name="PLANT FLAG",
            day_start=1, day_end=14,
            objective=(
                f"Establish presence on {tgt} around '{primary_gap.topic}', "
                f"the topic already validated on {src}."
            ),
            kpi_target="14 posts shipped; baseline engagement measured.",
            exit_criteria=(
                "Consistent daily posting habit + at least 1 post above the "
                "niche-median engagement."
            ),
            tactics=(
                f"Post daily on {tgt}; do NOT diversify platforms yet.",
                f"Re-use the proven {src} angle; adapt format, keep the insight.",
                "Reply to every comment within 12h to seed the algorithm.",
                "Record every post in the content log — no post goes untracked.",
            ),
        ),
        Phase(
            name="BUILD CADENCE",
            day_start=15, day_end=45,
            objective=(
                f"Daily on {tgt}, weekly cross-post to one secondary platform. "
                "Find which hooks and formats repeat."
            ),
            kpi_target="Positive follower growth rate; top-2 hooks identified.",
            exit_criteria="2 repeatable winning formats confirmed by the learner.",
            tactics=(
                "Keep daily cadence; never miss 2 days in a row.",
                "Run the learner weekly; tag the 2 best-performing hooks.",
                "Batch-produce on a fixed weekly session to protect deep work.",
                "Start a swipe file of your own best openers.",
            ),
        ),
        Phase(
            name="DOUBLE DOWN",
            day_start=46, day_end=75,
            objective=(
                "Concentrate on the winning format/hook the learner surfaced. "
                "Cut the losers ruthlessly."
            ),
            kpi_target="Engagement rate >= 1.5x the Phase-1 baseline.",
            exit_criteria=(
                "One format with reproducible above-median performance over "
                "10+ posts."
            ),
            tactics=(
                "Stop experimenting; exploit the proven format.",
                "Kill any topic in the bottom quartile of the learner ranking.",
                "Increase volume of the winning format, not variety.",
                "Begin documenting the playbook as you go (this becomes the product).",
            ),
        ),
        Phase(
            name="EXPAND",
            day_start=76, day_end=120,
            objective=(
                "Add an adjacent gap and repurpose winning content to a second "
                "target platform. Build the cross-posting flywheel."
            ),
            kpi_target="Second platform seeded; 2 platforms showing organic growth.",
            exit_criteria=(
                "2 platforms with self-sustaining growth -> productize the proven "
                "playbook as the $99 pack / $2k strategy you can now PROVE."
            ),
            tactics=(
                "Expand the campaign with the next-best gap (expand_campaign()).",
                "Repurpose top posts into the second platform's native format.",
                "Now—and only now—turn the documented playbook into a sellable asset.",
                "Use your own growth numbers as the case study in outreach.",
            ),
        ),
    ))


# ----------------------------- Campaign -----------------------------

@dataclass(frozen=True)
class Campaign:
    campaign_id: str
    niche: str
    title: str
    created_on: date
    primary_gap: ArbitrageOpportunity
    gaps: tuple[ArbitrageOpportunity, ...]   # primary + expansion gaps
    roadmap: Roadmap
    calendar: ContentCalendar
    goal_posts: int
    horizon_days: int
    status: str = "active"                   # active / paused / done

    def day_index(self, today: date) -> int:
        """1-based day number within the campaign (>=1)."""
        return max(1, (today - self.created_on).days + 1)

    def current_phase(self, today: date) -> Phase:
        return self.roadmap.phase_for_day(self.day_index(today))


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "campaign"


def select_primary_gap(
    opportunities: Iterable[ArbitrageOpportunity],
    *,
    min_demand: float = 0.6,
    max_difficulty: float = 0.55,
    min_audience_fit: float = 0.45,
    upshift_penalty: float = 2.0,
) -> ArbitrageOpportunity | None:
    """Pick the gap to actually dig: high demand, executable, AUDIENCE-COHERENT.

    Three filters, deliberately not just top-EV:
    1. demand >= min_demand          — not a marginal signal.
    2. difficulty <= max_difficulty  — mechanically executable by one person.
    3. audience_fit >= min_audience_fit — the target audience will actually
       VALUE it. This rejects the classic trap: a mechanically-easy gap (e.g.
       TikTok->LinkedIn reformatting) where the target audience does not want
       the content at all. The gap is empty because it does not fit, not
       because it is alpha.

    Ranking is by gap_quality = EV x audience_coherence, so a slightly lower-EV
    but coherent gap beats a high-EV mismatch.
    """
    candidates = [
        o for o in opportunities
        if o.demand_at_source >= min_demand
        and o.difficulty <= max_difficulty
        and audience_coherence(
            o.source_platform, o.target_platform, upshift_penalty=upshift_penalty,
        ) >= min_audience_fit
    ]
    if not candidates:
        return None
    candidates.sort(
        key=lambda o: dig_quality(
            o.expected_value, o.source_platform, o.target_platform,
            upshift_penalty=upshift_penalty,
        ),
        reverse=True,
    )
    return candidates[0]


def build_campaign(
    niche_content: "NicheContent",
    opportunities: Iterable[ArbitrageOpportunity],
    *,
    today: date | None = None,
    num_expansion_gaps: int = 2,
    horizon_days: int = 90,
    goal_posts: int = 60,
    min_demand: float = 0.6,
    max_difficulty: float = 0.55,
    min_audience_fit: float = 0.45,
    upshift_penalty: float = 2.0,
) -> Campaign | None:
    """Build a self-mining campaign for a niche.

    Returns None if no executable, high-demand, audience-coherent gap exists
    (don't dig a trap).
    """
    if today is None:
        today = date.today()

    opps = list(opportunities)
    primary = select_primary_gap(
        opps, min_demand=min_demand, max_difficulty=max_difficulty,
        min_audience_fit=min_audience_fit, upshift_penalty=upshift_penalty,
    )
    if primary is None:
        return None

    # Expansion gaps: next-best executable, audience-coherent gaps on DIFFERENT
    # target platforms, so expansion genuinely diversifies distribution.
    expansion: list[ArbitrageOpportunity] = []
    seen_targets: set[Platform] = {primary.target_platform}
    pool = sorted(
        (o for o in opps
         if o is not primary
         and o.demand_at_source >= min_demand
         and o.difficulty <= max_difficulty
         and audience_coherence(
             o.source_platform, o.target_platform, upshift_penalty=upshift_penalty,
         ) >= min_audience_fit),
        key=lambda o: dig_quality(
            o.expected_value, o.source_platform, o.target_platform,
            upshift_penalty=upshift_penalty,
        ),
        reverse=True,
    )
    for o in pool:
        if o.target_platform in seen_targets:
            continue
        expansion.append(o)
        seen_targets.add(o.target_platform)
        if len(expansion) >= num_expansion_gaps:
            break

    gaps = (primary, *expansion)
    roadmap = _default_roadmap(primary)
    # The calendar focuses execution on the committed gaps only.
    calendar = build_calendar(
        gaps, niche_content, start_date=today, days=min(30, horizon_days),
    )

    cid = f"{_slugify(niche_content.niche)}-{today.isoformat()}"
    title = f"Self-Mining: {niche_content.title}"
    return Campaign(
        campaign_id=cid,
        niche=niche_content.niche,
        title=title,
        created_on=today,
        primary_gap=primary,
        gaps=gaps,
        roadmap=roadmap,
        calendar=calendar,
        goal_posts=goal_posts,
        horizon_days=horizon_days,
    )


def expand_campaign(
    campaign: Campaign,
    opportunities: Iterable[ArbitrageOpportunity],
    niche_content: "NicheContent",
    *,
    today: date | None = None,
    min_demand: float = 0.6,
    max_difficulty: float = 0.55,
) -> Campaign:
    """Add the next-best unused gap (Phase 4). Returns a new Campaign.

    Used when the operator hits EXPAND phase and wants to widen the dig.
    """
    if today is None:
        today = date.today()
    existing_keys = {(g.topic, g.target_platform) for g in campaign.gaps}
    existing_targets = {g.target_platform for g in campaign.gaps}

    pool = sorted(
        (o for o in opportunities
         if (o.topic, o.target_platform) not in existing_keys
         and o.demand_at_source >= min_demand
         and o.difficulty <= max_difficulty),
        key=lambda o: o.expected_value, reverse=True,
    )
    # Prefer a NEW target platform to genuinely diversify.
    pick = next((o for o in pool if o.target_platform not in existing_targets), None)
    if pick is None:
        pick = pool[0] if pool else None
    if pick is None:
        return campaign  # nothing to add

    new_gaps = (*campaign.gaps, pick)
    new_calendar = build_calendar(
        new_gaps, niche_content,
        start_date=today, days=min(30, campaign.horizon_days),
    )
    return Campaign(
        campaign_id=campaign.campaign_id,
        niche=campaign.niche,
        title=campaign.title,
        created_on=campaign.created_on,
        primary_gap=campaign.primary_gap,
        gaps=new_gaps,
        roadmap=campaign.roadmap,
        calendar=new_calendar,
        goal_posts=campaign.goal_posts,
        horizon_days=campaign.horizon_days,
        status=campaign.status,
    )


# --------------------------- Markdown render ---------------------------

def render_campaign_markdown(campaign: Campaign, *, today: date | None = None) -> str:
    if today is None:
        today = campaign.created_on
    day = campaign.day_index(today)
    phase = campaign.current_phase(today)

    lines = [
        f"# {campaign.title}",
        f"_Campaign `{campaign.campaign_id}` · started {campaign.created_on.isoformat()} · "
        f"day {day} of {campaign.horizon_days} · status: {campaign.status}_",
        "",
        "## The bet",
        "",
        f"**Primary gap:** `{campaign.primary_gap.topic}` — move from "
        f"`{campaign.primary_gap.source_platform}` to "
        f"`{campaign.primary_gap.target_platform}`.",
        "",
        f"- Demand at source: {campaign.primary_gap.demand_at_source:.2f}",
        f"- Supply at target: {campaign.primary_gap.supply_at_target} creators",
        f"- Execution difficulty: {campaign.primary_gap.difficulty:.2f}",
        f"- Expected value: {campaign.primary_gap.expected_value:.2f}",
        "",
        f"You are not selling this gap. You are digging it yourself for "
        f"{campaign.horizon_days} days to prove the thesis and build distribution.",
        "",
        "## Roadmap",
        "",
    ]
    for p in campaign.roadmap.phases:
        marker = "  <-- YOU ARE HERE" if p is phase else ""
        lines += [
            f"### {p.name} (days {p.day_start}-{p.day_end}){marker}",
            "",
            f"**Objective:** {p.objective}",
            f"**KPI target:** {p.kpi_target}",
            f"**Exit criteria:** {p.exit_criteria}",
            "",
            "Tactics:",
        ]
        lines += [f"- {t}" for t in p.tactics]
        lines.append("")

    if len(campaign.gaps) > 1:
        lines += ["## Expansion gaps queued", ""]
        for g in campaign.gaps[1:]:
            lines.append(
                f"- `{g.topic}` ({g.source_platform} -> {g.target_platform}), "
                f"EV {g.expected_value:.2f}"
            )
        lines.append("")

    lines += [
        "---",
        f"_Today (day {day}) you are in **{phase.name}**. "
        f"Open the daily brief for today's exact post._",
    ]
    return "\n".join(lines)
