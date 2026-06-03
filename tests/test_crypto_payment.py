"""USDT on-chain payment verification tests — fully mocked explorer."""

import pytest

from core.crypto_payment import (
    CHAINS,
    handle_crypto_payment,
    price_for,
    verify_usdt_payment,
)
from core.refresh_token import verify_token

RECV = "0xAbC0000000000000000000000000000000000001"
TX = "0x" + "ab" * 32
USDT_BSC = CHAINS["bsc"]["usdt"]
PACK_SECRET = "pack-secret"


def _row(**over):
    base = {
        "hash": TX,
        "from": "0xsender",
        "to": RECV.lower(),
        "contractAddress": USDT_BSC,
        "value": str(99 * 10**18),   # 99 USDT, 18 decimals (BSC)
        "tokenDecimal": "18",
        "confirmations": "30",
    }
    base.update(over)
    return base


def _fetch_with(rows):
    def _f(url):
        return {"status": "1", "message": "OK", "result": rows}
    return _f


# ---------------- verify_usdt_payment ----------------

def test_verifies_a_good_payment():
    chk = verify_usdt_payment(
        TX, chain="bsc", receiving_address=RECV, api_key="k",
        min_amount_usd=99, fetch=_fetch_with([_row()]),
    )
    assert chk.ok
    assert chk.amount_usdt == 99.0
    assert chk.confirmations == 30


def test_rejects_bad_hash_format():
    chk = verify_usdt_payment("nothex", chain="bsc", receiving_address=RECV,
                              api_key="k", min_amount_usd=99, fetch=_fetch_with([]))
    assert not chk.ok and "hash" in chk.reason


def test_rejects_unsupported_chain():
    chk = verify_usdt_payment(TX, chain="dogechain", receiving_address=RECV,
                              api_key="k", min_amount_usd=99, fetch=_fetch_with([_row()]))
    assert not chk.ok and "chain" in chk.reason


def test_tx_not_found():
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, fetch=_fetch_with([_row(hash="0x" + "cd"*32)]))
    assert not chk.ok and "not found" in chk.reason


def test_wrong_recipient():
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, fetch=_fetch_with([_row(to="0xother")]))
    assert not chk.ok and "recipient" in chk.reason


def test_wrong_token_contract():
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, fetch=_fetch_with([_row(contractAddress="0xfake")]))
    assert not chk.ok and "USDT" in chk.reason


def test_insufficient_confirmations():
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, min_confirmations=6,
                              fetch=_fetch_with([_row(confirmations="2")]))
    assert not chk.ok and "confirmations" in chk.reason


def test_amount_too_low():
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, fetch=_fetch_with([_row(value=str(50*10**18))]))
    assert not chk.ok and "amount" in chk.reason


def test_small_shortfall_within_tolerance_ok():
    # 98.7 for a 99 pack is within the 0.5 tolerance
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99,
                              fetch=_fetch_with([_row(value=str(int(98.7*10**18)))]))
    assert chk.ok


def test_polygon_6_decimals_parsed():
    poly_row = _row(contractAddress=CHAINS["polygon"]["usdt"],
                    value=str(99 * 10**6), tokenDecimal="6")
    chk = verify_usdt_payment(TX, chain="polygon", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, fetch=_fetch_with([poly_row]))
    assert chk.ok and chk.amount_usdt == 99.0


def test_explorer_error_surfaced():
    def f(url):
        return {"status": "0", "message": "NOTOK", "result": "rate limit"}
    chk = verify_usdt_payment(TX, chain="bsc", receiving_address=RECV, api_key="k",
                              min_amount_usd=99, fetch=f)
    assert not chk.ok and "explorer error" in chk.reason


# ---------------- price_for ----------------

def test_price_for_pack_and_refresh():
    assert price_for("crypto_trading") == 99
    assert price_for("refresh") == 49
    assert price_for("unknown_niche") == 99  # sensible default


# ---------------- handle_crypto_payment ----------------

def _used_tracker():
    used = set()
    return used, (lambda tx: tx in used), (lambda tx, e, n: used.add(tx))


def test_handle_issues_token_on_valid_payment():
    used, is_used, mark = _used_tracker()
    res = handle_crypto_payment(
        tx_hash=TX, email="buyer@example.com", niche="crypto_trading",
        chain="bsc", receiving_address=RECV, api_key="k", pack_secret=PACK_SECRET,
        is_used=is_used, mark_used=mark, fetch=_fetch_with([_row()]),
    )
    assert res.ok
    assert res.token and verify_token(res.token, PACK_SECRET).niche == "crypto_trading"
    assert TX.lower() in used  # recorded


def test_handle_blocks_replay():
    used, is_used, mark = _used_tracker()
    used.add(TX.lower())
    res = handle_crypto_payment(
        tx_hash=TX, email="buyer@example.com", niche="crypto_trading",
        chain="bsc", receiving_address=RECV, api_key="k", pack_secret=PACK_SECRET,
        is_used=is_used, mark_used=mark, fetch=_fetch_with([_row()]),
    )
    assert not res.ok and "already been redeemed" in res.reason


def test_handle_rejects_bad_email():
    used, is_used, mark = _used_tracker()
    res = handle_crypto_payment(
        tx_hash=TX, email="nope", niche="crypto_trading", chain="bsc",
        receiving_address=RECV, api_key="k", pack_secret=PACK_SECRET,
        is_used=is_used, mark_used=mark, fetch=_fetch_with([_row()]),
    )
    assert not res.ok and "email" in res.reason


def test_handle_propagates_verification_failure():
    used, is_used, mark = _used_tracker()
    res = handle_crypto_payment(
        tx_hash=TX, email="buyer@example.com", niche="crypto_trading", chain="bsc",
        receiving_address=RECV, api_key="k", pack_secret=PACK_SECRET,
        is_used=is_used, mark_used=mark,
        fetch=_fetch_with([_row(value=str(10*10**18))]),  # too low
    )
    assert not res.ok and "not verified" in res.reason
    assert TX.lower() not in used  # NOT recorded on failure


def test_handle_emails_token():
    used, is_used, mark = _used_tracker()
    captured = []
    res = handle_crypto_payment(
        tx_hash=TX, email="buyer@example.com", niche="ai_engineering", chain="bsc",
        receiving_address=RECV, api_key="k", pack_secret=PACK_SECRET,
        is_used=is_used, mark_used=mark, fetch=_fetch_with([_row()]),
        email_sender=lambda to, subj, body: captured.append((to, subj, body)),
    )
    assert res.ok and len(captured) == 1
    assert res.token in captured[0][2]
