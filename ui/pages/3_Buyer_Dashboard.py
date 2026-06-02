"""Buyer Dashboard page — at /Buyer_Dashboard on the deployed Streamlit app.

Buyers paste one or more refresh tokens, see all their entitlements at a
glance, regenerate any pack with fresh data, and see clearly which packs
they don't own yet (with buy links).

Honest scope: this is a STATELESS dashboard. We do not store purchase or
refresh history — that would require a database, and Streamlit Cloud's
ephemeral storage means files don't persist between app restarts. Refresh
history within ONE session is tracked in st.session_state.

For a full persistent dashboard (history across sessions, total downloads
metric, expiry warnings via email), migrate to a backend with a real DB
(Turso, Neon, Supabase). Listed in NEXT_STEPS as future work.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from core.refresh_token import TokenPayload, verify_token
from core.storefront import load_checkout_config, resolve_checkout
from core.trend_store import list_entitlements_for_email, upsert_entitlement
from core.vertical_pack import build_pack, render_pack_markdown
from data.ai_engineering_pack import AI_ENGINEERING_CONTENT
from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.indie_saas_pack import INDIE_SAAS_CONTENT
from data.longevity_pack import LONGEVITY_CONTENT
from data.personal_finance_pack import PERSONAL_FINANCE_CONTENT
from data.home_automation_pack import HOME_AUTOMATION_CONTENT
from data.sources import get_signals


PACKS = {
    "crypto_trading":   CRYPTO_TRADING_CONTENT,
    "ai_engineering":   AI_ENGINEERING_CONTENT,
    "indie_saas":       INDIE_SAAS_CONTENT,
    "longevity":        LONGEVITY_CONTENT,
    "personal_finance": PERSONAL_FINANCE_CONTENT,
    "home_automation":  HOME_AUTOMATION_CONTENT,
}

def _cfg(key: str, default: str = "") -> str:
    val = os.environ.get(key, "")
    if not val:
        try:
            val = st.secrets.get(key, "")
        except Exception:
            val = ""
    return val or default


def _resolve_secret() -> str:
    return _cfg("PACK_REFRESH_SECRET")


# Resolve checkout links once: Lemon Squeezy if configured, else fall back to
# the internal /Buy page (which also offers VietQR bank transfer for VN buyers).
CHECKOUT_MAP, REFRESH_CHECKOUT = load_checkout_config(_cfg)


def _buy_button(label: str, niche: str, key: str) -> None:
    """Link to the per-niche Lemon Squeezy checkout, else the internal Buy page."""
    url = resolve_checkout(niche, CHECKOUT_MAP)
    if url:
        st.link_button(label, url, use_container_width=True)
    else:
        st.page_link("pages/5_Buy.py", label=label, icon=":material/shopping_cart:")


def _verify_many(tokens: list[str], secret: str) -> tuple[list[TokenPayload], list[str]]:
    """Return (valid_payloads, error_messages)."""
    valid: list[TokenPayload] = []
    errors: list[str] = []
    for raw in tokens:
        raw = raw.strip()
        if not raw:
            continue
        p = verify_token(raw, secret)
        if p is None:
            errors.append(f"`{raw[:24]}...` invalid or expired")
        else:
            valid.append(p)
    return valid, errors


def _human_remaining(seconds: int) -> str:
    if seconds < 0:
        return "expired"
    days = seconds // 86400
    if days > 1:
        return f"{days} days"
    hours = seconds // 3600
    return f"{hours} hours"


st.set_page_config(page_title="Buyer Dashboard - PICKAXE-EDGE", layout="wide")
st.title("Buyer Dashboard")
st.caption(
    "View all your purchased packs at a glance. Paste one token per line for each pack "
    "you own. Tokens were emailed to you after purchase."
)

secret = _resolve_secret()
if not secret:
    st.error(
        "This dashboard is not configured. The site owner needs to set "
        "`PACK_REFRESH_SECRET`. If you're a buyer, contact the seller."
    )
    st.stop()

# Init session-state refresh log
if "refresh_log" not in st.session_state:
    st.session_state.refresh_log = []  # list of (timestamp_iso, niche, words)

token_text = st.text_area(
    "Your refresh tokens (one per line)",
    height=130,
    help="Paste all tokens you've received. Each token unlocks one niche. Stored only in this browser session.",
)

if not token_text.strip():
    st.info("Paste at least one token above to see your dashboard.")

    # Returning-buyer shortcut: enter your email to see entitlements you've
    # previously verified on this server (no token re-paste needed for read-only
    # view). Re-paste tokens to regenerate fresh packs.
    st.markdown("---")
    st.subheader("Returning buyer? Look up your entitlements by email")
    lookup_email = st.text_input(
        "Email used at purchase",
        help="If you previously checked 'Remember my entitlements' here, "
             "we'll show you what we have on file (read-only).",
    )
    if lookup_email:
        rows = list_entitlements_for_email(lookup_email.strip().lower())
        if rows:
            st.success(f"Found {len(rows)} entitlement(s) on file.")
            now_ts = int(datetime.now(timezone.utc).timestamp())
            for r in rows:
                niche_label = PACKS[r.niche].title if r.niche in PACKS else r.niche
                remaining = _human_remaining(r.expires_at - now_ts)
                st.write(f"- **{niche_label}** ({r.niche}) - {remaining} remaining")
            st.caption(
                "To regenerate a fresh pack, paste your token above. "
                "We never store the token itself, only a hash."
            )
        else:
            st.info("No entitlements found for that email on this server.")

    st.markdown("---")
    st.subheader("Not a customer yet?")
    cols = st.columns(len(PACKS))
    for col, (niche, content) in zip(cols, PACKS.items()):
        with col:
            st.markdown(f"**{content.title}**")
            st.caption(content.subtitle[:120] + "...")
            _buy_button(f"Buy {niche} ($99)", niche, key=f"buy_new_{niche}")
    st.stop()

tokens = [t for t in token_text.splitlines() if t.strip()]
valid, errors = _verify_many(tokens, secret)

if errors:
    for e in errors:
        st.warning(e)

if not valid:
    st.error("No valid tokens found. Check your purchase email.")
    st.stop()

# Persist verified entitlements so the buyer doesn't need to re-paste tokens
# on every visit. Token hash is stored; raw token is not.
remember = st.checkbox(
    "Remember my entitlements on this server",
    value=True,
    help=(
        "Stores a SHA-256 hash of each token + email + expiry. The token itself "
        "is never written to disk. Uncheck for ephemeral viewing on a shared "
        "machine."
    ),
)
if remember:
    for raw_tok, payload in zip(tokens, valid):
        try:
            upsert_entitlement(
                raw_tok,
                email=payload.email,
                niche=payload.niche,
                issued_at=payload.issued_at,
                expires_at=payload.expires_at,
            )
        except Exception:
            # Persistence failure shouldn't block the dashboard.
            pass

now_ts = int(datetime.now(timezone.utc).timestamp())

st.subheader("Your entitlements")
ent_cols = st.columns(min(3, len(valid)))
for i, payload in enumerate(valid):
    with ent_cols[i % len(ent_cols)]:
        content = PACKS.get(payload.niche)
        title = content.title if content else f"Unknown ({payload.niche})"
        remaining = _human_remaining(payload.expires_at - now_ts)
        st.markdown(f"### {title}")
        st.caption(f"Owner: `{payload.email}`")
        m1, m2 = st.columns(2)
        m1.metric("Status", "Active" if remaining != "expired" else "Expired")
        m2.metric("Remaining", remaining)

st.markdown("---")
st.subheader("Generate or regenerate your packs")
for payload in valid:
    content = PACKS.get(payload.niche)
    if content is None:
        st.warning(f"Token valid but niche `{payload.niche}` no longer shipped.")
        continue

    with st.expander(f"{content.title}   ({payload.niche})", expanded=False):
        col_a, col_b = st.columns([3, 1])
        with col_a:
            st.caption(content.subtitle)
        with col_b:
            window = st.slider(
                "Validity window (days)", 7, 90, 30,
                key=f"window_{payload.niche}_{payload.email}",
            )

        if st.button(f"Generate fresh {payload.niche} pack", key=f"gen_{payload.niche}_{payload.email}"):
            with st.spinner("Building pack with current data..."):
                signals = get_signals(payload.niche)
                pack = build_pack(content, signals, validity_days=int(window))
                pack_md = render_pack_markdown(pack)

            wc = len(pack_md.split())
            st.session_state.refresh_log.append((
                datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
                payload.niche,
                wc,
            ))

            c1, c2, c3 = st.columns(3)
            c1.metric("Word count", f"{wc:,}")
            c2.metric("Opportunities", len(pack.arbitrage_opportunities))
            c3.metric("Valid through", pack.valid_through.isoformat())

            st.download_button(
                f"Download {payload.niche} pack",
                pack_md,
                file_name=f"pickaxe-pack-{payload.niche}-{pack.generated_on.isoformat()}.md",
                mime="text/markdown",
                type="primary",
                key=f"dl_{payload.niche}_{payload.email}",
            )

st.markdown("---")

# Show packs the buyer does NOT own — soft upsell
owned_niches = {p.niche for p in valid}
unowned = {n: c for n, c in PACKS.items() if n not in owned_niches}
if unowned:
    st.subheader("Add more packs")
    cols = st.columns(len(unowned))
    for col, (niche, content) in zip(cols, unowned.items()):
        with col:
            st.markdown(f"**{content.title}**")
            st.caption(content.subtitle[:140] + ("..." if len(content.subtitle) > 140 else ""))
            _buy_button(f"Buy {niche} ($99)", niche, key=f"buy_more_{niche}")

st.markdown("---")
st.subheader("Need a refresh?")
st.caption(
    "Your tokens stay valid for the window shown above. After expiry, "
    "buy a $49 refresh to get a new 90-day token with the latest arbitrage snapshot."
)
if REFRESH_CHECKOUT:
    st.link_button("Buy pack refresh ($49)", REFRESH_CHECKOUT)
else:
    st.page_link("pages/5_Buy.py", label="Buy pack refresh ($49)",
                 icon=":material/refresh:")

# Session refresh log
if st.session_state.refresh_log:
    st.markdown("---")
    st.subheader("This session's downloads")
    for ts, niche, wc in reversed(st.session_state.refresh_log[-10:]):
        st.text(f"  {ts}  ·  {niche}  ·  {wc:,} words")
    st.caption("This log is only kept for this browser session.")
