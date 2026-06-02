"""Generate a standalone static buy.html — portable, no Streamlit needed.

Host it anywhere (GitHub Pages, your domain, a Notion embed, the Lemon Squeezy
store). Config comes from env so no account details are committed.

Usage:
    $env:LS_CHECKOUT_JSON = '{"crypto_trading":"https://store.lemonsqueezy.com/buy/xxxx"}'
    $env:VPBANK_ACCOUNT   = "123456789"
    $env:VPBANK_NAME      = "NGUYEN VAN A"
    python scripts/build_buy_page.py --out buy.html
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.storefront import (  # noqa: E402
    DEFAULT_USD_VND_RATE, REFRESH_PRICE_USD, build_offers,
)

_NICHE_TITLES_FALLBACK = {
    "crypto_trading":   "Crypto Trading Content Arbitrage Pack",
    "ai_engineering":   "AI Engineering Content Arbitrage Pack",
    "indie_saas":       "Indie SaaS Content Arbitrage Pack",
    "longevity":        "Longevity Content Arbitrage Pack",
    "personal_finance": "Personal Finance Content Arbitrage Pack",
    "home_automation":  "Home Automation Content Arbitrage Pack",
}


def _titles() -> dict[str, str]:
    """Use the real pack titles if importable, else a static fallback."""
    try:
        from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
        from data.ai_engineering_pack import AI_ENGINEERING_CONTENT
        from data.indie_saas_pack import INDIE_SAAS_CONTENT
        from data.longevity_pack import LONGEVITY_CONTENT
        from data.personal_finance_pack import PERSONAL_FINANCE_CONTENT
        from data.home_automation_pack import HOME_AUTOMATION_CONTENT
        return {
            "crypto_trading":   CRYPTO_TRADING_CONTENT.title,
            "ai_engineering":   AI_ENGINEERING_CONTENT.title,
            "indie_saas":       INDIE_SAAS_CONTENT.title,
            "longevity":        LONGEVITY_CONTENT.title,
            "personal_finance": PERSONAL_FINANCE_CONTENT.title,
            "home_automation":  HOME_AUTOMATION_CONTENT.title,
        }
    except Exception:
        return dict(_NICHE_TITLES_FALLBACK)


_CSS = """
* { box-sizing: border-box; }
body { font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif;
  margin: 0; background: #0d1117; color: #e6edf3; }
.wrap { max-width: 1080px; margin: 0 auto; padding: 32px 20px 64px; }
h1 { font-size: 30px; margin: 0 0 6px; }
.sub { color: #9aa7b4; margin: 0 0 28px; line-height: 1.5; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px,1fr)); gap: 18px; }
.card { background: #161b22; border: 1px solid #30363d; border-radius: 12px; padding: 18px; }
.card h3 { margin: 0 0 6px; font-size: 18px; }
.card .desc { color: #9aa7b4; font-size: 13px; line-height: 1.5; min-height: 56px; }
.price { font-size: 22px; font-weight: 700; margin: 12px 0; }
.price small { color: #9aa7b4; font-weight: 400; font-size: 14px; }
.btn { display: block; text-align: center; text-decoration: none; padding: 11px 14px;
  border-radius: 8px; font-weight: 600; margin-top: 8px; }
.btn-primary { background: #1f6feb; color: #fff; }
.btn-primary:hover { background: #388bfd; }
.btn-disabled { background: #21262d; color: #6e7681; cursor: not-allowed; }
details { margin-top: 10px; border-top: 1px solid #30363d; padding-top: 10px; }
summary { cursor: pointer; color: #58a6ff; font-size: 14px; }
.qr { margin: 12px 0; background:#fff; padding:8px; border-radius:8px; display:inline-block; }
.bank { font-size: 13px; color: #c9d1d9; line-height: 1.7; }
.bank code { background:#21262d; padding:1px 5px; border-radius:4px; }
.note { color: #6e7681; font-size: 12px; margin-top: 28px; line-height: 1.6; }
.refresh { margin-top: 32px; padding: 20px; background:#161b22; border:1px solid #30363d; border-radius:12px; }
"""


def _card_html(offer, desc: str, vpbank_bank, vpbank_account, vpbank_name) -> str:
    title = html.escape(offer.title)
    desc = html.escape(desc[:140])
    if offer.checkout_url:
        card_btn = f'<a class="btn btn-primary" href="{html.escape(offer.checkout_url)}">Buy with card</a>'
    else:
        card_btn = '<span class="btn btn-disabled">Buy with card (soon)</span>'

    bank_block = ""
    if offer.vietqr_url:
        bank_block = f"""
        <details>
          <summary>Pay by bank transfer (VN, 0% fee)</summary>
          <div class="qr"><img src="{html.escape(offer.vietqr_url)}" width="200" alt="VietQR"></div>
          <div class="bank">
            Bank: {html.escape(vpbank_bank)}<br>
            Account: <code>{html.escape(vpbank_account)}</code><br>
            Name: {html.escape(vpbank_name)}<br>
            Amount: {offer.price_vnd:,} đ<br>
            Memo: <code>{html.escape(offer.memo)}</code><br>
            <em>After paying, email your address + screenshot; token arrives within hours.</em>
          </div>
        </details>"""

    return f"""
    <div class="card">
      <h3>{title}</h3>
      <div class="desc">{desc}</div>
      <div class="price">${offer.price_usd} <small>· {offer.price_vnd:,} đ</small></div>
      {card_btn}
      {bank_block}
    </div>"""


def build_html() -> str:
    rate = int(os.environ.get("USD_VND_RATE", str(DEFAULT_USD_VND_RATE)) or DEFAULT_USD_VND_RATE)
    vpbank_account = os.environ.get("VPBANK_ACCOUNT", "")
    vpbank_name = os.environ.get("VPBANK_NAME", "")
    vpbank_bank = os.environ.get("VPBANK_BANK", "VPB")
    try:
        checkout_map = json.loads(os.environ.get("LS_CHECKOUT_JSON", "") or "{}")
        checkout_map = {str(k): str(v) for k, v in checkout_map.items()}
    except Exception:
        checkout_map = {}

    titles = _titles()
    offers = build_offers(
        titles=titles, checkout_map=checkout_map, rate=rate,
        vpbank_bank=vpbank_bank, vpbank_account=vpbank_account, vpbank_name=vpbank_name,
    )

    descs = {
        "crypto_trading": "For traders/creators expanding past one platform.",
        "ai_engineering": "For AI builders whose writing should compound.",
        "indie_saas": "For founders/PMs done fighting 50 newsletters.",
        "longevity": "For health creators chasing durable authority.",
        "personal_finance": "For finance creators avoiding the saturated middle.",
        "home_automation": "For smart-home builders finding white space.",
    }

    cards = "\n".join(
        _card_html(o, descs.get(o.niche, ""), vpbank_bank, vpbank_account, vpbank_name)
        for o in offers
    )

    refresh_url = os.environ.get("LS_REFRESH_CHECKOUT", "")
    refresh_btn = (
        f'<a class="btn btn-primary" style="display:inline-block;width:auto;padding:11px 22px" '
        f'href="{html.escape(refresh_url)}">Buy refresh — ${REFRESH_PRICE_USD}</a>'
        if refresh_url else
        f'<span class="btn btn-disabled" style="display:inline-block;width:auto;padding:11px 22px">'
        f'Refresh — ${REFRESH_PRICE_USD} (soon)</span>'
    )

    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PICKAXE-EDGE — Vertical Packs</title>
<style>{_CSS}</style>
</head><body><div class="wrap">
  <h1>PICKAXE-EDGE — Vertical Packs</h1>
  <p class="sub">Topics your audience already loves on one platform but nobody's
    publishing on another. Each pack: 20 ranked cross-platform arbitrage
    opportunities + a 30-day calendar + platform-specific hooks. Instant download.</p>
  <div class="grid">
    {cards}
  </div>
  <div class="refresh">
    <h3 style="margin:0 0 6px">Already a customer? Refresh any pack — ${REFRESH_PRICE_USD}</h3>
    <p class="sub" style="margin:0 0 12px">Re-generate with a fresh 90-day arbitrage snapshot.</p>
    {refresh_btn}
  </div>
  <p class="note">Honest note: 3 of 6 platforms (X, LinkedIn, TikTok) currently use
    seeded estimates; Reddit, Substack, YouTube and Hacker News are live. Every
    opportunity shows its source + a "Fit" rating so you can judge it yourself.</p>
</div></body></html>"""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate a static buy.html.")
    parser.add_argument("--out", default="buy.html")
    args = parser.parse_args(argv)
    html_text = build_html()
    Path(args.out).write_text(html_text, encoding="utf-8")
    print(f"Wrote {args.out} ({len(html_text)} bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
