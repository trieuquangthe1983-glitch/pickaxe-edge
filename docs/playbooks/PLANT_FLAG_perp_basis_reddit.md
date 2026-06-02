# PLANT FLAG — `perp basis decay` on r/CryptoCurrency

_Phase 1 of the self-mining campaign · 14 days · start 2026-06-02 · platform: reddit_

## The objective

Establish a credible presence on **r/CryptoCurrency** around **perp basis decay**. Ship daily, reply to every comment, and measure a baseline. You are NOT trying to go viral — you are proving you can show up and that the topic lands with this audience.

**Baseline metric:** median comments-per-post across the 14 days (depth > upvotes for audience-building).

## Before day 1 — read this

- Use a Reddit account with standing in the sub (age + some karma). A brand-new account posting daily gets filtered or banned. If yours is new, spend the first 3 days ONLY commenting, then start the post schedule.
- Re-read the subreddit rules. Many crypto subs ban self-promo and price calls. These posts are educational/analytical — keep them that way.
- Do NOT put external links in post bodies during PLANT FLAG. Build trust first.
- Auto-posting: set `PICKAXE_PUBLISHER=reddit` (see docs/AUTOPOST.md) OR post manually from the daily brief. Either way, LOG the outcome.

## The 14-day schedule

### Day 1 (2026-06-02) — What perp basis actually is

**Title:** Perp 'basis' explained without the jargon: why the perpetual price drifts from spot

**Outline:**
1. Define basis = perp mark price - spot index price, in plain terms.
2. Why a contract with no expiry needs a tether back to spot at all.
3. Show a recent example where basis widened, with the actual numbers.
4. End: 'basis is the market's real-time vote on positioning.'

**Operator note:** WARM UP FIRST. Before posting, spend 30 min leaving 5 genuine comments on recent threads. A footprint before your first post halves the ban risk.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 2 (2026-06-03) — Why funding exists

**Title:** Funding rate isn't a fee. It's the mechanism that drags the perp back to spot.

**Outline:**
1. Funding = periodic payment between longs and shorts, not exchange profit.
2. Positive funding -> longs pay shorts -> incentive to short the rich perp.
3. Walk through one 8h funding cycle with real % numbers.
4. Why this keeps the perp roughly pinned to spot over time.

**Operator note:** Reply to every comment on yesterday's post within 12h. Engagement begets reach.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 3 (2026-06-04) — Basis decay into expiry (futures)

**Title:** Basis decay 101: why dated futures converge to spot, and what that path tells you

**Outline:**
1. Dated futures vs perps: expiry forces convergence.
2. The decay curve from premium to zero as expiry approaches.
3. How carry traders harvest this convergence.
4. What an unusually steep/flat curve signals about demand.

**Operator note:** Post in your best slot (Sun/Mon 14:00 UTC tends to peak). No external links yet.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 4 (2026-06-05) — Reading funding as a positioning gauge

**Title:** How to read the funding rate as a crowding meter (and spot over-levered longs)

**Outline:**
1. Sustained high positive funding = crowded longs paying to stay in.
2. Why crowded sides are fragile (liquidation fuel).
3. Show a case where extreme funding preceded a flush.
4. Caveat: funding alone isn't a signal — pair it with OI.

**Operator note:** Cite a number or a chart in the body. The audience trusts specifics, not vibes.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 5 (2026-06-06) — The cash-and-carry / delta-neutral trade

**Title:** The delta-neutral basis trade, explained simply: get paid funding with no price risk

**Outline:**
1. Long spot + short perp = market-neutral, collect positive funding.
2. Why this isn't free money: the risks (funding flips, exchange risk).
3. A worked example with position sizes and expected yield.
4. When the trade is worth it vs when it isn't.

**Operator note:** Read the subreddit rules again. Make sure today's post doesn't trip self-promo filters.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 6 (2026-06-07) — Annualizing funding into APR

**Title:** Turning 0.01% / 8h funding into a real APR — the math most people skip

**Outline:**
1. The compounding math: per-8h -> daily -> annualized.
2. A table of common funding rates and their APRs.
3. Why headline APRs are misleading (funding is not constant).
4. How to estimate a realistic expected yield, not the peak.

**Operator note:** Skim the top posts this week. Match the GOOD ones' structure, not their topic.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 7 (2026-06-08) — When negative funding is a gift

**Title:** Negative funding: when the market literally pays you to hold a long

