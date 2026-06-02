"""Generate the committed 14-day PLANT FLAG playbook for perp basis decay on Reddit.

The 14 angles below are authored crypto-derivatives content — ordered
foundational -> advanced -> personal, the arc that builds trust + authority on
a sophisticated subreddit (r/CryptoCurrency / r/CryptoMarkets).

Run:  python scripts/gen_perp_basis_playbook.py
Out:  docs/playbooks/PLANT_FLAG_perp_basis_reddit.md
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.plant_flag import AngleSpec, build_plant_flag, render_plant_flag_markdown

ANGLES = [
    AngleSpec(
        angle="What perp basis actually is",
        title="Perp 'basis' explained without the jargon: why the perpetual price drifts from spot",
        outline=(
            "Define basis = perp mark price - spot index price, in plain terms.",
            "Why a contract with no expiry needs a tether back to spot at all.",
            "Show a recent example where basis widened, with the actual numbers.",
            "End: 'basis is the market's real-time vote on positioning.'",
        ),
    ),
    AngleSpec(
        angle="Why funding exists",
        title="Funding rate isn't a fee. It's the mechanism that drags the perp back to spot.",
        outline=(
            "Funding = periodic payment between longs and shorts, not exchange profit.",
            "Positive funding -> longs pay shorts -> incentive to short the rich perp.",
            "Walk through one 8h funding cycle with real % numbers.",
            "Why this keeps the perp roughly pinned to spot over time.",
        ),
    ),
    AngleSpec(
        angle="Basis decay into expiry (futures)",
        title="Basis decay 101: why dated futures converge to spot, and what that path tells you",
        outline=(
            "Dated futures vs perps: expiry forces convergence.",
            "The decay curve from premium to zero as expiry approaches.",
            "How carry traders harvest this convergence.",
            "What an unusually steep/flat curve signals about demand.",
        ),
    ),
    AngleSpec(
        angle="Reading funding as a positioning gauge",
        title="How to read the funding rate as a crowding meter (and spot over-levered longs)",
        outline=(
            "Sustained high positive funding = crowded longs paying to stay in.",
            "Why crowded sides are fragile (liquidation fuel).",
            "Show a case where extreme funding preceded a flush.",
            "Caveat: funding alone isn't a signal — pair it with OI.",
        ),
    ),
    AngleSpec(
        angle="The cash-and-carry / delta-neutral trade",
        title="The delta-neutral basis trade, explained simply: get paid funding with no price risk",
        outline=(
            "Long spot + short perp = market-neutral, collect positive funding.",
            "Why this isn't free money: the risks (funding flips, exchange risk).",
            "A worked example with position sizes and expected yield.",
            "When the trade is worth it vs when it isn't.",
        ),
    ),
    AngleSpec(
        angle="Annualizing funding into APR",
        title="Turning 0.01% / 8h funding into a real APR — the math most people skip",
        outline=(
            "The compounding math: per-8h -> daily -> annualized.",
            "A table of common funding rates and their APRs.",
            "Why headline APRs are misleading (funding is not constant).",
            "How to estimate a realistic expected yield, not the peak.",
        ),
    ),
    AngleSpec(
        angle="When negative funding is a gift",
        title="Negative funding: when the market literally pays you to hold a long",
        outline=(
            "What negative funding means (shorts pay longs).",
            "Why it happens (crowded shorts / fear).",
            "How to capture it delta-neutral vs directionally.",
            "The trap: negative funding often coincides with real downside risk.",
        ),
    ),
    AngleSpec(
        angle="Cross-exchange funding arbitrage",
        title="Funding-rate arbitrage across exchanges: harvesting the spread, and why it's harder than it looks",
        outline=(
            "Same asset, different funding on exchange A vs B.",
            "The structure: long where funding is negative, short where positive.",
            "Real frictions: transfer time, margin, exchange counterparty risk.",
            "When the spread actually clears costs.",
        ),
    ),
    AngleSpec(
        angle="OI + funding = liquidation setups",
        title="Open interest + funding together: the combo that flags liquidation cascades early",
        outline=(
            "Why OI alone or funding alone misleads.",
            "Rising OI + extreme funding = stacked, fragile positioning.",
            "Walk through a recent cascade using both metrics.",
            "How to use it for risk, not just for calling tops.",
        ),
    ),
    AngleSpec(
        angle="Term structure tells a story",
        title="Crypto term structure: what contango vs backwardation in quarterly futures is really saying",
        outline=(
            "Define contango / backwardation in the futures curve.",
            "What each regime implies about demand and leverage.",
            "How the curve shifted around a recent event.",
            "Using term structure as a slow, high-signal gauge.",
        ),
    ),
    AngleSpec(
        angle="Settlement skew around expiry",
        title="The settlement-skew window: why price often behaves oddly right around futures expiry",
        outline=(
            "How settlement is computed and why it's gameable at the margin.",
            "The pin / skew pattern around large expiries.",
            "What the data shows historically (be specific, avoid hype).",
            "How to size down / avoid getting chopped in the window.",
        ),
    ),
    AngleSpec(
        angle="Why basis blows out in a squeeze",
        title="Why basis explodes in a squeeze — and the position-sizing rule that keeps you solvent",
        outline=(
            "Mechanics of a squeeze: forced buying, perp races ahead of spot.",
            "Why even a 'neutral' basis trade can get margin-called.",
            "The sizing + collateral buffer rule that survives it.",
            "A concrete liquidation-avoidance checklist.",
        ),
    ),
    AngleSpec(
        angle="Real trade journal (with P&L)",
        title="My actual basis trade, start to finish — entry, funding collected, exit, and the P&L (incl. the ugly parts)",
        outline=(
            "The setup and why I took it (with the numbers I saw).",
            "What happened day by day, including the scary moment.",
            "The real P&L — no rounding up, no cherry-picking.",
            "What I'd size/time differently next time.",
        ),
    ),
    AngleSpec(
        angle="What I got wrong about basis",
        title="What I got wrong about basis trading — three expensive lessons, so you don't pay for them",
        outline=(
            "Mistake 1: ignoring exchange counterparty risk in the 'neutral' trade.",
            "Mistake 2: assuming funding stays positive (it flipped on me).",
            "Mistake 3: over-sizing because the trade 'felt' riskless.",
            "The simple rules I follow now + a question for the sub.",
        ),
    ),
]


def main() -> int:
    plan = build_plant_flag(
        topic="perp basis decay",
        platform="reddit",
        target="r/CryptoCurrency",
        angles=ANGLES,
        start_date=date.today(),
    )
    md = render_plant_flag_markdown(plan)
    out = ROOT / "docs" / "playbooks" / "PLANT_FLAG_perp_basis_reddit.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"Wrote {out} ({len(md.split())} words, {len(plan.days)} days).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
