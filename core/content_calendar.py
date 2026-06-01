"""Content Calendar generator — turns arbitrage opportunities into a 30-day
posting schedule.

The arbitrage table tells the buyer WHAT to post. The calendar tells them
WHEN, in WHICH ORDER, and on WHICH PLATFORM. This converts the pack from
"analysis" to "execute-ready" — the single biggest perceived-value upgrade
for the $99 deliverable.

Algorithm is deterministic so tests can pin behavior:
- Round-robin top-N opportunities across the day grid.
- Each weekday has a preferred platform (so creator builds a habit).
- Saturday is a planning/rest day, Sunday is a Substack/longform day.
- A given (topic, target_platform) is never repeated within 30 days.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, Callable, Iterable

from .types import NATIVE_FORMAT, ArbitrageOpportunity, Format, Platform

if TYPE_CHECKING:
    from .vertical_pack import NicheContent


_WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Default daily platform focus — a creator can override per niche.
# Saturday is rest/plan, Sunday is longform reflection.
_DEFAULT_DAILY_FOCUS: dict[str, tuple[Platform, ...]] = {
    "Mon": ("youtube", "twitter"),
    "Tue": ("tiktok", "twitter"),
    "Wed": ("linkedin", "reddit"),
    "Thu": ("youtube", "tiktok"),
    "Fri": ("twitter", "reddit"),
    "Sat": (),                       # rest / plan day
    "Sun": ("substack", "linkedin"),
}


# Rough production-time estimates per format, in minutes.
_PRODUCTION_MINUTES: dict[Format, int] = {
    "long_video": 240,
    "short_video": 60,
    "thread": 45,
    "post": 30,
    "discussion": 60,
    "longform_text": 180,
}


@dataclass(frozen=True)
class CalendarEntry:
    """One day's posting plan."""
    day: int                # 1..N
    date_iso: str           # YYYY-MM-DD
    weekday: str            # Mon..Sun
    target_platform: Platform
    source_platform: Platform   # the platform where demand was validated
    topic: str
    hook: str
    target_format: Format
    cta: str
    estimated_minutes: int
    notes: str              # operator notes (e.g. 'rest day', 'batch session')


@dataclass(frozen=True)
class ContentCalendar:
    niche: str
    start_date: date
    days: int
    entries: tuple[CalendarEntry, ...]


def _first_hook_for(niche_content: "NicheContent", platform: Platform) -> str:
    hooks = niche_content.platform_hooks.get(platform, ())
    return hooks[0] if hooks else "[customize a hook for this platform]"


def _cta_for(niche_content: "NicheContent", platform: Platform) -> str:
    tmpl = niche_content.deep_dive_template_by_target.get(platform, {})
    return tmpl.get("cta", "Ask one specific question that invites a reply.")


def _pick_opportunity_for_platform(
    opps_by_target: dict[Platform, list[ArbitrageOpportunity]],
    used: set[tuple[str, Platform]],
    platform: Platform,
) -> ArbitrageOpportunity | None:
    """Pop the next-best opportunity for this target platform that hasn't been used."""
    for o in opps_by_target.get(platform, ()):
        key = (o.topic, o.target_platform)
        if key in used:
            continue
        used.add(key)
        return o
    return None


def _pick_any(
    sorted_opps: list[ArbitrageOpportunity],
    used: set[tuple[str, Platform]],
) -> ArbitrageOpportunity | None:
    for o in sorted_opps:
        key = (o.topic, o.target_platform)
        if key in used:
            continue
        used.add(key)
        return o
    return None


