"""Lemon Squeezy webhook handler tests — real HMAC signatures, synthetic bodies."""

import hashlib
import hmac
import json

from core.refresh_token import verify_token
from core.webhook_lemonsqueezy import (
    DEFAULT_LS_PRODUCT_TO_NICHE,
    handle_lemonsqueezy_event,
    verify_signature,
)

SIGNING = "ls-signing-secret"
PACK_SECRET = "pack-refresh-secret"


def _sign(raw: bytes, secret: str = SIGNING) -> str:
    return hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()


def _order_body(
    *,
    event="order_created",
    email="buyer@example.com",
    product_name="Crypto Trading Content Arbitrage Pack",
    custom_niche=None,
) -> bytes:
    meta = {"event_name": event}
    if custom_niche is not None:
        meta["custom_data"] = {"niche": custom_niche}
    payload = {
        "meta": meta,
        "data": {
            "type": "orders",
            "id": "1",
            "attributes": {
                "user_email": email,
                "first_order_item": {
                    "product_id": 123, "variant_id": 456,
                    "product_name": product_name, "variant_name": "default",
                },
            },
        },
    }
    return json.dumps(payload).encode("utf-8")


# ---------------- signature ----------------

def test_verify_signature_accepts_correct():
    raw = b'{"hello":"world"}'
    assert verify_signature(raw, _sign(raw), SIGNING)


def test_verify_signature_rejects_wrong():
    raw = b'{"hello":"world"}'
    assert not verify_signature(raw, _sign(raw, "other"), SIGNING)


def test_verify_signature_rejects_empty():
    assert not verify_signature(b"x", "", SIGNING)
    assert not verify_signature(b"x", _sign(b"x"), "")


# ---------------- handler ----------------

def test_rejects_bad_signature():
    raw = _order_body()
    res = handle_lemonsqueezy_event(
        raw, "deadbeef", signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert not res.ok and "signature" in res.reason


def test_ignores_non_purchase_events():
    raw = _order_body(event="subscription_created")
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert res.ok and "ignored" in res.reason


def test_issues_token_on_order_created_via_product_name():
    raw = _order_body()
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert res.ok
    assert res.email == "buyer@example.com"
    assert res.niche == "crypto_trading"
    assert res.token is not None
    decoded = verify_token(res.token, PACK_SECRET)
    assert decoded is not None and decoded.niche == "crypto_trading"


def test_custom_data_niche_takes_priority():
    raw = _order_body(product_name="Unknown Product", custom_niche="ai_engineering")
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert res.ok and res.niche == "ai_engineering"


def test_unknown_product_without_custom_data_fails():
    raw = _order_body(product_name="Totally Unknown Pack")
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert not res.ok and "niche" in res.reason
    assert res.email == "buyer@example.com"


def test_missing_email_fails():
    raw = _order_body(email="")
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert not res.ok and "email" in res.reason


def test_bad_json_after_valid_signature_fails_gracefully():
    raw = b"not json at all"
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert not res.ok and "json" in res.reason


def test_email_sender_receives_token():
    captured = []
    def sender(to, subject, body):
        captured.append((to, subject, body))
    raw = _order_body()
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
        email_sender=sender,
    )
    assert res.ok and len(captured) == 1
    to, subj, body = captured[0]
    assert to == "buyer@example.com"
    assert res.token in body
    assert "Pack_Refresh" in body


def test_email_failure_does_not_block_token():
    def boom(to, subject, body):
        raise RuntimeError("smtp down")
    raw = _order_body()
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
        email_sender=boom,
    )
    assert res.ok and res.token is not None and "send failed" in res.reason


def test_subscription_payment_success_also_issues():
    raw = _order_body(event="subscription_payment_success")
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
    )
    assert res.ok and res.token is not None


def test_default_map_covers_all_six_packs():
    niches = set(DEFAULT_LS_PRODUCT_TO_NICHE.values())
    assert niches == {
        "crypto_trading", "ai_engineering", "indie_saas",
        "longevity", "personal_finance", "home_automation",
    }


def test_custom_product_map_override():
    raw = _order_body(product_name="My LS Crypto Product")
    res = handle_lemonsqueezy_event(
        raw, _sign(raw), signing_secret=SIGNING, pack_secret=PACK_SECRET,
        product_to_niche={"My LS Crypto Product": "crypto_trading"},
    )
    assert res.ok and res.niche == "crypto_trading"
