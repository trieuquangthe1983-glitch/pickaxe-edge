"""USDT on-chain payment rail — KYC-free, the right cog for a VN crypto seller.

Western fintech (Lemon Squeezy / Stripe / Paddle) won't onboard Vietnam-based
sellers. But the buyers of a crypto/AI/SaaS content pack are crypto-native, and
the seller is a crypto trader — so accept USDT directly to your own wallet and
off-ramp via P2P to VPBank. No platform KYC gate.

Flow (same pattern as the crypto-reversal-bot license server):
1. Buyer sends USDT to your receiving address (BSC or Polygon).
2. Buyer submits the transaction hash + their email + which pack.
3. We verify ON-CHAIN via a block explorer (BscScan / Polygonscan):
   - the tx is confirmed,
   - it's a USDT transfer TO your address,
   - the amount >= the pack price.
4. We mark the tx hash used (anti-replay) and issue the SAME refresh token as
   every other rail, then email it.

`verify_usdt_payment` is pure (injectable `fetch`) so it's fully testable with
no network. Replay protection is delegated to injected `is_used`/`mark_used`
callables (wired to trend_store).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from core.refresh_token import generate_token
from core.storefront import PACK_PRICE_USD, REFRESH_PRICE_USD
from core.webhook import WebhookResult, EmailSender, _compose_email_body

FetchJson = Callable[[str], dict]

# Per-chain block-explorer API host + the canonical USDT token contract.
# USDT decimals differ by chain, so we read tokenDecimal from each row rather
# than hardcoding — but we keep the contract address to filter by token.
CHAINS: dict[str, dict[str, str]] = {
    "bsc": {
        "api": "https://api.bscscan.com/api",
        "usdt": "0x55d398326f99059ff775485246999027b3197955",  # BSC-USDT (18 dp)
    },
    "polygon": {
        "api": "https://api.polygonscan.com/api",
        "usdt": "0xc2132d05d31c914a87c6611c10748aeb04b58e8f",  # Polygon-USDT (6 dp)
    },
    "ethereum": {
        "api": "https://api.etherscan.io/api",
        "usdt": "0xdac17f958d2ee523a2206206994597c13d831ec7",  # ETH-USDT (6 dp)
    },
}

# Allow tiny shortfalls (rounding / dust) so a buyer who sends 98.99 for a 99
# pack isn't rejected. Keep small to avoid abuse.
AMOUNT_TOLERANCE_USD = 0.5


@dataclass(frozen=True)
class PaymentCheck:
    ok: bool
    reason: str
    amount_usdt: float = 0.0
    confirmations: int = 0


def price_for(niche_or_refresh: str) -> int:
    """Required USD amount for a SKU. 'refresh' -> refresh price; else pack price."""
    if niche_or_refresh == "refresh":
        return REFRESH_PRICE_USD
    return PACK_PRICE_USD.get(niche_or_refresh, 99)


def _explorer_tokentx_url(api: str, address: str, usdt_contract: str, api_key: str) -> str:
    import urllib.parse
    q = urllib.parse.urlencode({
        "module": "account",
        "action": "tokentx",
        "contractaddress": usdt_contract,
        "address": address,
        "page": "1",
        "offset": "100",
        "sort": "desc",
        "apikey": api_key or "",
    })
    return f"{api}?{q}"


def verify_usdt_payment(
    tx_hash: str,
    *,
    chain: str,
    receiving_address: str,
    api_key: str,
    min_amount_usd: float,
    min_confirmations: int = 6,
    usdt_contract: str | None = None,
    fetch: FetchJson,
) -> PaymentCheck:
    """Verify an on-chain USDT transfer to our address. Pure given `fetch`.

    Looks up the receiving address's recent USDT transfers and finds the row
    matching `tx_hash`, then validates recipient, token, confirmations, amount.
    """
    tx_hash = (tx_hash or "").strip().lower()
    if not tx_hash.startswith("0x") or len(tx_hash) < 10:
        return PaymentCheck(False, "invalid tx hash format")
    chain = (chain or "").lower()
    if chain not in CHAINS:
        return PaymentCheck(False, f"unsupported chain: {chain}")
    if not receiving_address:
        return PaymentCheck(False, "receiving address not configured")

    cfg = CHAINS[chain]
    contract = (usdt_contract or cfg["usdt"]).lower()
    recv = receiving_address.lower()
    url = _explorer_tokentx_url(cfg["api"], recv, contract, api_key)

    try:
        data = fetch(url)
    except Exception as e:
        return PaymentCheck(False, f"explorer fetch failed: {e}")

    result = data.get("result")
    if not isinstance(result, list):
        # status "0" with a message (e.g. "No transactions found" / rate limit)
        return PaymentCheck(False, f"explorer error: {data.get('message') or data.get('result')}")

    row = next((r for r in result if str(r.get("hash", "")).lower() == tx_hash), None)
    if row is None:
        return PaymentCheck(
            False,
            "tx not found among recent USDT transfers to the address "
            "(wrong chain/address, not yet indexed, or not a USDT transfer)",
        )

    if str(row.get("to", "")).lower() != recv:
        return PaymentCheck(False, "tx recipient is not the receiving address")
    if str(row.get("contractAddress", "")).lower() != contract:
        return PaymentCheck(False, "tx is not the expected USDT contract")

    try:
        decimals = int(row.get("tokenDecimal", "18"))
        amount = int(row.get("value", "0")) / (10 ** decimals)
        confs = int(row.get("confirmations", "0"))
    except (ValueError, TypeError):
        return PaymentCheck(False, "could not parse tx amount/confirmations")

    if confs < min_confirmations:
        return PaymentCheck(False, f"only {confs} confirmations (<{min_confirmations})",
                            amount_usdt=round(amount, 4), confirmations=confs)
    if amount < min_amount_usd - AMOUNT_TOLERANCE_USD:
        return PaymentCheck(False, f"amount {amount:.2f} < required {min_amount_usd}",
                            amount_usdt=round(amount, 4), confirmations=confs)

    return PaymentCheck(True, "verified", amount_usdt=round(amount, 4), confirmations=confs)


def handle_crypto_payment(
    *,
    tx_hash: str,
    email: str,
    niche: str,
    chain: str,
    receiving_address: str,
    api_key: str,
    pack_secret: str,
    is_used: Callable[[str], bool],
    mark_used: Callable[[str, str, str], None],
    fetch: FetchJson,
    min_confirmations: int = 6,
    usdt_contract: str | None = None,
    email_sender: EmailSender | None = None,
    app_url: str = "https://YOUR-APP.streamlit.app",
    token_valid_days: int = 90,
) -> WebhookResult:
    """Verify a USDT payment and issue a refresh token. Anti-replay via is_used."""
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        return WebhookResult(False, "invalid or missing email")
    if not pack_secret:
        return WebhookResult(False, "PACK_REFRESH_SECRET not configured",
                             email=email, niche=niche)

    tx_norm = (tx_hash or "").strip().lower()
    if is_used(tx_norm):
        return WebhookResult(False, "this transaction has already been redeemed",
                             email=email, niche=niche)

    check = verify_usdt_payment(
        tx_norm, chain=chain, receiving_address=receiving_address,
        api_key=api_key, min_amount_usd=float(price_for(niche)),
        min_confirmations=min_confirmations, usdt_contract=usdt_contract, fetch=fetch,
    )
    if not check.ok:
        return WebhookResult(False, f"payment not verified: {check.reason}",
                             email=email, niche=niche)

    try:
        token = generate_token(email, niche, pack_secret, valid_days=token_valid_days)
    except ValueError as e:
        return WebhookResult(False, f"token generation failed: {e}",
                             email=email, niche=niche)

    # Record BEFORE emailing so a slow email can't enable a double-redeem race.
    try:
        mark_used(tx_norm, email, niche)
    except Exception:
        pass  # persistence failure shouldn't deny a verified buyer their token

    email_status = "ok (no sender configured)"
    if email_sender is not None:
        try:
            email_sender(
                email,
                f"Your PICKAXE-EDGE pack access: {niche}",
                _compose_email_body(niche=niche, app_url=app_url,
                                    token=token, valid_days=token_valid_days),
            )
            email_status = "sent"
        except Exception as e:
            email_status = f"send failed: {e}"

    return WebhookResult(
        True,
        f"verified {check.amount_usdt} USDT ({check.confirmations} confs); "
        f"email: {email_status}",
        email=email, niche=niche, token=token,
    )
