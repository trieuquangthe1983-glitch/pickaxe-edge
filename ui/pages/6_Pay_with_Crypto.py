"""Pay with Crypto (USDT) — at /Pay_with_Crypto.

Buyer: send USDT to the wallet, then paste the tx hash + email + which pack.
We verify on-chain (BscScan / Polygonscan) and issue the token immediately.
KYC-free; the right rail for a VN crypto seller + crypto-native buyers.

Config (env / secrets):
  CRYPTO_RECEIVING_ADDRESS  your wallet (the one buyers send USDT to)
  CRYPTO_CHAIN              bsc | polygon | ethereum   (default: bsc)
  EXPLORER_API_KEY         free BscScan/Polygonscan API key
  CRYPTO_MIN_CONFIRMATIONS default 6
  PACK_REFRESH_SECRET      same value as everywhere else
  PICKAXE_DB_PATH          where used_payments lives (persistent disk!)
"""

from __future__ import annotations

import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from core.crypto_payment import CHAINS, handle_crypto_payment, price_for
from core.storefront import PACK_PRICE_USD, usd_to_vnd
from core.trend_store import is_payment_used, mark_payment_used


def _cfg(key: str, default: str = "") -> str:
    val = os.environ.get(key, "")
    if not val:
        try:
            val = st.secrets.get(key, "")
        except Exception:
            val = ""
    return val or default


def _fetch(url: str) -> dict:
    import json
    req = urllib.request.Request(url, headers={"User-Agent": "pickaxe-edge/0.1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


st.set_page_config(page_title="Pay with Crypto - PICKAXE-EDGE", layout="centered")
st.title("Pay with Crypto (USDT)")

addr = _cfg("CRYPTO_RECEIVING_ADDRESS")
chain = _cfg("CRYPTO_CHAIN", "bsc").lower()
api_key = _cfg("EXPLORER_API_KEY")
secret = _cfg("PACK_REFRESH_SECRET")
min_conf = int(_cfg("CRYPTO_MIN_CONFIRMATIONS", "6") or "6")

if not addr or not secret:
    st.error(
        "Crypto payment not configured. The seller must set "
        "`CRYPTO_RECEIVING_ADDRESS` and `PACK_REFRESH_SECRET` in secrets."
    )
    st.stop()
if chain not in CHAINS:
    st.error(f"Unsupported CRYPTO_CHAIN '{chain}'. Use one of: {', '.join(CHAINS)}.")
    st.stop()

st.markdown(
    f"Pay in **USDT on {chain.upper()}**, then paste your transaction hash below "
    "to unlock your pack instantly. No card, no account."
)

# Step 1 — show payment instructions
st.subheader("1. Send USDT")
niche = st.selectbox("Which pack?", list(PACK_PRICE_USD.keys()))
price = price_for(niche)
st.markdown(
    f"- **Amount:** `{price}` USDT  (~{usd_to_vnd(price):,} đ)\n"
    f"- **Network:** {chain.upper()} (USDT token: `{CHAINS[chain]['usdt']}`)\n"
    f"- **Send to:**"
)
st.code(addr, language="text")
st.caption(
    "Send the EXACT amount from any wallet/exchange withdrawal. Make sure you "
    f"pick the {chain.upper()} network or funds may be lost."
)

# Step 2 — verify
st.subheader("2. Unlock your pack")
with st.form("verify_crypto"):
    tx_hash = st.text_input("Transaction hash (0x...)")
    email = st.text_input("Your email (token will be sent here)")
    submitted = st.form_submit_button("Verify payment & get token", type="primary")

if submitted:
    if not tx_hash or not email:
        st.warning("Enter both the transaction hash and your email.")
        st.stop()
    with st.spinner("Verifying on-chain (a few seconds)..."):
        result = handle_crypto_payment(
            tx_hash=tx_hash, email=email, niche=niche, chain=chain,
            receiving_address=addr, api_key=api_key, pack_secret=secret,
            is_used=lambda tx: is_payment_used(tx),
            mark_used=lambda tx, e, n: mark_payment_used(tx, e, n),
            fetch=_fetch, min_confirmations=min_conf,
            app_url=_cfg("APP_URL", ""),
        )
    if result.ok:
        st.success(f"Payment verified! {result.reason}")
        st.markdown("**Your refresh token** (save it — also emailed if email is configured):")
        st.code(result.token, language="text")
        st.page_link("pages/2_Pack_Refresh.py",
                     label="Go to Pack Refresh to download your pack",
                     icon=":material/download:")
    else:
        st.error(f"Could not verify: {result.reason}")
        st.caption(
            "Common causes: wrong network selected, fewer than the required "
            "confirmations yet (wait a minute and retry), or the amount was "
            "below the pack price."
        )

st.divider()
st.caption(
    "Prefer card or bank transfer? Vietnamese buyers can use VietQR on the Buy "
    "page. International card checkout is unavailable for this VN-based seller — "
    "crypto is the cleanest cross-border rail."
)
st.page_link("pages/5_Buy.py", label="Back to storefront", icon=":material/storefront:")
