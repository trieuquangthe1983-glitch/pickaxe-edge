"""Storefront helper tests (pure)."""

from urllib.parse import parse_qs, urlparse

from core.storefront import (
    PACK_PRICE_USD,
    REFRESH_PRICE_USD,
    build_offers,
    resolve_checkout,
    transfer_memo,
    usd_to_vnd,
    vietqr_image_url,
)


def test_usd_to_vnd_rounds_up_to_10k():
    # 99 * 25300 = 2,504,700 -> rounds up to 2,510,000
    assert usd_to_vnd(99, 25_300) == 2_510_000
    # exact multiple stays
    assert usd_to_vnd(100, 25_000) == 2_500_000


def test_vietqr_url_contains_bank_account_amount_memo():
    url = vietqr_image_url(
        bank="VPB", account_number="123456789", account_name="NGUYEN VAN A",
        amount_vnd=2_510_000, memo="PXE crypto",
    )
    assert url.startswith("https://img.vietqr.io/image/VPB-123456789-compact2.png")
    q = parse_qs(urlparse(url).query)
    assert q["amount"] == ["2510000"]
    assert q["addInfo"] == ["PXE crypto"]
    assert q["accountName"] == ["NGUYEN VAN A"]


def test_vietqr_invalid_template_falls_back():
    url = vietqr_image_url(
        bank="VPB", account_number="1", account_name="A", template="bogus",
    )
    assert "compact2" in url


def test_vietqr_without_amount_omits_param():
    url = vietqr_image_url(bank="VPB", account_number="1", account_name="A")
    assert "amount=" not in url


def test_transfer_memo_is_short():
    memo = transfer_memo("personal_finance")
    assert memo.startswith("PXE")
    assert len(memo) <= 16


def test_resolve_checkout_returns_url_or_empty():
    m = {"crypto_trading": "https://store.lemonsqueezy.com/buy/abc"}
    assert resolve_checkout("crypto_trading", m).endswith("abc")
    assert resolve_checkout("ai_engineering", m) == ""
    assert resolve_checkout("crypto_trading", None) == ""


def test_build_offers_covers_all_packs():
    titles = {n: f"{n} pack" for n in PACK_PRICE_USD}
    offers = build_offers(
        titles=titles,
        checkout_map={"crypto_trading": "https://x/buy/1"},
        vpbank_account="999888777", vpbank_name="NGUYEN VAN A",
    )
    assert len(offers) == len(PACK_PRICE_USD)
    crypto = next(o for o in offers if o.niche == "crypto_trading")
    assert crypto.checkout_url == "https://x/buy/1"
    assert crypto.price_vnd == usd_to_vnd(99)
    assert "img.vietqr.io" in crypto.vietqr_url
    # a niche with no checkout configured still has a VietQR option
    other = next(o for o in offers if o.niche == "longevity")
    assert other.checkout_url == ""
    assert other.vietqr_url  # QR still available


def test_build_offers_without_vpbank_has_no_qr():
    titles = {n: n for n in PACK_PRICE_USD}
    offers = build_offers(titles=titles, checkout_map=None)
    assert all(o.vietqr_url == "" for o in offers)


def test_refresh_price_constant():
    assert REFRESH_PRICE_USD == 49