**Outline:**
1. What negative funding means (shorts pay longs).
2. Why it happens (crowded shorts / fear).
3. How to capture it delta-neutral vs directionally.
4. The trap: negative funding often coincides with real downside risk.

**Operator note:** WEEK-1 REVIEW: run the learner. Which title style got the most COMMENTS (not upvotes)?
**Measure:** Record upvotes, comments, and net new followers. Then run the learner.

### Day 8 (2026-06-09) — Cross-exchange funding arbitrage

**Title:** Funding-rate arbitrage across exchanges: harvesting the spread, and why it's harder than it looks

**Outline:**
1. Same asset, different funding on exchange A vs B.
2. The structure: long where funding is negative, short where positive.
3. Real frictions: transfer time, margin, exchange counterparty risk.
4. When the spread actually clears costs.

**Operator note:** Double down on whatever title style won the week-1 review. Vary the topic, keep the form.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 9 (2026-06-10) — OI + funding = liquidation setups

**Title:** Open interest + funding together: the combo that flags liquidation cascades early

**Outline:**
1. Why OI alone or funding alone misleads.
2. Rising OI + extreme funding = stacked, fragile positioning.
3. Walk through a recent cascade using both metrics.
4. How to use it for risk, not just for calling tops.

**Operator note:** Ask one genuine question at the end of the post. Questions out-perform statements.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 10 (2026-06-11) — Term structure tells a story

**Title:** Crypto term structure: what contango vs backwardation in quarterly futures is really saying

**Outline:**
1. Define contango / backwardation in the futures curve.
2. What each regime implies about demand and leverage.
3. How the curve shifted around a recent event.
4. Using term structure as a slow, high-signal gauge.

**Operator note:** Quote a prominent figure and respectfully disagree with evidence. Controversy = comments.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 11 (2026-06-12) — Settlement skew around expiry

**Title:** The settlement-skew window: why price often behaves oddly right around futures expiry

**Outline:**
1. How settlement is computed and why it's gameable at the margin.
2. The pin / skew pattern around large expiries.
3. What the data shows historically (be specific, avoid hype).
4. How to size down / avoid getting chopped in the window.

**Operator note:** Add a 'where I might be wrong' line. Intellectual honesty compounds trust on Reddit.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 12 (2026-06-13) — Why basis blows out in a squeeze

**Title:** Why basis explodes in a squeeze — and the position-sizing rule that keeps you solvent

**Outline:**
1. Mechanics of a squeeze: forced buying, perp races ahead of spot.
2. Why even a 'neutral' basis trade can get margin-called.
3. The sizing + collateral buffer rule that survives it.
4. A concrete liquidation-avoidance checklist.

**Operator note:** Cross-link one earlier post in a comment (not the body) where genuinely relevant.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 13 (2026-06-14) — Real trade journal (with P&L)

**Title:** My actual basis trade, start to finish — entry, funding collected, exit, and the P&L (incl. the ugly parts)

**Outline:**
1. The setup and why I took it (with the numbers I saw).
2. What happened day by day, including the scary moment.
3. The real P&L — no rounding up, no cherry-picking.
4. What I'd size/time differently next time.

**Operator note:** Prep tomorrow's finale: pick your single best insight of the 14 days to expand.
**Measure:** Record upvotes + comments + any follower delta within 24h of posting.

### Day 14 (2026-06-15) — What I got wrong about basis

**Title:** What I got wrong about basis trading — three expensive lessons, so you don't pay for them

**Outline:**
1. Mistake 1: ignoring exchange counterparty risk in the 'neutral' trade.
2. Mistake 2: assuming funding stays positive (it flipped on me).
3. Mistake 3: over-sizing because the trade 'felt' riskless.
4. The simple rules I follow now + a question for the sub.

**Operator note:** FINALE: post your trade journal / 'what I got wrong'. Then run the phase-exit check.
**Measure:** Record outcomes for the finale + tally the 14-day totals.

## Phase-exit checklist (advance to BUILD CADENCE only if all true)

- [ ] Shipped 14 posts on r/CryptoCurrency without missing two days in a row.
- [ ] At least 1 post beat the subreddit's typical comment count for a new account.
- [ ] You replied to >=80% of comments within 24h.
- [ ] The learner has >=3 posts with outcomes and surfaced a leading title style.
- [ ] You can name the ONE angle that resonated most — that's your BUILD CADENCE seed.

---
_When you can tick every box, you've proven the gap is real and you have a repeatable form. Move to BUILD CADENCE: keep daily on the winning angle, add a weekly cross-post to a second platform._