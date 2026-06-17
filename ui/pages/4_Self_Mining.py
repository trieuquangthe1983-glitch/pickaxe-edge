"""Self-Mining console — at /Self_Mining on the deployed app.

The operator's cockpit for becoming customer #0: launch a campaign on a real
gap, get the daily brief, log what was posted + the outcomes, and read the
learner's optimize recommendations. This is the contrarian core: use the tool
on yourself before selling it.
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from core.arbitrage_engine import find_opportunities
from core.campaign import build_campaign, render_campaign_markdown
from core import campaign_store as cs
from core.learner import evaluate, render_learning_markdown
import json

from core.publisher import briefs_for_date
from core.x_writer import compose_for_platform, compose_x_thread
from data.sources import get_signals

from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.ai_engineering_pack import AI_ENGINEERING_CONTENT
from data.indie_saas_pack import INDIE_SAAS_CONTENT
from data.longevity_pack import LONGEVITY_CONTENT
from data.personal_finance_pack import PERSONAL_FINANCE_CONTENT
from data.home_automation_pack import HOME_AUTOMATION_CONTENT

PACKS = {
    "crypto_trading":   CRYPTO_TRADING_CONTENT,
    "ai_engineering":   AI_ENGINEERING_CONTENT,
    "indie_saas":       INDIE_SAAS_CONTENT,
    "longevity":        LONGEVITY_CONTENT,
    "personal_finance": PERSONAL_FINANCE_CONTENT,
    "home_automation":  HOME_AUTOMATION_CONTENT,
}

st.set_page_config(page_title="Self-Mining - PICKAXE-EDGE", layout="wide")
st.title("Self-Mining console")
st.caption(
    "Become customer #0. Pick ONE real gap, dig it for 90 days, prove the thesis, "
    "build distribution. The tool, pointed at yourself."
)

with st.sidebar:
    st.header("Campaign")
    niche = st.selectbox("Niche", list(PACKS.keys()))
    start = st.date_input("Start date", value=date.today())

    with st.expander("Gap selection thresholds", expanded=False):
        min_demand = st.slider("Min demand at source", 0.0, 1.0, 0.6, 0.05,
                               help="Reject marginal signals below this engagement.")
        max_difficulty = st.slider("Max format difficulty", 0.0, 1.0, 0.55, 0.05,
                                   help="Reject gaps that are too hard to reformat alone.")
        min_audience_fit = st.slider("Min audience coherence", 0.0, 1.0, 0.45, 0.05,
                                     help="Reject up-register mismatches (e.g. TikTok->LinkedIn) "
                                          "where the target audience won't value the content.")
        upshift_penalty = st.slider("Up-register penalty", 0.5, 4.0, 2.0, 0.5,
                                    help="How hard to punish moving shallow content to a "
                                         "more sophisticated audience.")

    if st.button("Build / load campaign", type="primary"):
        st.session_state.pop("campaign", None)

# Build campaign (cached in session, keyed on niche + thresholds)
_key = (niche, start, min_demand, max_difficulty, min_audience_fit, upshift_penalty)
if "campaign" not in st.session_state or st.session_state.get("campaign_key") != _key:
    opps = find_opportunities(get_signals(niche), niche=niche, max_results=30)
    camp = build_campaign(
        PACKS[niche], opps, today=start,
        min_demand=min_demand, max_difficulty=max_difficulty,
        min_audience_fit=min_audience_fit, upshift_penalty=upshift_penalty,
    )
    st.session_state["campaign"] = camp
    st.session_state["campaign_niche"] = niche
    st.session_state["campaign_key"] = _key

campaign = st.session_state.get("campaign")
if campaign is None:
    st.warning(
        "No executable gap found for this niche at the current thresholds "
        "(demand >= 0.6, difficulty <= 0.55). This is a feature: don't dig a trap. "
        "Try another niche or refresh the data."
    )
    st.stop()

# Persist campaign so the daily script + dashboard share state
cs.save_campaign(
    campaign_id=campaign.campaign_id, niche=campaign.niche, title=campaign.title,
    created_on=campaign.created_on.isoformat(),
    primary_topic=campaign.primary_gap.topic,
    target_platform=campaign.primary_gap.target_platform,
    horizon_days=campaign.horizon_days, goal_posts=campaign.goal_posts,
)

tab_plan, tab_brief, tab_log, tab_learn = st.tabs([
    "1. The bet & roadmap", "2. Today's brief", "3. Log outcomes", "4. Learning loop",
])

# ---------------- TAB 1: PLAN ----------------
with tab_plan:
    today = st.date_input("View roadmap as of", value=start, key="plan_today")
    st.markdown(render_campaign_markdown(campaign, today=today))

# ---------------- TAB 2: BRIEF ----------------
with tab_brief:
    brief_date = st.date_input("Brief for date", value=start, key="brief_date")
    drafts = briefs_for_date(campaign, brief_date)
    if not drafts:
        st.info("Rest / plan day — no post scheduled. Review last week's learner report.")
    else:
        st.success(f"{len(drafts)} post(s) scheduled for {brief_date.isoformat()}.")
        niche_content = PACKS.get(campaign.niche)
        for i, d in enumerate(drafts):
            with st.expander(f"{d.target_platform.upper()} · {d.topic}", expanded=True):
                st.markdown("**Brief (outline)**")
                st.code(d.to_text(), language="text")

                # Ready-to-paste post in the draft's NATIVE platform format.
                native = compose_for_platform(d, niche_content, d.target_platform)
                st.markdown(f"**Ready-to-paste {d.target_platform} post**")
                st.code(native.to_paste_text(), language="text")
                st.download_button(
                    f"Download {d.target_platform} post (.txt)",
                    native.to_paste_text(),
                    file_name=f"{d.target_platform}-{d.date_iso}-{i}.txt",
                    mime="text/plain",
                    key=f"dl_native_{i}",
                )

                # Always offer an X thread version (X is the primary account) +
                # JSON for the post_to_x.py auto-poster.
                xpost = compose_x_thread(d, niche_content)
                if d.target_platform != "twitter":
                    st.markdown("**Also as an X thread**")
                    st.code(xpost.to_paste_text(), language="text")
                if xpost.fill_slots():
                    st.caption(
                        f"Complete the [fill: ...] slot(s) in tweet(s) "
                        f"{', '.join(map(str, xpost.fill_slots()))} with real data "
                        f"before posting — never invent numbers."
                    )
                cdl1, cdl2 = st.columns(2)
                cdl1.download_button(
                    "Download X thread (.txt)",
                    xpost.to_paste_text(),
                    file_name=f"x-thread-{d.date_iso}-{i}.txt",
                    mime="text/plain",
                    key=f"dl_x_{i}",
                )
                cdl2.download_button(
                    "Download X thread (.json for post_to_x.py)",
                    json.dumps(xpost.to_post_to_x_json(), ensure_ascii=False, indent=2),
                    file_name=f"x-thread-{d.date_iso}-{i}.json",
                    mime="application/json",
                    key=f"dl_xjson_{i}",
                )

                if st.button(f"Log as planned (#{i})", key=f"plan_{i}"):
                    iid = cs.add_content_item(
                        campaign_id=campaign.campaign_id, date_iso=d.date_iso,
                        target_platform=d.target_platform, source_platform=d.source_platform,
                        topic=d.topic, target_format=d.target_format, hook=d.hook,
                        status="planned",
                    )
                    st.success(f"Logged as content item #{iid}.")

# ---------------- TAB 3: LOG OUTCOMES ----------------
with tab_log:
    st.subheader("Items in this campaign")
    items = cs.list_items(campaign.campaign_id)
    if not items:
        st.info("No items logged yet. Use Tab 2 to log today's brief, or run "
                "`python scripts/daily_dig.py` to auto-log.")
    else:
        df = pd.DataFrame([{
            "id": it.item_id, "date": it.date_iso, "platform": it.target_platform,
            "topic": it.topic, "format": it.target_format, "status": it.status,
            "url": it.url or "",
        } for it in items])
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown("### Record an outcome")
        item_ids = [it.item_id for it in items]
        sel = st.selectbox("Item id", item_ids)
        c1, c2, c3, c4, c5 = st.columns(5)
        impressions = c1.number_input("Impressions", 0, 10_000_000, 0, step=100)
        likes = c2.number_input("Likes", 0, 1_000_000, 0)
        comments = c3.number_input("Comments", 0, 1_000_000, 0)
        shares = c4.number_input("Shares", 0, 1_000_000, 0)
        followers = c5.number_input("Followers Δ", -100_000, 100_000, 0)
        colA, colB = st.columns(2)
        if colA.button("Save outcome", type="primary"):
            cs.record_outcome(
                int(sel), impressions=int(impressions), likes=int(likes),
                comments=int(comments), shares=int(shares),
                followers_delta=int(followers),
            )
            cs.mark_item_status(int(sel), "posted")
            st.success(f"Outcome recorded for item #{sel} (marked posted).")
        if colB.button("Mark posted (no metrics yet)"):
            cs.mark_item_status(int(sel), "posted")
            st.success(f"Item #{sel} marked posted.")

# ---------------- TAB 4: LEARNING ----------------
with tab_learn:
    st.subheader("Track → aggregate → evaluate → optimize")
    rows = cs.items_with_outcomes(campaign.campaign_id)
    phase = campaign.current_phase(st.session_state.get("plan_today", start))
    report = evaluate(rows, campaign_id=campaign.campaign_id, phase_name=phase.name)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Posts logged", report.n_posted)
    m2.metric("With outcomes", report.n_with_outcomes)
    m3.metric("Baseline eng/1k", report.baseline_engagement_rate)
    m4.metric("Followers Δ", f"{report.total_followers_delta:+d}")

    if not report.has_signal:
        st.info("Need at least 3 posts with outcome data before the learner can "
                "find a signal. Keep shipping + logging.")
    st.markdown("#### Recommendations")
    for r in report.recommendations:
        st.markdown(f"- {r}")

    if report.by_platform:
        st.markdown("#### By platform")
        st.dataframe(pd.DataFrame([{
            "platform": s.key, "posts": s.n_posts, "eng/1k": s.avg_engagement_rate,
            "followers": s.total_followers_delta, "verdict": s.verdict,
        } for s in report.by_platform]), use_container_width=True, hide_index=True)
    if report.by_format:
        st.markdown("#### By format")
        st.dataframe(pd.DataFrame([{
            "format": s.key, "posts": s.n_posts, "eng/1k": s.avg_engagement_rate,
            "verdict": s.verdict,
        } for s in report.by_format]), use_container_width=True, hide_index=True)

    st.download_button(
        "Download learning report (Markdown)",
        render_learning_markdown(report),
        file_name=f"learning-{campaign.campaign_id}.md",
        mime="text/markdown",
    )
