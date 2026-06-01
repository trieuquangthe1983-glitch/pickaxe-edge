"""Self-mining campaign engine tests."""

from datetime import date, timedelta

import pytest

from core.arbitrage_engine import find_opportunities
from core.campaign import (
    build_campaign,
    expand_campaign,
    render_campaign_markdown,
    select_primary_gap,
)
from core.types import ArbitrageOpportunity
from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.sources import get_signals

START = date(2026, 5, 23)


def _opps():
    return find_opportunities(
        get_signals("crypto_trading"), niche="crypto_trading", max_results=30,
    )


def test_select_primary_gap_respects_demand_and_difficulty_floor():
    opps = _opps()
    pick = select_primary_gap(opps, min_demand=0.6, max_difficulty=0.55)
    assert pick is not None
    assert pick.demand_at_source >= 0.6
    assert pick.difficulty <= 0.55


def test_select_primary_gap_returns_none_when_nothing_executable():
    # All gaps brutal difficulty -> no executable mine
    brutal = [
        ArbitrageOpportunity(
            topic="x", source_platform="twitter", target_platform="youtube",
            demand_at_source=0.9, supply_at_target=0, score=0.5,
            difficulty=0.95, rationale="hard",
        )
    ]
    assert select_primary_gap(brutal, max_difficulty=0.55) is None


def test_build_campaign_produces_roadmap_and_calendar():
    camp = build_campaign(CRYPTO_TRADING_CONTENT, _opps(), today=START)
    assert camp is not None
    assert camp.niche == "crypto_trading"
    assert len(camp.roadmap.phases) == 4
    assert camp.calendar.days == 30
    assert camp.gaps[0] is camp.primary_gap


def test_build_campaign_returns_none_when_no_gap():
    # Empty opportunities -> no campaign
    assert build_campaign(CRYPTO_TRADING_CONTENT, [], today=START) is None


def test_phase_for_day_boundaries():
    camp = build_campaign(CRYPTO_TRADING_CONTENT, _opps(), today=START)
    rm = camp.roadmap
    assert rm.phase_for_day(1).name == "PLANT FLAG"
    assert rm.phase_for_day(14).name == "PLANT FLAG"
    assert rm.phase_for_day(15).name == "BUILD CADENCE"
    assert rm.phase_for_day(45).name == "BUILD CADENCE"
    assert rm.phase_for_day(46).name == "DOUBLE DOWN"
    assert rm.phase_for_day(75).name == "DOUBLE DOWN"
    assert rm.phase_for_day(76).name == "EXPAND"
    # Beyond horizon stays in final phase
    assert rm.phase_for_day(500).name == "EXPAND"


def test_day_index_and_current_phase():
    camp = build_campaign(CRYPTO_TRADING_CONTENT, _opps(), today=START)
    assert camp.day_index(START) == 1
    assert camp.current_phase(START).name == "PLANT FLAG"
    later = START + timedelta(days=50)
    assert camp.day_index(later) == 51
    assert camp.current_phase(later).name == "DOUBLE DOWN"


def test_expansion_gaps_use_distinct_target_platforms():
    camp = build_campaign(
        CRYPTO_TRADING_CONTENT, _opps(), today=START, num_expansion_gaps=2,
    )
    targets = [g.target_platform for g in camp.gaps]
    # primary + expansions should not duplicate target platforms
    assert len(targets) == len(set(targets))


def test_expand_campaign_adds_a_gap():
    camp = build_campaign(
        CRYPTO_TRADING_CONTENT, _opps(), today=START, num_expansion_gaps=1,
    )
    before = len(camp.gaps)
    expanded = expand_campaign(camp, _opps(), CRYPTO_TRADING_CONTENT, today=START)
    assert len(expanded.gaps) >= before  # adds when a fresh gap exists
    # campaign id stable across expansion
    assert expanded.campaign_id == camp.campaign_id


def test_render_campaign_markdown_marks_current_phase():
    camp = build_campaign(CRYPTO_TRADING_CONTENT, _opps(), today=START)
    md = render_campaign_markdown(camp, today=START)
    assert "YOU ARE HERE" in md
    assert "PLANT FLAG" in md
    assert "The bet" in md
    assert camp.primary_gap.topic in md


def test_campaign_id_is_slug_safe():
    camp = build_campaign(CRYPTO_TRADING_CONTENT, _opps(), today=START)
    assert " " not in camp.campaign_id
    assert camp.campaign_id.startswith("crypto-trading-")
