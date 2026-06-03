"""Buy page — at /Buy on the deployed app.

Two PayPal-free purchase paths per pack:
  - "Buy with card" -> Lemon Squeezy checkout (international, automated).
  - "Pay by bank (VN)" -> VietQR to your VPBank account (0% fee, manual token).

All sensitive config (LS checkout URLs, VPBank account) comes from env/secrets,
never from the repo. If unset, the page degrades gracefully with instructions.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from core.storefront import (
    DEFAULT_USD_VND_RATE,
    REFRESH_PRICE_USD,
    build_offers,
)
from data.ai_engineering_pack import AI_ENGINEERING_CONTENT
from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.home_automation_pack import HOME_AUTOMATION_CONTENT
from data.indie_saas_pack import INDIE_SAAS_CONTENT
from data.longevity_pack import LONGEVITY_CONTENT
from data.personal_finance_pack import PERSONAL_FINANCE_CONTENT

CONTENT = {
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


def _checkout_map() -> dict[str, str]:
    """LS_CHECKOUT_JSON = {"crypto_trading":"https://store.lemonsqueezy.com/buy/..."}"""
    raw = _cfg("LS_CHECKOUT_JSON")
    if not raw:
        return {}
    try:
        d = json.loads(raw)
        return {str(k): str(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except Exception:
        return {}


st.set_page_config(page_title="Buy - PICKAXE-EDGE", layout="wide")
st.title("PICKAXE-EDGE — Vertical Packs")
st.caption(
    "Where your audience already loves a topic on one platform but nobody's "
    "publishing it on another. Each pack: 20 ranked cross-platform arbitrage "
    "opportunities + a 30-day calendar + platform-specific hooks. Instant download."
)

rate = int(_cfg("USD_VND_RATE", str(DEFAULT_USD_VND_RATE)) or DEFAULT_USD_VND_RATE)
vpbank_account = _cfg("VPBANK_ACCOUNT")
vpbank_name = _cfg("VPBANK_NAME")
vpbank_bank = _cfg("VPBANK_BANK", "VPB")
checkout_map = _checkout_map()

offers = build_offers(
    titles={n: c.title for n, c in CONTENT.items()},
    checkout_map=checkout_map,
    rate=rate,
    vpbank_bank=vpbank_bank,
    vpbank_account=vpbank_account,
    vpbank_name=vpbank_name,
)

# Config banner for the operator (only shown if something's missing)
if not checkout_map and not vpbank_account:
    st.warning(
        "Storefront not configured yet. Set `LS_CHECKOUT_JSON` (card) and/or "
        "`VPBANK_ACCOUNT` + `VPBANK_NAME` (bank transfer) in secrets. "
        "See docs/PAYMENTS_VN.md.",
        icon=":material/info:",
    )

cols = st.columns(3)
for i, offer in enumerate(offers):
    content = CONTENT[offer.niche]
    with cols[i % 3]:
        with st.container(border=True):
            st.subheader(offer.title)
            st.caption(content.subtitle)
            st.markdown(f"### ${offer.price_usd}  ·  {offer.price_vnd:,} đ")

            # Card (Lemon Squeezy)
            if offer.checkout_url:
                st.link_button("Buy with card", offer.checkout_url,
                               type="primary", use_container_width=True)
            else:
                st.button("Buy with card (soon)", disabled=True,
                          use_container_width=True, key=f"cc_{offer.niche}")

            # Crypto (USDT) — KYC-free, works for international buyers
            st.page_link("pages/6_Pay_with_Crypto.py",
                         label="Pay with USDT (crypto)",
                         icon=":material/currency_bitcoin:")

            # Bank transfer (VietQR)
            if offer.vietqr_url:
                with st.expander("Pay by bank transfer (VN, 0% fee)"):
                    st.image(offer.vietqr_url, width=220,
                             caption=f"Scan to pay {offer.price_vnd:,} đ")
                    st.markdown(
                        f"- **Bank:** {vpbank_bank}\n"
                        f"- **Account:** `{vpbank_account}`\n"
                        f"- **Name:** {vpbank_name}\n"
                        f"- **Amount:** {offer.price_vnd:,} đ\n"
                        f"- **Memo:** `{offer.memo}`"
                    )
                    st.info(
                        "After transferring, send your **email + screenshot** to the "
                        "seller. Your token + download link arrive within a few hours.",
                        icon=":material/mail:",
                    )

st.divider()
st.subheader(f"Already a customer? Refresh any pack — ${REFRESH_PRICE_USD}")
st.caption(
    "Re-generate your pack with a fresh 90-day arbitrage snapshot. "
    "Enter your token at the Pack Refresh page."
)
refresh_url = _cfg("LS_REFRESH_CHECKOUT")
c1, c2 = st.columns(2)
if refresh_url:
    c1.link_button(f"Buy refresh — ${REFRESH_PRICE_USD}", refresh_url, type="primary")
c2.page_link("pages/2_Pack_Refresh.py", label="Go to Pack Refresh", icon=":material/refresh:")

st.divider()
st.caption(
    "Honest note: 3 of 6 platforms (X, LinkedIn, TikTok) currently use seeded "
    "estimates; Reddit, Substack, YouTube and Hacker News are live. Every "
    "opportunity shows its source + a 'Fit' rating so you can judge it yourself."
)
