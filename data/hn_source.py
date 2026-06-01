"""Hacker News live data source — fourth live integration.

HN Algolia search API is free, no auth, generous rate limits. HN serves as
a *complementary discussion-platform signal* for tech-adjacent niches
(ai_engineering, indie_saas, home_automation). Output platform is `reddit`
because HN is functionally a discussion forum — the format adaptation matrix
and arbitrage engine treat them the same.

When both Reddit and HN signals exist for the same (niche, topic), we merge:
- engagement_score: weighted average by sample_size
- supply_count: sum (unique contributors across both)
- sample_size: sum

Design notes:
- A `fetch` callable is injected for tests.
- Engagement is normalized via log10(median_weighted) / 3.5 to keep the
  formula compatible with Reddit's normalization (slightly higher divisor
  because HN points + comments tend to be larger).
"""

from __future__ import annotations

import json
import math
import time
import urllib.parse
import urllib.request
from typing import Callable, Iterable

from core.types import PlatformSignal


USER_AGENT = "pickaxe-edge/0.1 (research tool)"

# Niches for which HN is a credible additional discussion signal.
# Anything not listed here will return no HN signal — avoids polluting
# personal_finance / longevity / crypto with non-representative tech-skewed data.
HN_RELEVANT_NICHES: frozenset[str] = frozenset({
    "ai_engineering",
    "indie_saas",
    "home_automation",
})


FetchFn = Callable[[str], dict]


def _default_fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)


def _normalize_engagement(points: list[int], comments: list[int]) -> float:
    if not points:
        return 0.0
    weighted = [max(0, p) + 2 * max(0, c) for p, c in zip(points, comments)]
    weighted.sort()
    median_weighted = weighted[len(weighted) // 2]
    return max(0.0, min(1.0, math.log10(median_weighted + 1) / 3.5))


def search_hn(
    niche: str,
    topic: str,
    *,
    days_window: int = 30,
    hit_limit: int = 40,
    fetch: FetchFn = _default_fetch,
    now_unix: int | None = None,
) -> PlatformSignal | None:
    """Search Hacker News (via Algolia) for stories matching `topic`.

    Returns a PlatformSignal with platform='reddit' so it merges cleanly with
    Reddit data downstream. Returns None for niches outside HN_RELEVANT_NICHES
    or if no results are found.
    """
    if niche not in HN_RELEVANT_NICHES:
        return None

    if now_unix is None:
        now_unix = int(time.time())
    since = now_unix - days_window * 86400

    q = urllib.parse.quote_plus(topic)
    url = (
        f"https://hn.algolia.com/api/v1/search"
        f"?query={q}&tags=story&numericFilters=created_at_i>{since}"
        f"&hitsPerPage={hit_limit}"
    )
    try:
        data = fetch(url)
    except Exception:
        return None

    hits = data.get("hits", []) or []
    if not hits:
        return None

    points: list[int] = []
    comments: list[int] = []
    authors: set[str] = set()
    for h in hits:
        points.append(int(h.get("points") or 0))
        comments.append(int(h.get("num_comments") or 0))
        author = h.get("author")
        if author:
            authors.add(author)

    return PlatformSignal(
        platform="reddit",
        niche=niche,
        topic=topic,
        engagement_score=round(_normalize_engagement(points, comments), 4),
        supply_count=len(authors),
        sample_size=len(points),
    )


def refresh_hn_signals(
    niche: str,
    topics: Iterable[str],
    *,
    days_window: int = 30,
    fetch: FetchFn = _default_fetch,
) -> list[PlatformSignal]:
    out: list[PlatformSignal] = []
    for topic in topics:
        sig = search_hn(niche, topic, days_window=days_window, fetch=fetch)
        if sig is not None:
            out.append(sig)
    return out


def merge_hn_into_reddit(
    base_signals: list[PlatformSignal],
    hn_signals: list[PlatformSignal],
    niche: str,
) -> list[PlatformSignal]:
    """Merge HN signals into existing reddit signals for a niche.

    For matching (topic, niche), combine engagement (weighted by sample) and
    sum supply + sample. HN signals for topics with no matching reddit signal
    are appended as standalone reddit-platform signals.
    """
    hn_by_topic = {s.topic: s for s in hn_signals if s.platform == "reddit"}
    out: list[PlatformSignal] = []
    consumed: set[str] = set()

    for s in base_signals:
        if s.platform == "reddit" and s.niche == niche and s.topic in hn_by_topic:
            hn = hn_by_topic[s.topic]
            total_sample = s.sample_size + hn.sample_size
            if total_sample > 0:
                merged_engagement = (
                    s.engagement_score * s.sample_size
                    + hn.engagement_score * hn.sample_size
                ) / total_sample
            else:
                merged_engagement = s.engagement_score
            out.append(PlatformSignal(
                platform="reddit",
                niche=niche,
                topic=s.topic,
                engagement_score=round(max(0.0, min(1.0, merged_engagement)), 4),
                supply_count=s.supply_count + hn.supply_count,
                sample_size=total_sample,
            ))
            consumed.add(s.topic)
        else:
            out.append(s)

    # Any HN topics with no matching reddit signal -> append.
    for topic, hn in hn_by_topic.items():
        if topic not in consumed:
            out.append(hn)
    return out
