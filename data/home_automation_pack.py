"""Home automation vertical-pack curated content — the EVERGREEN layer.

Home automation has a strong DIY/maker base who values reproducibility, BOM
detail, and honest failure logs over polished aspirational content. The pack
biases toward technical depth, vendor-neutral comparison, and the unglamorous
reliability questions (uptime, fallbacks, marriage acceptance factor).
"""

from __future__ import annotations

from core.vertical_pack import NicheContent


HOME_AUTOMATION_CONTENT = NicheContent(
    niche="home_automation",
    title="Home Automation Content Arbitrage Pack",
    subtitle=(
        "Where the actually-reproducible builds live, where the affiliate-review "
        "channels are saturated, and how to occupy the gap. For makers who want "
        "their docs to be the canonical reference, not next month's regret."
    ),

    platform_hooks={
        "youtube": (
            "I rebuilt my [Z-Wave / Zigbee / Matter] mesh from scratch after [event]. "
            "Here is the BOM, the wiring, and the three things I would change.",
            "Three things the [popular YouTuber] build leaves out — and why they "
            "matter at month 18.",
            "I A/B tested [protocol] vs [protocol] for 90 days in a real house. "
            "Here is the uptime data.",
            "The [smart-home product] that looks great in the demo and breaks at "
            "scale. Here is the post-mortem.",
        ),
        "tiktok": (
            "POV: the power goes out and [thing] still works because I wired the "
            "fallback. Show the fallback in second 1.",
            "60 seconds: the difference between local-control and cloud-control — "
            "with one specific outage example.",
            "Three flags in your YAML / config that nobody told you about. Show "
            "them on screen.",
            "I bought the cheapest [device] off [marketplace] and put a "
            "[gateway] in front of it. Here is what happened.",
        ),
        "twitter": (
            "Quick thread: why [popular protocol] breaks at the third hop and "
            "how to architect around it.",
            "[Recent firmware / standard change] silently broke [behavior]. Three "
            "fixes most homes still need:",
            "The [N]-step decision tree I use for 'should I add this to the smart "
            "home or leave it dumb':",
            "Three lines from the [Matter / Thread / Zigbee] spec that nobody on "
            "smart-home Twitter is talking about:",
        ),
        "linkedin": (
            "What facilities / property-tech leaders should be learning from "
            "open-source smart-home — and what the commercial BMS vendors are "
            "behind on.",
            "Why [commercial smart-building product] is years behind the "
            "open-source community on [feature] — and the procurement implications.",
            "Resilience lesson from a residential smart-home outage that applies "
            "to commercial building automation.",
            "Why the smart-home industry is years behind the open-source "
            "community on local-control as a default.",
        ),
        "reddit": (
            "I work in [networking / electrical / OT security] and these [topic] "
            "questions keep coming up. Long answer with diagrams.",
            "Genuinely confused by [conflicting docs]. Here is what I have tried, "
            "here is where I am stuck.",
            "12-month update on my [build]. Full uptime / failure log, "
            "including the embarrassing parts.",
            "Counter-take on [popular thread]: the consensus is wrong because "
            "[specific spec section / failure mode].",
        ),
        "substack": (
            "Why I changed my mind about [protocol / product] after [event]. With "
            "the logs that moved me.",
            "The [N]-step framework I use to evaluate a new smart-home product "
            "before it touches my network.",
            "What [recent standard release] actually means — annotated, with the "
            "rough edges.",
            "I ran [setup] for a year. Here is the uptime data including the "
            "months it broke.",
        ),
    },

    platform_anti_hooks={
        "youtube": (
            "Generic 'best smart home device 2026' affiliate-review videos — "
            "saturated, AI-spam infested, low trust.",
            "Shocked-face thumbnails with red arrows — kills credibility with "
            "the maker community.",
            "'My entire smart home setup' tours without BOM and config — "
            "audience cannot reproduce, so they cannot share.",
        ),
        "tiktok": (
            "Aesthetic 'aspirational smart home' content without technical "
            "substance — algorithm punishes once the bounce rate hits the maker "
            "audience.",
            "Long monologues with no visual proof in the first 3 seconds — "
            "algorithm kills retention.",
            "Affiliate-link CTAs in the first 60s on a new account — flagged "
            "as MLM-adjacent; throttled.",
        ),
        "twitter": (
            "Hot takes on [product] without reproducible logs — replies will "
            "tear it apart.",
            "Engagement-bait questions ('what protocol do you use?') — "
            "short-term wins, brand-destroying long-term.",
            "Vendor-affiliate links without disclosure — kills credibility with "
            "the maker audience that amplifies.",
        ),
        "linkedin": (
            "Hobbyist tone on a professional platform — facilities / property-tech "
            "audience deprioritizes.",
            "Specific consumer product recommendations — reads as paid promotion "
            "without disclosure.",
            "Generic 'smart home is the future' content — algorithm and "
            "audience both saturated.",
        ),
        "reddit": (
            "Self-promo in r/homeassistant or r/smarthome without 10:1 community "
            "contribution first — instant ban + handle flagged.",
            "Title-only posts with vague claims — auto-removed in quality subs.",
            "Repeating consensus (just use Home Assistant) without your own "
            "build details — won't get upvoted.",
        ),
        "substack": (
            "Generic smart-home essays without specific configs, logs, or BOMs — "
            "paid subscribers churn within 3 issues.",
            "Listicles ('5 automations I love') without YAML / config code — "
            "audience can get them from r/homeassistant for free.",
            "No 'where this broke' content — without honest failure logs, "
            "retention dies fast.",
        ),
    },

    format_adaptations={
        ("long_video", "short_video"): (
            "Find the single most surprising moment from the build (failure log, "
            "uptime jump, demo of the fallback). Put it in second 1. 30-60s, "
            "one idea, one demo, one CTA."
        ),
        ("long_video", "thread"): (
            "Restate the build's central claim. Build 7-10 tweets: claim -> "
            "3 evidence tweets (with logs / configs) -> counterargument addressed "
            "-> conclusion. Video link goes LAST."
        ),
        ("long_video", "post"): (
            "Strip maker slang. Add a facilities / property-tech framing. Lead "
            "with the implication for commercial building automation. 1000-1400 "
            "chars."
        ),
        ("thread", "longform_text"): (
            "Each tweet becomes a paragraph with the full YAML / config. Add a "
            "'how to reproduce' section. Add a 'limitations' section — this "
            "audience demands it."
        ),
        ("thread", "post"): (
            "Strip jargon (zigbee2mqtt, hass, MQTT). Add ONE paragraph of "
            "operational-tech framing. End with a question for facilities or "
            "OT leaders. 1200-1500 chars."
        ),
        ("thread", "short_video"): (
            "Take the single most counterintuitive log line or demo moment. "
            "Open the video with it on screen. Use the rest of the thread as "
            "the script."
        ),
        ("longform_text", "thread"): (
            "Extract every config block that fits in 280 chars into its own "
            "tweet. Lead with the most surprising failure or fix. Save the "
            "synthesis for the LAST tweet — drives saves."
        ),
        ("longform_text", "long_video"): (
            "Use the essay as the script. Add live config / dashboard "
            "screenshots for the strongest 2-3 sections. Speed-read background; "
            "slow down on logs."
        ),
        ("discussion", "thread"): (
            "Your top-upvoted reply is the thread thesis. Tag the OP and source "
            "thread; this earns credibility and avoids content theft."
        ),
        ("discussion", "longform_text"): (
            "The original Reddit post is your intro. Your accumulated replies "
            "become the body. Add a 'where I might be wrong' section that "
            "Reddit threads usually lack."
        ),
    },

    hot_topics=(
        "Matter 1.4+ device interoperability — what actually works cross-vendor",
        "Thread border-router redundancy patterns post-Apple TV 4K updates",
        "Local-LLM-driven smart-home automations — when they actually beat "
        "static automations",
        "Energy-monitoring + dynamic tariff automations under variable rates",
        "Z-Wave 800 vs Zigbee 3.0 mesh resilience — the real-house data",
        "Home-Assistant + ESPHome offline-first architectures",
        "Cloud-to-local migration playbooks (Ring, Nest, ecobee) after "
        "vendor policy changes",
    ),

    dead_topics=(
        "Generic 'best smart home device 2026' listicles — saturated, "
        "AI-spam infested",
        "Single-product Alexa / Google demos without local control — audience "
        "saturated, low signal",
        "Basic 'what is a smart plug' content — content saturation index near 100%",
        "Generic affiliate-review unboxings — well-funded grifters own this; "
        "competing is brand-suicide",
        "Aesthetic 'whole-home renovation' tours without config / logs — "
        "saturated on Instagram-adjacent content",
        "'I yelled at my speaker and it worked' anecdotes — saturated, "
        "low engagement now",
    ),

    emerging_topics=(
        "Matter Energy / Matter Cast standards rollout and where they fall short",
        "Local AI inference on edge devices (Coral, Pi 5, NUC) for "
        "vision-based automations",
        "Smart-meter integrations under dynamic-tariff markets",
        "OT security playbooks for home networks post-recent CVEs in "
        "popular hubs",
        "Home Assistant supervised + container migrations after upstream "
        "deprecations",
        "Open-source video doorbell / camera stacks (Frigate + ESPHome) "
        "vs Ring / Nest",
    ),

    edge_audit_questions=(
        "Can a maker identify your work from 3 random posts without your "
        "handle showing?",
        "Do you have a signature framework, naming convention, or wiring "
        "pattern you reuse?",
        "Can your most loyal viewer reproduce your build from your posts "
        "alone?",
        "Have you publicly admitted a build / protocol choice was wrong in "
        "the last 12 months?",
        "Do you cover ONE corner (Z-Wave, Matter, energy, security), not "
        "'smart home' broadly?",
        "Is your vocabulary distinct from the consensus (you avoid: "
        "'futureproof', 'seamless', 'next-gen')?",
        "Do at least 30% of your posts include BOMs, YAML, or wiring diagrams?",
        "Can you produce a config-walkthrough post in under 2 hours from "
        "first draft to publish?",
        "Have you said something unpopular about a popular smart-home product "
        "or YouTuber in the last 90 days, with evidence?",
        "Are at least 3 of your top-10 posts about the same sub-niche?",
        "Do you have a pinned post explaining your architecture choices and "
        "the trade-offs?",
        "Have you turned down an affiliate / sponsorship offer in the last "
        "12 months on principle?",
        "Do you re-engage with substantive replies within 24h of posting?",
        "Have you documented at least one build that did NOT work, with logs "
        "and root cause?",
        "Do you publish on a fixed cadence (weekly Substack, daily Twitter, "
        "etc.)?",
        "Is your bio specific (mentions a protocol / role / approach), not "
        "'home automation enthusiast'?",
        "Do you have a written 'what would change my mind' for your "
        "architecture choices?",
        "Can you name 3 specific people whose work has changed your mind "
        "this year?",
        "Have you been quoted or cited by another non-aligned creator in the "
        "last 90 days?",
        "Do you keep a public 'errata' page or update log on long-term builds?",
    ),

    failure_modes=(
        "Smart-home standards move fast. Anything spec-related in this pack "
        "assumes Matter 1.4 / Thread 1.4 / current Z-Wave PHY. Re-run the "
        "tool quarterly or buy the $49 refresh after any major standard "
        "revision.",
        "Vendor policy can break entire build patterns overnight (Ring, Nest, "
        "and ecobee have all done this). The pack assumes you architect for "
        "local control; if you rely on cloud, several opportunities will be "
        "fragile.",
        "LinkedIn arbitrage requires a non-anon professional brand — ideally "
        "with facilities, networking, or OT credentials. If your handle is "
        "anonymous, the LinkedIn opportunities will underdeliver.",
        "Substack arbitrage rewards depth (BOMs, YAML, logs). If you cannot "
        "write 1500+ words with reproducible configs, focus on Reddit and "
        "Twitter where shorter formats forgive less depth.",
        "Format-adaptation difficulty is REAL effort. A YAML-heavy thread "
        "may take 4-6 hours to convert into a clean YouTube walkthrough.",
        "This pack assumes you have an existing maker audience or technical "
        "comfort. If you are at zero, the arbitrage analysis matters less "
        "than just shipping reproducible builds — fix the volume problem "
        "first.",
    ),

    deep_dive_template_by_target={
        "twitter": {
            "structure": (
                "Tweet 1: Counterintuitive log line or build choice.",
                "Tweet 2-3: 2-3 evidence tweets with config / log screenshots.",
                "Tweet 4: Address the standard objection ('but X works fine for me').",
                "Tweet 5: One specific chart or dashboard screenshot.",
                "Tweet 6: 'What would change my mind' — earns trust.",
                "Tweet 7: Conclusion + a question for makers / facilities pros.",
            ),
            "cta": "Quote-RT the underlying spec / docs; never end-thread with "
                   "a bare affiliate link.",
            "posting_time_utc": "Tue/Wed/Thu 13:00-15:00 UTC",
            "estimated_length": "7-10 tweet thread; ~1800 chars total",
        },
        "linkedin": {
            "structure": (
                "Line 1: A specific uptime / cost / risk number.",
                "Para 1: Restate with context (recent standard / vendor change).",
                "Para 2: The mechanism / framework — accessible to non-makers.",
                "Para 3: Specific implication for facilities or property-tech.",
                "Para 4: A 1-sentence question for facilities / OT leaders.",
            ),
            "cta": "End with a question targeting facilities, OT security, or "
                   "property-tech leaders — never general consumers.",
            "posting_time_utc": "Tue/Wed 09:00 + 17:00 UTC",
            "estimated_length": "1000-1400 chars",
        },
        "tiktok": {
            "structure": (
                "0-3s: The single counterintuitive demo moment on screen.",
                "3-15s: State the claim verbally + show the config or dashboard.",
                "15-45s: The proof point — one specific log or uptime number.",
                "45-60s: The implication + a stitch-friendly CTA.",
            ),
            "cta": "'Stitch with your protocol mix' OR 'Comment your problem "
                   "and I'll show the YAML fix'",
            "posting_time_utc": "Daily 18:00-21:00 local audience time",
            "estimated_length": "30-60 seconds, vertical 9:16",
        },
        "substack": {
            "structure": (
                "Hook (1 paragraph): the surprising failure or fix.",
                "Body (5-8 sections): claim + config + failure mode per section.",
                "Reproducibility appendix (BOM, YAML, wiring) — non-negotiable.",
                "Limitations + 'what would change my mind'.",
                "Conclusion + subscribe CTA.",
            ),
            "cta": "Subscribe CTA at top AND bottom; share button after the "
                   "strongest config or chart.",
            "posting_time_utc": "Sunday 14:00 UTC",
            "estimated_length": "1500-2500 words; longer if config exhibit warrants",
        },
        "youtube": {
            "structure": (
                "0-10s: The hook + the specific build outcome.",
                "10-60s: Context + BOM on screen.",
                "1-5min: Walk through the build step-by-step.",
                "5-8min: The take-home — reproducible, with caveats.",
                "Last 30s: CTA + tease of next video.",
            ),
            "cta": "Pinned comment with the GitHub / config link + 'what I "
                   "would change' notes.",
            "posting_time_utc": "Thursday 19:00 UTC",
            "estimated_length": "8-15 minute longform",
        },
        "reddit": {
            "structure": (
                "Title: A specific, falsifiable claim — not clickbait.",
                "TL;DR (3 lines max).",
                "Full build / analysis with configs and citations.",
                "Sources section (docs, spec links, prior threads).",
                "'Where I might be wrong' section.",
                "Genuine question to the community at the end.",
            ),
            "cta": "Respond to every top-level comment within 12h.",
            "posting_time_utc": "Sunday/Monday 14:00 UTC",
            "estimated_length": "800-2000 words; depth matters more than length",
        },
    },
)
