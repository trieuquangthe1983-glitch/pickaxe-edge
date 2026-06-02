"""Storefront helpers — pricing, VietQR, and checkout-link resolution.

Pure functions (no I/O, no secrets baked in). The Buy page (Streamlit) and the
static HTML generator both consume these; account numbers + checkout URLs are
injected by the caller from env/secrets so nothing sensitive is committed.
"""

from __future__ import annotations

import json
import urllib.parse
from dataclasses import dataclass
from typing import Callable

# Catalogue. Niche -> USD price. Refresh is a separate SKU.
PACK_PRICE_USD: dict[str, int] = {
    "crypto_trading":   99,
    "ai_engineering":   99,
    "indie_saas":       99,
    "longevity":        99,
    "personal_finance": 99,
    "home_automation":  99,
}
REFRESH_PRICE_USD = 49

DEFAULT_USD_VND_RATE = 25_300

# VietQR image API. Bank code for VPBank is "VPB" (BIN 970432 also works).
_VIETQR_BASE = "https://img.vietqr.io/image"
VALID_TEMPLATES = ("compact", "compact2", "qr_only", "print")


def usd_to_vnd(usd: float, rate: int = DEFAULT_USD_VND_RATE) -> int:
    """Convert USD to VND and round UP to the nearest 10,000 (friendly amount)."""
    raw = usd * rate
    return int(((raw + 9999) // 10_000) * 10_000)


def vietqr_image_url(
    *,
    bank: str,
    account_number: str,
    account_name: str,
    amount_vnd: int | None = None,
    memo: str = "",
    template: str = "compact2",
) -> str:
    """Build a VietQR image URL that renders a scannable transfer QR.

    The QR pre-fills the bank, account, amount and memo so the buyer just
    confirms. Requires only the seller's PUBLIC receiving-account details.
    """
    if template not in VALID_TEMPLATES:
        template = "compact2"
    bank = (bank or "VPB").strip()
    acct = (account_number or "").strip()
    path = f"{_VIETQR_BASE}/{bank}-{acct}-{template}.png"
    params: dict[str, str] = {}
    if amount_vnd:
        params["amount"] = str(int(amount_vnd))
    if memo:
        params["addInfo"] = memo
    if account_name:
        params["accountName"] = account_name
    if params:
        return path + "?" + urllib.parse.urlencode(params)
    return path


def transfer_memo(niche: str, prefix: str = "PXE") -> str:
    """Short, bank-memo-safe identifier so the seller can match the payment.

    e.g. 'PXE crypto' — kept short because VN bank memos truncate.
    """
    short = niche.split("_")[0][:8]
    return f"{prefix} {short}".strip()


def resolve_checkout(niche: str, checkout_map: dict[str, str] | None) -> str:
    """Return the Lemon Squeezy checkout URL for a niche, or '' if unset."""
    if not checkout_map:
        return ""
    return (checkout_map.get(niche) or "").strip()


def load_checkout_config(getter: Callable[[str], str]) -> tuple[dict[str, str], str]:
    """Resolve (per-niche checkout map, refresh checkout url) from a config getter.

    `getter(key) -> str` reads env / Streamlit secrets. Shared by every page so
    Buy / Buyer Dashboard / Pack Refresh all link consistently. Returns empty
    values when unset, so callers can fall back to the internal /Buy page.
    """
    checkout_map: dict[str, str] = {}
    raw = (getter("LS_CHECKOUT_JSON") or "").strip()
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                checkout_map = {str(k): str(v) for k, v in parsed.items()}
        except Exception:
            checkout_map = {}
    refresh_url = (getter("LS_REFRESH_CHECKOUT") or "").strip()
    return checkout_map, refresh_url


@dataclass(frozen=True)
class PackOffer:
    niche: str
    title: str
    price_usd: int
    price_vnd: int
    checkout_url: str          # Lemon Squeezy (card); '' if not configured
    vietqr_url: str            # '' if VPBank not configured
    memo: str


def build_offers(
    *,
    titles: dict[str, str],
    checkout_map: dict[str, str] | None,
    rate: int = DEFAULT_USD_VND_RATE,
    vpbank_bank: str = "",
    vpbank_account: str = "",
    vpbank_name: str = "",
) -> list[PackOffer]:
    """Assemble the storefront offers for all priced packs."""
    offers: list[PackOffer] = []
    for niche, usd in PACK_PRICE_USD.items():
        vnd = usd_to_vnd(usd, rate)
        memo = transfer_memo(niche)
        qr = ""
        if vpbank_account:
            qr = vietqr_image_url(
                bank=vpbank_bank or "VPB", account_number=vpbank_account,
                account_name=vpbank_name, amount_vnd=vnd, memo=memo,
            )
        offers.append(PackOffer(
            niche=niche,
            title=titles.get(niche, niche),
            price_usd=usd,
            price_vnd=vnd,
            checkout_url=resolve_checkout(niche, checkout_map),
            vietqr_url=qr,
            memo=memo,
        ))
    return offers
