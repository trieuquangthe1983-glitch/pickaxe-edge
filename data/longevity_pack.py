"""Longevity vertical-pack curated content — the EVERGREEN layer.

Longevity is a high-WTP audience that punishes weak credibility. The pack
biases hard toward intellectual honesty: cite peer review, never give medical
advice, separate intervention from belief, and call out the supplement-grifter
gravitational pull that swallows most longevity creators.
"""

from __future__ import annotations

from core.vertical_pack import NicheContent


LONGEVITY_CONTENT = NicheContent(
    niche="longevity",
    title="Longevity Content Arbitrage Pack",
    subtitle=(
        "Where the peer-reviewed evidence is converging and which platforms are "
        "still saturated with broscience. For creators who want to be cited, "
        "not laughed at, in five years."
    ),

    platform_hooks={
        "youtube": (
            "I redid [popular protocol] for 90 days. Here is the bloodwork, "
            "not the vibes.",
            "Three things [famous longevity figure] is wrong about. With the papers.",
            "The [intervention] looks great on a 6-month study and breaks at 24 "
            "months. Here is the data nobody links to.",
            "A pharmacologist walks through [supplement]: absorption, half-life, "
            "what the marketing leaves out.",
        ),
        "tiktok": (
            "POV: you got the bloodwork back and the [popular protocol] tanked your "
            "LDL. Show the numbers, fast.",
            "60 seconds: the difference between 'animal study' and 'this works for "
            "humans' — with one specific example from this week.",
            "I checked the supplement my mom is taking on PubMed. Here is what I "
            "found in 45 seconds.",
            "'Reverse aging' headline in 10 seconds. Actual paper finding in 50 "
            "seconds. Stitch ready.",
        ),
        "twitter": (
            "Quick thread: what the [recent longevity study] actually said vs the "
            "headline. With the figures.",
            "The strongest evidence-based intervention nobody is selling because "
            "nobody can patent it:",
            "[Famous longevity figure] just changed their position on [topic]. The "
            "underlying papers explain why — and why the change is honest, not flip-flop.",
            "Three biomarkers that move in 12 weeks of lifestyle change. Three that "
            "do not, no matter what your podcaster says. Here are the studies.",
        ),
        "linkedin": (
            "What occupational health programs are quietly adopting from the "
            "longevity literature in 2026 — and what they are still ignoring.",
            "Why the corporate wellness industry is years behind the published "
            "evidence on [intervention]. The actuarial implications.",
            "A clinician's take on [recent paper]: what it means for primary care, "
            "not just biohackers.",
            "The economics of preventive health: per-QALY math on [intervention] "
            "vs reactive treatment.",
        ),
        "reddit": (
            "I work in [clinical lab / pharmacy / endo / lipidology] and the "
            "[popular protocol] questions keep coming up. Here is the long answer "
            "with sources.",
            "Genuinely confused by [conflicting studies]. Here is what I have "
            "read, here is where I am stuck. Help me reconcile.",
            "12-month n=1 on [protocol]. Full bloodwork timeline included. Ask me "
            "anything; happy to be wrong.",
            "Counter-take on [popular thread]: the consensus is wrong because "
            "[specific paper / mechanism]. Change my mind.",
        ),
        "substack": (
            "Why I changed my mind about [intervention] after [event]. With the "
            "papers that moved me.",
            "The [N]-step framework I use to evaluate a new longevity intervention "
            "before I try it on myself.",
            "What [recent study] actually means (and does not mean) — annotated "
            "figure by figure.",
            "I tried [protocol] for a year. Here is the n=1 data including the "
            "biomarkers that got worse.",
        ),
    },

    platform_anti_hooks={
        "youtube": (
            "'I reversed my biological age by [N] years' clickbait — instantly "
            "tags you as supplement-grift in the algorithm and with serious viewers.",
            "Thumbnails with shocked face + before/after photos — kills credibility "
            "with clinical viewers who refer the most patients.",
            "'The ONE thing big pharma does not want you to know' — guarantees "
            "you will never be invited to a podcast that matters.",
        ),
        "tiktok": (
            "Vague 'morning routines' with no biomarker context — saturated; "
            "platform punishes generalist longevity content now.",
            "Citing 'a study' without naming the journal or year — immediate "
            "duet-debunk fodder; you lose audience faster than you gain.",
            "Selling a supplement in the first video on a new account — "
            "algorithm flags it as MLM-adjacent; you stay throttled forever.",
        ),
        "twitter": (
            "Posting hot takes on [protocol] without the underlying paper — "
            "quote-RT debunkers will eat the post and tarnish your handle.",
            "Engagement-bait questions ('what's your morning stack?') — "
            "algorithmically rewarded short-term, brand-destroying long-term.",
            "Affiliate links in-thread — kills credibility with the doctors/PhDs "
            "who matter and who block on sight.",
        ),
        "linkedin": (
            "Biohacker slang or 'wellness influencer' tone — corporate audience "
            "deprioritizes the post and your career-side audience disengages.",
            "Recommending a specific supplement brand — reads as paid promotion "
            "without disclosure; reduces the ceiling on enterprise outreach.",
            "Medical advice framed as fact — opens you to liability and gets "
            "you reported.",
        ),
        "reddit": (
            "Self-promo in r/longevity or r/Biohackers without months of "
            "community contribution first — instant ban + handle on a list.",
            "Citing a single study as definitive — top commenters will rip it apart "
            "and downvote you to invisibility.",
            "Repeating consensus arguments without your own data — won't get "
            "upvoted; need a real counter-take or n=1 to break out.",
        ),
        "substack": (
            "Pure motivational essays without specific protocols, numbers, or "
            "bloodwork — paid subscribers churn within 3 issues.",
            "Listicles ('5 supplements I take every morning') without dosage, "
            "timing, biomarker rationale — looks like influencer template.",
            "No 'what I was wrong about last year' section — without intellectual "
            "honesty, this audience leaves for substacks that have it.",
        ),
    },

    format_adaptations={
        ("long_video", "short_video"): (
            "Find the single most counterintuitive bloodwork number or study "
            "finding. Lead the short with that number on screen in second 1. "
            "30-60s, one idea, one number, one CTA."
        ),
        ("long_video", "thread"): (
            "Restate the central thesis as a 1-sentence falsifiable claim. "
            "Build 7-10 tweets: claim -> evidence (with figure embeds) -> "
            "counterarguments addressed -> 'what would change my mind' -> "
            "video link at the END."
        ),
        ("long_video", "post"): (
            "Strip biohacker slang. Rewrite for a clinician's tone. Lead with "
            "the population-level implication, not the n=1 detail. 1000-1400 "
            "chars, professional question at the end."
        ),
        ("thread", "longform_text"): (
            "Each tweet becomes a paragraph. Add a 'methods' section restating "
            "exactly how to reproduce your protocol. Add a 'limitations' "
            "section — this audience demands it."
        ),
        ("thread", "post"): (
            "Strip jargon ('biological age', 'mTOR', 'NAD' without context). "
            "Add a sentence of public-health framing. End with a question "
            "directed at clinicians, not enthusiasts. 1200-1500 chars."
        ),
        ("thread", "short_video"): (
            "Take the single most counterintuitive number from the thread. "
            "Open the video with that number on a card. Use the rest of the "
            "thread as your script."
        ),
        ("longform_text", "thread"): (
            "Extract every cited paper into its own tweet (1 line + link). Lead "
            "the thread with the strongest counterintuitive finding. Save the "
            "synthesis for the last tweet — drives saves and replies."
        ),
        ("longform_text", "long_video"): (
            "Use the essay as the script. Add a figure-by-figure walkthrough "
            "for the strongest 2-3 cited papers. Speed-read background "
            "sections; slow down on data figures."
        ),
        ("discussion", "thread"): (
            "Your top reply (most upvoted) is the thread thesis. Cite the OP "
            "thread; this earns credibility with the audience and avoids "
            "looking like content theft."
        ),
        ("discussion", "longform_text"): (
            "The original Reddit post is your intro. Your replies become the body. "
            "Add a 'why I might be wrong' section that Reddit threads usually "
            "lack — converts to paid subscribers."
        ),
    },

    hot_topics=(
        "VO2max as the single strongest mortality predictor — under-explained "
        "outside the cardio community",
        "ApoB vs LDL — what the 2024-2025 lipidology consensus actually says",
        "Zone 2 vs HIIT — the false dichotomy and the actual periodization",
        "Time-restricted eating evidence updates — the 2024 walk-back from "
        "early enthusiasts",
        "Continuous glucose monitors for non-diabetics — what the well-designed "
        "studies show vs what wellness brands sell",
        "Sauna evidence base — Finnish cohort vs interventional gap",
        "Sleep apnea underdiagnosis in healthy-looking populations",
    ),

    dead_topics=(
        "'Reverse your biological age by N years' — saturated, low credibility",
        "Generic 'morning routine' content — content saturation index near 100%",
        "Resveratrol single-supplement hype — disproven enough that posting helps "
        "the wrong crowd",
        "'5 supplements I take every day' listicles — looks like affiliate template",
        "Generic NMN/NAD+ promotion — well-funded grifters own this niche; "
        "competing is brand-suicide",
        "'I am Y years old and look Z' — physical-appearance framing kills "
        "credibility with the clinician audience that drives referrals",
    ),

    emerging_topics=(
        "GLP-1 agonists outside diabetes — the 5-year safety question and the "
        "muscle-loss debate",
        "Senolytic clinical-trial readouts (dasatinib + quercetin and follow-ups)",
        "Microbiome interventions: what survived replication, what did not",
        "Cardiometabolic risk in young endurance athletes — the calcium-score "
        "surprise data",
        "Hormone replacement re-evaluation post-WHI walk-back",
        "AI-driven biological age clocks — methodological critiques and the "
        "next generation",
    ),

    edge_audit_questions=(
        "Can a clinician identify your work from 3 random posts without your "
        "handle showing?",
        "Do you have a signature framework, metric, or phrasing you reuse?",
        "Can your most loyal reader explain your evaluation method in one "
        "sentence?",
        "Have you publicly admitted you were wrong about an intervention in the "
        "last 12 months?",
        "Do you write about ONE corner of longevity (e.g. lipidology, sleep), "
        "not 'longevity' broadly?",
        "Is your vocabulary distinct from the consensus (you avoid: 'reverse "
        "aging', 'biohack', 'optimize')?",
        "Do at least 30% of your posts cite a specific paper by title or DOI?",
        "Can you produce a paper-walkthrough post in under 3 hours from PDF "
        "to publish?",
        "Have you said something unpopular about a famous longevity figure in "
        "the last 90 days, with evidence?",
        "Are at least 3 of your top-10 posts about the same sub-niche?",
        "Do you have a pinned post / about page explaining your evaluation "
        "method?",
        "Have you turned down a supplement-brand sponsorship in the last 12 "
        "months?",
        "Do you re-engage with substantive replies within 24h of posting?",
        "Have you documented at least one n=1 protocol that did NOT work, with "
        "full biomarker data?",
        "Do you publish on a fixed cadence (weekly Substack, daily Twitter, etc.)?",
        "Is your bio specific (mentions a sub-niche, role, or method), not "
        "'longevity researcher'?",
        "Do you have a written 'what would change my mind' for your strongest "
        "claims?",
        "Can you name 3 specific people whose work has changed your mind this "
        "year?",
        "Have you been quoted or cited by another non-aligned creator in the "
        "last 90 days?",
        "Do you keep a public 'errata' page where you log corrections?",
    ),

    failure_modes=(
        "Longevity moves slowly but headlines move fast. An opportunity that "
        "looks open this month can disappear when a single high-profile creator "
        "covers it. Re-run the tool quarterly OR buy the $49 refresh.",
        "This audience punishes weak credibility harder than any other niche. "
        "If your bio does not signal expertise (clinician, PhD, n=1 with "
        "bloodwork), the LinkedIn and Substack opportunities will under-deliver.",
        "Medical-advice framing is a liability risk. The pack assumes you will "
        "frame everything as 'evidence overview' or 'n=1 report', not "
        "'do this'. If you cannot resist the latter, the LinkedIn channel will "
        "actively hurt you.",
        "Supplement-affiliate temptation is enormous in this niche and "
        "irreversibly destroys credibility. The pack opportunities assume you "
        "are willing to leave 6-figure affiliate money on the table.",
        "Format adaptation difficulty here is REAL: a TikTok adapted from a "
        "20-minute paper-walkthrough YouTube often needs a different framing, "
        "not just a cut. Budget 3-5 hours per cross-platform adaptation.",
        "This pack assumes you can read a paper end-to-end. If you cannot, the "
        "Substack and LinkedIn opportunities will be unforgiving and you should "
        "focus on Reddit/Twitter where shorter formats forgive less depth.",
    ),

    deep_dive_template_by_target={
        "twitter": {
            "structure": (
                "Tweet 1: Counterintuitive finding from the paper / cohort — 1 sentence.",
                "Tweet 2-3: 2-3 evidence tweets, each citing a figure or number.",
                "Tweet 4: Address the obvious counterargument from the consensus head-on.",
                "Tweet 5: One specific chart or figure screenshot.",
                "Tweet 6: 'What would change my mind' — earns trust, prompts replies.",
                "Tweet 7: Conclusion + a clinician-targeted question.",
            ),
            "cta": "Quote-RT the original paper or author; never end-thread with "
                   "an affiliate link.",
            "posting_time_utc": "Tue/Wed/Thu 13:00-15:00 UTC (overlap of US "
                                "clinical workday + EU end-of-day)",
            "estimated_length": "7-10 tweet thread; ~1800 chars total",
        },
        "linkedin": {
            "structure": (
                "Line 1: A specific number or population-level claim.",
                "Para 1: Restate with one piece of context (e.g. recent meta-analysis).",
                "Para 2: The mechanism / framework — accessible to non-clinical readers.",
                "Para 3: Specific implication for occupational health or actuarial planning.",
                "Para 4: A 1-sentence question directed at clinicians or HR leaders.",
            ),
            "cta": "End with a question targeting clinicians, benefits leaders, "
                   "or actuaries — never general consumers.",
            "posting_time_utc": "Tue/Wed 09:00 + 17:00 UTC (US morning + EU close)",
            "estimated_length": "1000-1400 chars; long enough to add nuance, "
                                "short enough to scan",
        },
        "tiktok": {
            "structure": (
                "0-3s: The single counterintuitive number on screen.",
                "3-15s: State the claim verbally + show the supporting figure.",
                "15-45s: The proof point — one specific study or cohort number.",
                "45-60s: The implication + a stitch-friendly CTA.",
            ),
            "cta": "'Stitch with your n=1' OR 'Comment your biomarker and I'll "
                   "make a custom one'",
            "posting_time_utc": "Daily 18:00-21:00 local audience time",
            "estimated_length": "30-60 seconds, vertical 9:16",
        },
        "substack": {
            "structure": (
                "Hook (1 paragraph): the most counterintuitive finding.",
                "Body (5-8 sections): claim + figure + counter-argument per section.",
                "Methods / how to reproduce (non-negotiable for this audience).",
                "Limitations + 'what would change my mind'.",
                "Conclusion + subscribe CTA.",
            ),
            "cta": "Subscribe CTA at top AND bottom; share button after the "
                   "strongest figure.",
            "posting_time_utc": "Sunday 14:00 UTC (start-of-week reading; "
                                "highest open rate)",
            "estimated_length": "1500-2500 words; longer if a figure walkthrough warrants",
        },
        "youtube": {
            "structure": (
                "0-10s: The hook + the specific outcome of the video.",
                "10-60s: Context (cite paper, name authors, link DOI).",
                "1-5min: Walk through the analysis step-by-step.",
                "5-8min: The specific take-home — explicit and reproducible.",
                "Last 30s: CTA + tease of next video.",
            ),
            "cta": "Pinned comment with the paper DOIs and a 'what would change "
                   "my mind' note.",
            "posting_time_utc": "Thursday 19:00 UTC (peak weekly retention window)",
            "estimated_length": "8-15 minute longform; tighter is fine if the "
                                "paper walkthrough is dense",
        },
        "reddit": {
            "structure": (
                "Title: A specific, falsifiable claim — not clickbait.",
                "TL;DR (3 lines max).",
                "Full analysis with paper citations.",
                "Sources section (DOIs and links).",
                "'Where I might be wrong' section.",
                "Genuine question to the community at the end.",
            ),
            "cta": "Respond to every top-level comment within 12h — drives the "
                   "algorithm and earns referrals.",
            "posting_time_utc": "Sunday/Monday 14:00 UTC",
            "estimated_length": "800-2000 words; depth matters more than length",
        },
    },
)
