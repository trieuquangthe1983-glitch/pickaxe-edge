"""trend_store used_payments (crypto anti-replay) tests — isolated DB."""

import pytest

from core.trend_store import is_payment_used, mark_payment_used


@pytest.fixture()
def db(tmp_path):
    return str(tmp_path / "pay.db")


def test_unused_tx_is_false(db):
    assert is_payment_used("0xabc", db_path=db) is False


def test_mark_then_used_is_true(db):
    mark_payment_used("0xABC", "buyer@example.com", "crypto_trading", db_path=db)
    assert is_payment_used("0xabc", db_path=db) is True  # case-insensitive


def test_mark_is_idempotent(db):
    mark_payment_used("0xabc", "a@b.com", "crypto_trading", db_path=db)
    mark_payment_used("0xabc", "a@b.com", "crypto_trading", db_path=db)  # no error
    assert is_payment_used("0xabc", db_path=db)


def test_distinct_txs_tracked_separately(db):
    mark_payment_used("0xaaa", "a@b.com", "crypto_trading", db_path=db)
    assert is_payment_used("0xaaa", db_path=db)
    assert not is_payment_used("0xbbb", db_path=db)
