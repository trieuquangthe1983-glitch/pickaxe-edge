"""Audience coherence — the missing dimension in gap selection.

The arbitrage engine scores a gap by demand x supply-gap x format-difficulty.
But `difficulty` only measures the MECHANICAL effort of reformatting (e.g.
short_video -> post). It is blind to whether the TARGET platform's audience
will actually VALUE content that succeeded on the SOURCE platform.

Concrete failure this fixes: "60-sec liquidation cascade" is validated on
TikTok (fast, retail/degen register) and absent on LinkedIn. The format shift
is mechanically easy (diff 0.25) so the engine ranks it #1 — but LinkedIn's
professional/institutional audience does not want degen liquidation content at
ANY format. The gap is empty because it does not fit, not because it is alpha.

We model each platform's audience "register" on a sophistication axis:
  tiktok (casual/retail) ............... substack/linkedin (deep/professional)

Coherence penalises moving validated content UP-register (shallow -> deep),
because content thin enough to win on a casual platform rarely has the depth a
sophisticated audience demands. Moving DOWN-register (deep -> casual) is NOT
penalised here — that case is already handled by format difficulty (a deep
essay -> short video needs heavy cutting, i.e. high mechanical difficulty).

Separation of concerns:
  - format difficulty  = mechanical effort to reformat (existing).
  - audience coherence = will the target audience care (this module).
"""

from __future__ import annotations

from .types import PLATFORMS, Platform

# Audience sophistication register, 0 (casual/retail) .. 1 (deep/professional).
# Tunable. These reflect the DEFAULT register of each platform's audience for
# substantive niche content (not the platform's full range).
PLATFORM_SOPHISTICATION: dict[Platform, float] = {
    "tiktok":   0.15,
    "youtube":  0.45,
    "twitter":  0.55,
    "reddit":   0.65,
    "linkedin": 0.80,
    "substack": 0.85,
}

# How hard to punish an up-register jump. 2.0 means a 0.50 sophistication gap
# wipes out the score. Tunable knob exposed to the operator.
DEFAULT_UPSHIFT_PENALTY = 2.0
COHERENCE_FLOOR = 0.10

# Buildability: how well a TARGET platform supports a DURABLE, OWNED, monetizable
# audience — the actual goal of self-mining. This is orthogonal to reach.
#   substack -> you own the email list (the gold standard).
#   tiktok   -> reach is huge but the audience is algorithm-owned + ephemeral;
#               hardest to convert into a paying/owned audience.
# Used ONLY for self-mining gap selection (where building an owned audience is
# the goal). Pack BUYERS may optimize for reach instead, so the generic
# gap_quality() stays buildability-free.
PLATFORM_BUILDABILITY: dict[Platform, float] = {
    "substack": 1.00,
    "youtube":  0.85,
    "linkedin": 0.85,
    "twitter":  0.65,
    "reddit":   0.45,
    "tiktok":   0.35,
}


def audience_coherence(
    source: Platform,
    target: Platform,
    *,
    upshift_penalty: float = DEFAULT_UPSHIFT_PENALTY,
) -> float:
    """0..1: will the target audience value content proven on the source?

    1.0  = target audience is equal or less sophisticated -> content has
           enough depth; coherent move.
    <1.0 = target audience is MORE sophisticated -> content may be too thin;
           penalty grows with the sophistication gap.
    """
    s_src = PLATFORM_SOPHISTICATION.get(source, 0.5)
    s_tgt = PLATFORM_SOPHISTICATION.get(target, 0.5)
    upshift = max(0.0, s_tgt - s_src)
    coherence = 1.0 - upshift_penalty * upshift
    return round(max(COHERENCE_FLOOR, min(1.0, coherence)), 4)


def gap_quality(
    expected_value: float,
    source: Platform,
    target: Platform,
    *,
    upshift_penalty: float = DEFAULT_UPSHIFT_PENALTY,
) -> float:
    """Blend the engine's EV with audience coherence.

    EV already folds in demand, supply-gap, and format difficulty. Multiplying
    by coherence demotes mechanically-easy-but-audience-wrong gaps (the trap).
    """
    return round(
        expected_value * audience_coherence(source, target, upshift_penalty=upshift_penalty),
        4,
    )


def target_buildability(target: Platform) -> float:
    """0..1: how well the target platform supports a durable, owned audience."""
    return PLATFORM_BUILDABILITY.get(target, 0.5)


def dig_quality(
    expected_value: float,
    source: Platform,
    target: Platform,
    *,
    upshift_penalty: float = DEFAULT_UPSHIFT_PENALTY,
) -> float:
    """Self-mining gap score = EV x audience_coherence x target_buildability.

    Used to pick the gap to DIG yourself. Unlike gap_quality (for pack buyers
    who may want raw reach), this demotes ephemeral, hard-to-own target
    platforms (TikTok) in favour of platforms where you can build a durable,
    monetizable audience (Substack email list, LinkedIn authority, YouTube).
    """
    return round(
        expected_value
        * audience_coherence(source, target, upshift_penalty=upshift_penalty)
        * target_buildability(target),
        4,
    )


def coherence_label(coherence: float) -> str:
    if coherence >= 0.75:
        return "coherent"
    if coherence >= 0.45:
        return "stretch"
    return "mismatch"
