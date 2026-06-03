"""CLI: verify a USDT payment + issue a token (manual / backup rail).

Use when a buyer DMs you a tx hash, or as a fallback if the web page is down.

Setup (env):
    $env:CRYPTO_RECEIVING_ADDRESS = "0xYourWallet"
    $env:CRYPTO_CHAIN             = "bsc"          # or polygon / ethereum
    $env:EXPLORER_API_KEY         = "your_bscscan_key"
    $env:PACK_REFRESH_SECRET      = "your-pack-secret"

Usage:
    python scripts/verify_crypto_payment.py 0xTXHASH buyer@example.com crypto_trading
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.env_loader import load_dotenv  # noqa: E402
load_dotenv()
from core.crypto_payment import handle_crypto_payment  # noqa: E402
from core.storefront import PACK_PRICE_USD  # noqa: E402
from core.trend_store import is_payment_used, mark_payment_used  # noqa: E402


def _fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "pickaxe-edge/0.1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Verify a USDT payment + issue a token.")
    p.add_argument("tx_hash")
    p.add_argument("email")
    p.add_argument("niche", choices=list(PACK_PRICE_USD.keys()) + ["refresh"])
    p.add_argument("--app-url", default=os.environ.get("APP_URL", "https://YOUR-APP.streamlit.app"))
    args = p.parse_args(argv)

    addr = os.environ.get("CRYPTO_RECEIVING_ADDRESS", "")
    chain = os.environ.get("CRYPTO_CHAIN", "bsc").lower()
    api_key = os.environ.get("EXPLORER_API_KEY", "")
    secret = os.environ.get("PACK_REFRESH_SECRET", "")
    min_conf = int(os.environ.get("CRYPTO_MIN_CONFIRMATIONS", "6") or "6")

    if not addr or not secret:
        print("ERROR: set CRYPTO_RECEIVING_ADDRESS and PACK_REFRESH_SECRET.", file=sys.stderr)
        return 1

    res = handle_crypto_payment(
        tx_hash=args.tx_hash, email=args.email, niche=args.niche, chain=chain,
        receiving_address=addr, api_key=api_key, pack_secret=secret,
        is_used=lambda tx: is_payment_used(tx),
        mark_used=lambda tx, e, n: mark_payment_used(tx, e, n),
        fetch=_fetch, min_confirmations=min_conf, app_url=args.app_url,
    )
    print()
    if not res.ok:
        print(f"NOT VERIFIED: {res.reason}", file=sys.stderr)
        return 1
    print("=" * 70)
    print(f"  VERIFIED — {res.reason}")
    print(f"  Buyer: {res.email}  ·  Pack: {res.niche}")
    print("=" * 70)
    print()
    print("Send this to the buyer:")
    print(f"  URL:   {args.app_url}/Pack_Refresh")
    print(f"  Token: {res.token}")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
