"""Lemon Squeezy webhook handler — the PayPal-free sales rail for VN sellers.

Why Lemon Squeezy over Gumroad for a Vietnam-based seller:
- Payout via **Wise**: Lemon Squeezy pays your Wise balance, and Wise withdraws
  to a VPBank VND account directly. No PayPal anywhere in the chain.
- **Merchant of Record**: LS collects + remits global VAT/sales-tax for you, so
  you don't file W-8BEN / worry about EU VAT.
- **HMAC-signed webhooks**: unlike Gumroad (unsigned + URL secret), LS signs the
  raw body with HMAC-SHA256 in the `X-Signature` header — stronger and standard.

This handler verifies the signature, maps the purchased product to a niche, and
issues the SAME refresh token as the Gumroad path (so the Pack_Refresh and
Buyer_Dashboard pages work identically regardless of which rail sold the pack).

Niche resolution order:
1. `meta.custom_data.niche` — set this at checkout (cleanest, unambiguous).
2. product name -> niche via `product_to_niche` (configurable, like Gumroad).
"""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Callable

from core.refresh_token import generate_token
from core.webhook import WebhookResult, _compose_email_body, EmailSender

# Product NAME -> niche. LS product/variant ids are account-specific, so we map
# on the product name you choose in the LS dashboard. Override via env if needed.
DEFAULT_LS_PRODUCT_TO_NICHE: dict[str, str] = {
    "Crypto Trading Content Arbitrage Pack":  "crypto_trading",
    "AI Engineering Content Arbitrage Pack":  "ai_engineering",
    "Indie SaaS Content Arbitrage Pack":      "indie_saas",
    "Longevity Content Arbitrage Pack":       "longevity",
    "Personal Finance Content Arbitrage Pack": "personal_finance",
    "Home Automation Content Arbitrage Pack":  "home_automation",
}

# Events that should issue a token (a completed purchase / renewal).
DEFAULT_ACCEPTED_EVENTS = frozenset({
    "order_created",
    "subscription_payment_success",
})


def verify_signature(raw_body: bytes, signature: str, signing_secret: str) -> bool:
    """Constant-time check of the X-Signature HMAC-SHA256 over the raw body."""
    if not signing_secret or not signature:
        return False
    expected = hmac.new(
        signing_secret.encode("utf-8"), raw_body, hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def _norm(s: object) -> str:
    return (s if isinstance(s, str) else "").strip()


def handle_lemonsqueezy_event(
    raw_body: bytes,
    signature: str,
    *,
    signing_secret: str,
    pack_secret: str,
    email_sender: EmailSender | None = None,
    app_url: str = "https://YOUR-APP.streamlit.app",
    product_to_niche: dict[str, str] | None = None,
    accepted_events: frozenset[str] = DEFAULT_ACCEPTED_EVENTS,
    token_valid_days: int = 90,
) -> WebhookResult:
    """Process one Lemon Squeezy webhook delivery. Returns a WebhookResult."""
    # 1. Verify signature over the RAW bytes (before any parsing).
    if not verify_signature(raw_body, signature, signing_secret):
        return WebhookResult(False, "invalid signature")

    # 2. Parse JSON.
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as e:
        return WebhookResult(False, f"bad json: {e}")

    meta = payload.get("meta") or {}
    event = _norm(meta.get("event_name"))
    if event not in accepted_events:
        # Acknowledge but do nothing (e.g. subscription_created, refunds).
        return WebhookResult(True, f"ignored event: {event}")

    data = payload.get("data") or {}
    attrs = data.get("attributes") or {}

    # 3. Email.
    email = _norm(attrs.get("user_email")).lower()
    if not email or "@" not in email:
        return WebhookResult(False, "invalid or missing user_email")

    # 4. Niche resolution: custom_data.niche first, then product name map.
    niche = _norm((meta.get("custom_data") or {}).get("niche"))
    if not niche:
        item = attrs.get("first_order_item") or {}
        product_name = _norm(item.get("product_name"))
        mapping = product_to_niche or DEFAULT_LS_PRODUCT_TO_NICHE
        niche = mapping.get(product_name, "")
    if not niche:
        return WebhookResult(False, "could not resolve niche from payload",
                             email=email)

    # 5. Issue token (identical to the Gumroad rail).
    if not pack_secret:
        return WebhookResult(False, "PACK_REFRESH_SECRET not configured",
                             email=email, niche=niche)
    try:
        token = generate_token(email, niche, pack_secret, valid_days=token_valid_days)
    except ValueError as e:
        return WebhookResult(False, f"token generation failed: {e}",
                             email=email, niche=niche)

    # 6. Email delivery (best-effort).
    email_status = "ok (no sender configured)"
    if email_sender is not None:
        try:
            email_sender(
                email,
                f"Your PICKAXE-EDGE pack access: {niche}",
                _compose_email_body(
                    niche=niche, app_url=app_url,
                    token=token, valid_days=token_valid_days,
                ),
            )
            email_status = "sent"
        except Exception as e:
            email_status = f"send failed: {e}"

    return WebhookResult(
        True, f"token issued; email: {email_status}",
        email=email, niche=niche, token=token,
    )