def build_calendar(
    opportunities: Iterable[ArbitrageOpportunity],
    niche_content: "NicheContent",
    *,
    start_date: date | None = None,
    days: int = 30,
    daily_focus: dict[str, tuple[Platform, ...]] | None = None,
    rank_key: Callable[[ArbitrageOpportunity], float] | None = None,
) -> ContentCalendar:
    """Build a deterministic posting calendar from arbitrage opportunities.

    `opportunities` is consumed in descending order of `rank_key` (defaults to
    expected_value). Pass a coherence-aware key (e.g. gap_quality) to schedule
    audience-coherent opportunities first. Saturday is a rest day (no entry
    generated). Sunday is reserved for longform.
    """
    if start_date is None:
        start_date = date.today()
    if daily_focus is None:
        daily_focus = _DEFAULT_DAILY_FOCUS
    if rank_key is None:
        rank_key = lambda o: o.expected_value  # noqa: E731

    sorted_opps = sorted(opportunities, key=rank_key, reverse=True)

    # Index by target_platform for fast lookup.
    by_target: dict[Platform, list[ArbitrageOpportunity]] = {}
    for o in sorted_opps:
        by_target.setdefault(o.target_platform, []).append(o)

    used: set[tuple[str, Platform]] = set()
    entries: list[CalendarEntry] = []

    for offset in range(days):
        d = start_date + timedelta(days=offset)
        weekday = _WEEKDAY_NAMES[d.weekday()]
        focus_platforms = daily_focus.get(weekday, ())

        if not focus_platforms:
            # Rest / plan day — emit a single planning entry so the buyer
            # knows WHY the day is empty.
            entries.append(CalendarEntry(
                day=offset + 1,
                date_iso=d.isoformat(),
                weekday=weekday,
                target_platform="reddit",        # nominal — not a posting day
                source_platform="reddit",
                topic="[rest / plan]",
                hook="No post today. Review the week's data; queue next week's drafts.",
                target_format="discussion",
                cta="-",
                estimated_minutes=30,
                notes="Rest / planning day — recommended weekly batch session.",
            ))
            continue

        # For each preferred platform on this weekday, slot one opportunity.
        day_had_entry = False
        for platform in focus_platforms:
            opp = _pick_opportunity_for_platform(by_target, used, platform)
            if opp is None:
                # Fall back to any unused opportunity, re-targeted to this platform.
                fallback = _pick_any(sorted_opps, used)
                if fallback is None:
                    continue
                target_format = NATIVE_FORMAT[platform]
                entries.append(CalendarEntry(
                    day=offset + 1,
                    date_iso=d.isoformat(),
                    weekday=weekday,
                    target_platform=platform,
                    source_platform=fallback.source_platform,
                    topic=fallback.topic,
                    hook=_first_hook_for(niche_content, platform),
                    target_format=target_format,
                    cta=_cta_for(niche_content, platform),
                    estimated_minutes=_PRODUCTION_MINUTES[target_format],
                    notes=(
                        f"Re-targeted from original {fallback.target_platform} slot; "
                        f"validate format adaptation matrix before publishing."
                    ),
                ))
                day_had_entry = True
                continue

            target_format = NATIVE_FORMAT[platform]
            entries.append(CalendarEntry(
                day=offset + 1,
                date_iso=d.isoformat(),
                weekday=weekday,
                target_platform=platform,
                source_platform=opp.source_platform,
                topic=opp.topic,
                hook=_first_hook_for(niche_content, platform),
                target_format=target_format,
                cta=_cta_for(niche_content, platform),
                estimated_minutes=_PRODUCTION_MINUTES[target_format],
                notes=f"EV {opp.expected_value:.2f}, difficulty {opp.difficulty:.2f}.",
            ))
            day_had_entry = True

        if not day_had_entry:
            # Out of fresh opportunities — emit a review/refresh prompt so the
            # buyer doesn't see a blank day and assume the tool broke.
            entries.append(CalendarEntry(
                day=offset + 1,
                date_iso=d.isoformat(),
                weekday=weekday,
                target_platform=focus_platforms[0],
                source_platform=focus_platforms[0],
                topic="[queue exhausted]",
                hook=(
                    "Pack opportunities for this slot are spent. Review last week's "
                    "performance, double down on best-performing topic, OR purchase "
                    "the $49 refresh for a fresh 30-day window."
                ),
                target_format=NATIVE_FORMAT[focus_platforms[0]],
                cta="-",
                estimated_minutes=30,
                notes="Refresh recommended.",
            ))

    return ContentCalendar(
        niche=niche_content.niche,
        start_date=start_date,
        days=days,
        entries=tuple(entries),
    )


# --------------- Markdown renderer ---------------

def render_calendar_markdown(calendar: ContentCalendar) -> str:
    """Render the calendar as a Markdown table inside a pack."""
    lines = [
        f"_Start date: {calendar.start_date.isoformat()} - "
        f"{calendar.days} days, deterministic rotation._",
        "",
        "| Day | Date | Target | Source | Topic | Format | Hook | CTA | Effort (min) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for e in calendar.entries:
        hook = e.hook.replace("|", "\\|")
        cta = e.cta.replace("|", "\\|")
        lines.append(
            f"| {e.day} ({e.weekday}) | {e.date_iso} | {e.target_platform} "
            f"| {e.source_platform} | {e.topic} | {e.target_format} "
            f"| {hook} | {cta} | {e.estimated_minutes} |"
        )

    total_minutes = sum(e.estimated_minutes for e in calendar.entries
                        if e.topic != "[rest / plan]")
    posting_days = sum(1 for e in calendar.entries if e.topic != "[rest / plan]")
    lines += [
        "",
        f"**Total production effort:** ~{total_minutes // 60} hours across "
        f"{posting_days} posting slots ({total_minutes} minutes total). "
        f"Run a Saturday batch session to front-load the week and protect deep-work time.",
    ]
    return "\n".join(lines)
