"""Personal-finance vertical-pack curated content — the EVERGREEN layer.

Personal finance creators face two specific traps: (1) the affiliate-funded
review channel race-to-the-bottom, and (2) survivorship-biased success
stories. The pack biases toward defensible, evidence-based, jurisdiction-aware
content. Tax content is a credibility wedge most generalist creators avoid
because it's hard — that's the arbitrage.
"""

from __future__ import annotations

from core.vertical_pack import NicheContent


PERSONAL_FINANCE_CONTENT = NicheContent(
    niche="personal_finance",
    title="Personal Finance Content Arbitrage Pack",
    subtitle=(
        "Where the evidence-based and tax-literate content lives, where the "
        "affiliate slop is choking the platform, and how to occupy the gap. "
        "For creators who want to be trusted, not just watched."
    ),

    platform_hooks={
        "youtube": (
            "I walked through [tax / retirement scenario] with the actual "
            "spreadsheet. Here is what I changed and why.",
            "Three things [popular finance YouTuber] is wrong about. With the "
            "IRS pubs / official tax authority documents.",
            "The [investing strategy] that works in backtest and breaks in your "
            "real-life cash flow. Here is the data.",
            "A CFA / CPA walks through [topic]: assumptions, math, and where "
            "the generic advice falls apart.",
        ),
        "tiktok": (
            "POV: you just looked at your real [taxable / 401k / brokerage] "
            "account after [event]. Numbers in second 1.",
            "60 seconds: the difference between 'average return' and 'sequence "
            "of returns' — with one specific retirement example.",
            "Three numbers from your last paystub that nobody explained to you "
            "in school. Show them on screen.",
            "I ran [common advice] in a calculator. Here is when it actually "
            "loses you money.",
        ),
        "twitter": (
            "Quick thread: the math behind [common finance claim] and where it "
            "fails for normal incomes.",
            "[Recent tax / regulatory change] changes how [strategy] works. "
            "Three implications most people are missing:",
            "If you make $[X]-$[Y] a year, [common advice] is actually wrong. "
            "Here is the spreadsheet:",
            "Three lines from the [2024 / 2025 / 2026] tax code that nobody "
            "on FinTwit has explained yet:",
        ),
        "linkedin": (
            "What HR / benefits teams should be telling employees about "
            "[topic] but usually do not.",
            "Why [Fortune 500 / mid-market employer]'s 401k default settings "
            "are silently costing employees $[X] per year — and how to fix it.",
            "Risk-management lesson from [recent corporate failure] that "
            "applies to your personal financial plan.",
            "Why the personal-finance industry is years behind the academic "
            "evidence on [behavioral / investing topic].",
        ),
        "reddit": (
            "I work in [tax prep / financial planning / accounting] and these "
            "[Topic] questions keep coming up. Long answer with sources.",
            "Genuinely confused by [conflicting advice]. Here is what I have "
            "read, here is where I am stuck.",
            "12-month update on [protocol / strategy]. Full numbers — wins, "
            "losses, mistakes.",
            "Counter-take on [popular thread]: the consensus is wrong because "
            "[specific tax code / academic paper].",
        ),
        "substack": (
            "Why I changed my mind about [strategy] after [event]. With the "
            "spreadsheets that moved me.",
            "The [N]-step framework I use to evaluate a new financial product "
            "before I touch it.",
            "What [recent legislation / regulatory change] actually means for "
            "your taxes — annotated.",
            "I tried [popular strategy] for a year. Here is the dollar-level "
            "data including the years it underperformed.",
        ),
    },

    platform_anti_hooks={
        "youtube": (
            "'How I made $[X] in [Y] days' — viewer-correlated with scam-spam, "
            "algorithm and serious viewers both deprioritize.",
            "Thumbnails with cash piles / Lamborghinis / red arrows — tags "
            "your channel as get-rich-quick to the algorithm and to credible "
            "guests you would want.",
            "Generic 'top 5 stocks for 2026' — saturated to oblivion and "
            "destroys credibility when the picks underperform.",
        ),
        "tiktok": (
            "'I am 25 and bought a house with no money down' content — "
            "survivorship bias bait; comment section will eat it.",
            "Specific stock picks without disclosure — flagged by platform "
            "moderation and skeptical audience.",
            "'Sign up with my referral link for $[X]' as the hook — "
            "algorithm flags as affiliate spam; throttles you for weeks.",
        ),
        "twitter": (
            "Single-trade flexing without context — quote-RT debunkers will "
            "eat the post for free engagement at your expense.",
            "Engagement-bait questions ('what is your net worth?') — short-term "
            "rewarded, brand-destroying with the audience that pays for advice.",
            "Affiliate links in-thread without disclosure — kills credibility "
            "with the CFAs and CPAs who could amplify you.",
        ),
        "linkedin": (
            "Crypto-style hype language on a professional platform — corporate "
            "audience deprioritizes the post.",
            "Direct stock recommendations — reads as gambling content; "
            "algorithm punishes and compliance-conscious viewers block.",
            "'Side hustle to retire by 30' content — instantly tagged as "
            "get-rich-quick by the audience that actually has hiring power.",
        ),
        "reddit": (
            "Self-promo in r/personalfinance or r/Bogleheads without 10:1 "
            "community contribution first — instant ban + handle on a list.",
            "Title-only posts with vague claims — auto-removed in most "
            "quality subs.",
            "Repeating consensus (index funds, 25x rule) without your own data "
            "or angle — won't get upvoted.",
        ),
        "substack": (
            "Generic personal-finance essays without specific numbers, "
            "scenarios, or jurisdictional context — paid subscribers churn fast.",
            "Listicles without dollar-level math — audience can get them from "
            "Investopedia for free.",
            "No 'where I was wrong' content — without intellectual honesty, "
            "retention dies in 3 issues.",
        ),
    },

    format_adaptations={
        ("long_video", "short_video"): (
            "Find the single most counterintuitive dollar amount or "
            "percentage from the video. Put it on screen in second 1. "
            "30-60s, one number, one CTA."
        ),
        ("long_video", "thread"): (
            "Restate the central thesis as a 1-sentence claim. Build 7-10 "
            "tweets: claim -> 3 evidence tweets (with spreadsheet "
            "screenshots) -> counterarguments addressed -> conclusion. "
            "Video link goes LAST."
        ),
        ("long_video", "post"): (
            "Strip slang. Add a corporate / HR-policy framing. Lead with the "
            "implication for benefits or compensation strategy. 1000-1400 "
            "chars."
        ),
        ("thread", "longform_text"): (
            "Each tweet becomes a paragraph with full spreadsheet. Add a "
            "'methods' section restating your assumptions explicitly. Add a "
            "'jurisdictional caveats' section — this audience demands it."
        ),
        ("thread", "post"): (
            "Strip jargon (FIRE, mega-backdoor, basis points). Add ONE "
            "paragraph of corporate-comp framing. End with a question "
            "directed at HR or benefits leaders. 1200-1500 chars."
        ),
        ("thread", "short_video"): (
            "Take the single most counterintuitive number from the thread. "
            "Open the video with that number on screen. Use the rest of the "
            "thread as the script."
        ),
        ("longform_text", "thread"): (
            "Extract every spreadsheet row that fits in 280 chars into its "
            "own tweet. Lead with the most counterintuitive finding. Save "
            "the conclusion for the LAST tweet — drives saves."
        ),
        ("longform_text", "long_video"): (
            "Use the essay as the script. Add live spreadsheet annotations "
            "for the strongest 2-3 scenarios. Speed-read background "
            "sections; slow down where the math matters."
        ),
        ("discussion", "thread"): (
            "Take your top-upvoted reply — that is the thread thesis. Tag "
            "your sources from Reddit; this earns credibility and avoids "
            "looking like content theft."
        ),
        ("discussion", "longform_text"): (
            "The original Reddit post is your intro. Your accumulated replies "
            "become the body. Add a 'where I might be wrong' section that "
            "Reddit threads usually lack — converts to paid subscribers."
        ),
    },

    hot_topics=(
        "Mega-backdoor Roth mechanics in 2026 — post-recent legislative "
        "changes",
        "ESPP optimal sell strategies — the disqualifying-disposition math "
        "nobody explains correctly",
        "RSU concentration risk management for tech employees post-2024 "
        "downturn",
        "HSA-as-retirement-vehicle vs HSA-for-medical — the 30-year math",
        "Capital-gains harvesting bands and their interaction with "
        "Medicare IRMAA thresholds",
        "Cross-border tax planning for remote workers (US-CA-EU)",
        "Bond-tent / risk-parity strategies for the 5-year pre-retirement "
        "window",
    ),

    dead_topics=(
        "Generic 'top 5 ETFs for 2026' — saturated, low credibility, AI-spam "
        "infested",
        "'I retired at 35 with $1M' personal-story content — survivorship "
        "bias, audience saturated",
        "Basic 'what is a 401k' explainers — content saturation index near 100%",
        "Generic dividend-investing hype — well-funded grifters own this corner",
        "'5 side hustles to make $1k/month' listicles — algorithm flags as "
        "MLM-adjacent",
        "Generic credit-card-points content — Doctor of Credit and others "
        "own this corner; competing is brand-suicide",
    ),

    emerging_topics=(
        "AI-driven personal-finance products and their failure modes",
        "Direct-indexing for tax-loss harvesting outside the ultra-HNW segment",
        "GLP-1 healthcare cost projections and HSA / FSA implications",
        "Retirement planning under sequence-of-returns risk in a 2-3% real "
        "rate world",
        "Stablecoin / fintech savings products — the FDIC-coverage fine print",
        "Estate-planning automation tools and where they fail",
    ),

    edge_audit_questions=(
        "Can a CFA / CPA identify your work from 3 random posts without "
        "your handle showing?",
        "Do you have a signature framework or metric you reuse "
        "(e.g. your own version of safe-withdrawal math)?",
        "Can your most loyal reader explain your investment philosophy in "
        "one sentence?",
        "Have you publicly admitted you were wrong about a strategy in the "
        "last 12 months?",
        "Do you write about ONE corner of finance (tax, retirement, RSU), "
        "not 'personal finance' broadly?",
        "Is your vocabulary distinct from the consensus (you avoid: 'FIRE', "
        "'hustle', 'passive income')?",
        "Do at least 30% of your posts include numbers, spreadsheets, or "
        "specific scenarios?",
        "Can you produce a spreadsheet-based post in under 2 hours from "
        "scenario to publish?",
        "Have you said something unpopular about a famous finance figure in "
        "the last 90 days, with math?",
        "Are at least 3 of your top-10 posts about the same sub-niche?",
        "Do you have a pinned post explaining your assumptions and "
        "methodology?",
        "Have you turned down an affiliate / referral offer in the last "
        "12 months on principle?",
        "Do you re-engage with substantive replies within 24h of posting?",
        "Have you documented at least one strategy that did NOT work, with "
        "dollar-level numbers?",
        "Do you publish on a fixed cadence (weekly Substack, daily Twitter, "
        "etc.)?",
        "Is your bio specific (mentions a sub-niche, credential, or "
        "philosophy), not 'personal finance creator'?",
        "Do you have a written 'what would change my mind' on your main "
        "strategies?",
        "Can you name 3 specific people whose work has changed your mind "
        "this year?",
        "Have you been quoted or cited by another non-aligned creator in "
        "the last 90 days?",
        "Do you keep a public 'errata' page where you correct prior posts?",
    ),

    failure_modes=(
        "Tax and regulatory environments change. Anything jurisdictional in "
        "this pack assumes 2026 US rules unless flagged. Re-run the tool "
        "quarterly or buy the $49 refresh after any major tax-law change.",
        "Affiliate-link gravity is enormous in this niche. The pack "
        "opportunities assume you are willing to leave 5-6-figure annual "
        "affiliate income on the table to keep credibility.",
        "LinkedIn arbitrage requires a non-anon professional brand with "
        "verifiable credentials. If your handle is anonymous, the LinkedIn "
        "opportunities will underdeliver. Open a separate professional "
        "account.",
        "Substack arbitrage rewards depth and jurisdictional precision. If "
        "you cannot write 1500+ words on a specific tax / regulatory "
        "scenario, focus on Twitter and Reddit instead.",
        "Format-adaptation difficulty is REAL effort. A tax-strategy thread "
        "may take 4-6 hours to convert to a clean YouTube walkthrough.",
        "This pack assumes you have an existing audience (>2k followers "
        "somewhere). If you are at zero, focus on volume on Reddit and "
        "TikTok first — the arbitrage matters less than reps.",
    ),

    deep_dive_template_by_target={
        "twitter": {
            "structure": (
                "Tweet 1: Counterintuitive dollar amount or tax-code finding.",
                "Tweet 2-3: 2-3 evidence tweets with spreadsheet screenshots.",
                "Tweet 4: Address the standard objection (e.g. 'but the IRS pub says...').",
                "Tweet 5: One specific chart or spreadsheet.",
                "Tweet 6: 'What would change my mind' — earns trust, prompts replies.",
                "Tweet 7: Conclusion + a question targeted at CFAs / CPAs.",
            ),
            "cta": "Quote-RT the original IRS pub / regulatory source; never "
                   "end-thread with an affiliate link.",
            "posting_time_utc": "Tue/Wed/Thu 13:00-15:00 UTC (US workday + "
                                "EU end-of-day)",
            "estimated_length": "7-10 tweet thread; ~1800 chars total",
        },
        "linkedin": {
            "structure": (
                "Line 1: A specific dollar amount or population-level claim.",
                "Para 1: Restate with context (recent legislation / IRS pub).",
                "Para 2: The mechanism / framework — accessible to non-finance readers.",
                "Para 3: Specific implication for benefits / compensation strategy.",
                "Para 4: A 1-sentence question for HR / benefits / finance leaders.",
            ),
            "cta": "End with a question targeting CFOs, benefits leaders, or "
                   "compensation analysts — never general consumers.",
            "posting_time_utc": "Tue/Wed 09:00 + 17:00 UTC",
            "estimated_length": "1000-1400 chars",
        },
        "tiktok": {
            "structure": (
                "0-3s: The counterintuitive dollar amount on screen.",
                "3-15s: State the claim verbally + show the spreadsheet.",
                "15-45s: The proof point — one specific scenario.",
                "45-60s: The implication + a stitch-friendly CTA.",
            ),
            "cta": "'Stitch with your income bracket' OR 'Comment your AGI "
                   "range and I'll do a custom one'",
            "posting_time_utc": "Daily 18:00-21:00 local audience time",
            "estimated_length": "30-60 seconds, vertical 9:16",
        },
        "substack": {
            "structure": (
                "Hook (1 paragraph): the counterintuitive number.",
                "Body (5-8 sections): claim + spreadsheet + counter-argument.",
                "Spreadsheet exhibit (non-negotiable for this audience).",
                "Limitations + jurisdictional caveats + 'what would change my mind'.",
                "Conclusion + subscribe CTA.",
            ),
            "cta": "Subscribe CTA at top AND bottom; share button after the "
                   "strongest spreadsheet.",
            "posting_time_utc": "Sunday 14:00 UTC",
            "estimated_length": "1500-2500 words; longer if spreadsheet exhibit warrants",
        },
        "youtube": {
            "structure": (
                "0-10s: The hook + the specific outcome of the video.",
                "10-60s: Context (cite IRS pub / regulatory source explicitly).",
                "1-5min: Walk through the spreadsheet step-by-step.",
                "5-8min: The take-home — explicit, reproducible, jurisdictional caveats.",
                "Last 30s: CTA + tease of next video.",
            ),
            "cta": "Pinned comment with the spreadsheet link and a 'where I "
                   "might be wrong' note.",
            "posting_time_utc": "Thursday 19:00 UTC",
            "estimated_length": "8-15 minute longform",
        },
        "reddit": {
            "structure": (
                "Title: A specific, falsifiable claim — not clickbait.",
                "TL;DR (3 lines max).",
                "Full analysis with spreadsheet and citations.",
                "Sources section (IRS pubs, regulatory links).",
                "'Where I might be wrong' section.",
                "Genuine question to the community at the end.",
            ),
            "cta": "Respond to every top-level comment within 12h.",
            "posting_time_utc": "Sunday/Monday 14:00 UTC",
            "estimated_length": "800-2000 words; depth matters more than length",
        },
    },
)
