"""PLANT FLAG generator — a concrete 14-day single-platform launch schedule.

The campaign roadmap's first phase (days 1-14) is "PLANT FLAG": establish
presence on ONE platform around ONE topic, ship daily, measure a baseline.
This module turns a topic + an ordered list of authored angles into an
executable day-by-day plan with per-day operator notes (Reddit etiquette,
cadence reminders) and a measurement target, plus an exit checklist.

Pure logic + a Markdown renderer. The crypto perp-basis angles live in the
script that generates the committed playbook; the generator is niche-agnostic
so the same engine produces a PLANT FLAG plan for any topic/platform.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class AngleSpec:
    """One authored post angle: the sub-topic, a platform-ready title, an outline."""
    angle: str                 # short label, e.g. "What perp basis actually is"
    title: str                 # the post title/hook as it would be published
    outline: tuple[str, ...]   # 3-6 bullet structure


@dataclass(frozen=True)
class PlantFlagDay:
    day: int                   # 1..days
    date_iso: str
    angle: str
    title: str
    outline: tuple[str, ...]
    measure: str               # what to record after posting
    operator_note: str         # etiquette / cadence guidance for the day


@dataclass(frozen=True)
class PlantFlagPlan:
    topic: str
    platform: str              # e.g. "reddit"
    target: str                # e.g. "r/CryptoCurrency"
    start_date: date
    days: tuple[PlantFlagDay, ...]
    baseline_metric: str
    exit_checklist: tuple[str, ...]


# Per-day operator notes. Index 0 = day 1. Reddit-flavoured but generic enough.
# Days beyond the list reuse the rolling "keep cadence" note.
_OPERATOR_NOTES: tuple[str, ...] = (
    "WARM UP FIRST. Before posting, spend 30 min leaving 5 genuine comments on "
    "recent threads. A footprint before your first post halves the ban risk.",
    "Reply to every comment on yesterday's post within 12h. Engagement begets reach.",
    "Post in your best slot (Sun/Mon 14:00 UTC tends to peak). No external links yet.",
    "Cite a number or a chart in the body. The audience trusts specifics, not vibes.",
    "Read the subreddit rules again. Make sure today's post doesn't trip self-promo filters.",
    "Skim the top posts this week. Match the GOOD ones' structure, not their topic.",
    "WEEK-1 REVIEW: run the learner. Which title style got the most COMMENTS (not upvotes)?",
    "Double down on whatever title style won the week-1 review. Vary the topic, keep the form.",
    "Ask one genuine question at the end of the post. Questions out-perform statements.",
    "Quote a prominent figure and respectfully disagree with evidence. Controversy = comments.",
    "Add a 'where I might be wrong' line. Intellectual honesty compounds trust on Reddit.",
    "Cross-link one earlier post in a comment (not the body) where genuinely relevant.",
    "Prep tomorrow's finale: pick your single best insight of the 14 days to expand.",
    "FINALE: post your trade journal / 'what I got wrong'. Then run the phase-exit check.",
)


def _measure_for(day: int) -> str:
    if day == 7:
        return "Record upvotes, comments, and net new followers. Then run the learner."
    if day == 14:
        return "Record outcomes for the finale + tally the 14-day totals."
    return "Record upvotes + comments + any follower delta within 24h of posting."


def build_plant_flag(
    *,
    topic: str,
    platform: str,
    target: str,
    angles: list[AngleSpec],
    start_date: date | None = None,
    days: int = 14,
) -> PlantFlagPlan:
    """Build a `days`-long PLANT FLAG plan. Angles cycle if fewer than `days`."""
    if not angles:
        raise ValueError("need at least one angle")
    if start_date is None:
        start_date = date.today()

    plan_days: list[PlantFlagDay] = []
    for i in range(days):
        d = start_date + timedelta(days=i)
        spec = angles[i % len(angles)]
        note = _OPERATOR_NOTES[i] if i < len(_OPERATOR_NOTES) else (
            "Keep the daily cadence. Never miss two days in a row."
        )
        plan_days.append(PlantFlagDay(
            day=i + 1,
            date_iso=d.isoformat(),
            angle=spec.angle,
            title=spec.title,
            outline=spec.outline,
            measure=_measure_for(i + 1),
            operator_note=note,
        ))

    exit_checklist = (
        f"Shipped {days} posts on {target} without missing two days in a row.",
        "At least 1 post beat the subreddit's typical comment count for a new account.",
        "You replied to >=80% of comments within 24h.",
        "The learner has >=3 posts with outcomes and surfaced a leading title style.",
        "You can name the ONE angle that resonated most — that's your BUILD CADENCE seed.",
    )

    return PlantFlagPlan(
        topic=topic,
        platform=platform,
        target=target,
        start_date=start_date,
        days=tuple(plan_days),
        baseline_metric=(
            "median comments-per-post across the 14 days (depth > upvotes for "
            "audience-building)"
        ),
        exit_checklist=exit_checklist,
    )


# --------------------------- Markdown render ---------------------------

def render_plant_flag_markdown(plan: PlantFlagPlan) -> str:
    lines = [
        f"# PLANT FLAG — `{plan.topic}` on {plan.target}",
        "",
        f"_Phase 1 of the self-mining campaign · {len(plan.days)} days · "
        f"start {plan.start_date.isoformat()} · platform: {plan.platform}_",
        "",
        "## The objective",
        "",
        f"Establish a credible presence on **{plan.target}** around **{plan.topic}**. "
        "Ship daily, reply to every comment, and measure a baseline. You are NOT "
        "trying to go viral — you are proving you can show up and that the topic "
        "lands with this audience.",
        "",
        f"**Baseline metric:** {plan.baseline_metric}.",
        "",
        "## Before day 1 — read this",
        "",
        "- Use a Reddit account with standing in the sub (age + some karma). A "
        "brand-new account posting daily gets filtered or banned. If yours is new, "
        "spend the first 3 days ONLY commenting, then start the post schedule.",
        "- Re-read the subreddit rules. Many crypto subs ban self-promo and price "
        "calls. These posts are educational/analytical — keep them that way.",
        "- Do NOT put external links in post bodies during PLANT FLAG. Build trust first.",
        "- Auto-posting: set `PICKAXE_PUBLISHER=reddit` (see docs/AUTOPOST.md) OR "
        "post manually from the daily brief. Either way, LOG the outcome.",
        "",
        "## The 14-day schedule",
        "",
    ]
    for d in plan.days:
        lines += [
            f"### Day {d.day} ({d.date_iso}) — {d.angle}",
            "",
            f"**Title:** {d.title}",
            "",
            "**Outline:**",
        ]
        lines += [f"{i}. {step}" for i, step in enumerate(d.outline, 1)]
        lines += [
            "",
            f"**Operator note:** {d.operator_note}",
            f"**Measure:** {d.measure}",
            "",
        ]

    lines += ["## Phase-exit checklist (advance to BUILD CADENCE only if all true)", ""]
    lines += [f"- [ ] {c}" for c in plan.exit_checklist]
    lines += [
        "",
        "---",
        "_When you can tick every box, you've proven the gap is real and you have "
        "a repeatable form. Move to BUILD CADENCE: keep daily on the winning angle, "
        "add a weekly cross-post to a second platform._",
    ]
    return "\n".join(lines)
