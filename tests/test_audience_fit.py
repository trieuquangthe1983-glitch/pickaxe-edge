"""Audience coherence + dig-quality tests — the gap-selection fix."""

from core.arbitrage_engine import find_opportunities
from core.audience_fit import (
    audience_coherence,
    coherence_label,
    dig_quality,
    gap_quality,
    target_buildability,
)
from core.campaign import select_primary_gap
from data.sources import get_signals


def test_upregister_move_is_penalised():
    # tiktok (0.15) -> linkedin (0.80): big up-shift -> near floor
    low = audience_coherence("tiktok", "linkedin")
    assert low <= 0.20
    assert coherence_label(low) == "mismatch"


def test_downregister_move_not_penalised():
    # substack (0.85) -> tiktok (0.15): moving down register -> coherent
    assert audience_coherence("substack", "tiktok") == 1.0


def test_same_register_is_coherent():
    assert audience_coherence("twitter", "twitter") == 1.0


def test_substack_to_linkedin_is_coherent():
    # both are smart-money audiences -> coherent
    coh = audience_coherence("substack", "linkedin")
    assert coh >= 0.75
    assert coherence_label(coh) == "coherent"


def test_buildability_ranks_substack_above_tiktok():
    assert target_buildability("substack") > target_buildability("tiktok")
    assert target_buildability("linkedin") > target_buildability("reddit")


def test_dig_quality_demotes_tiktok_target_vs_equal_ev_linkedin():
    # Same EV, same coherence (both coherent), but tiktok is less buildable.
    q_tiktok = dig_quality(0.6, "youtube", "tiktok")
    q_linkedin = dig_quality(0.6, "substack", "linkedin")
    assert q_linkedin > q_tiktok


def test_gap_quality_is_buildability_free():
    # gap_quality (for pack buyers) ignores buildability -> tiktok not demoted.
    # youtube->tiktok and substack->linkedin both fully coherent here.
    assert gap_quality(0.6, "youtube", "tiktok") == round(0.6 * 1.0, 4)


def test_select_primary_gap_avoids_the_tiktok_linkedin_trap():
    """The headline fix: the high-EV-but-mismatched gap must NOT be selected."""
    opps = find_opportunities(
        get_signals("crypto_trading"), niche="crypto_trading", max_results=30,
    )
    pick = select_primary_gap(opps)
    assert pick is not None
    # The trap was tiktok -> linkedin. Selection must reject up-register mismatch.
    assert not (pick.source_platform == "tiktok" and pick.target_platform == "linkedin")
    # And it must land on a coherent, buildable target.
    assert audience_coherence(pick.source_platform, pick.target_platform) >= 0.45


def test_min_audience_fit_filter_can_be_relaxed():
    opps = find_opportunities(
        get_signals("crypto_trading"), niche="crypto_trading", max_results=30,
    )
    # With the floor at 0.0, even mismatches are eligible (operator override).
    relaxed = select_primary_gap(opps, min_audience_fit=0.0)
    assert relaxed is not None
