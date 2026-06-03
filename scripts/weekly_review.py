"""Email the weekly dig review. Run weekly via Task Scheduler / cron.

Reuses the SAME Resend setup as the Gumroad webhook. Required env:
    RESEND_API_KEY      re_xxx
    RESEND_FROM_EMAIL   packs@yourdomain.com   (verified Resend domain)
    REVIEW_TO_EMAIL     you@wherever.com       (where to send the digest)
Optional:
    APP_URL             https://your-app.streamlit.app
    PICKAXE_DB_PATH     overrides the SQLite path (must match daily_dig.py)

Usage:
    python scripts/weekly_review.py crypto_trading
    python scripts/weekly_review.py crypto_trading --campaign crypto-trading-2026-05-23
    python scripts/weekly_review.py crypto_trading --dry-run   # print, don't email
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.env_loader import load_dotenv  # noqa: E402
load_dotenv()
from core import campaign_store as cs  # noqa: E402
from core.weekly_review import build_review  # noqa: E402
from webhook_server.email_provider import get_sender_from_env  # noqa: E402


def _latest_campaign_for_niche(niche: str) -> str | None:
    for row in cs.list_campaigns():
        if row["niche"] == niche:
            return row["campaign_id"]
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Email the weekly dig review.")
    parser.add_argument("niche")
    parser.add_argument("--campaign", default=None,
                        help="Campaign id (defaults to the latest for the niche).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the email instead of sending.")
    parser.add_argument("--to", default=None, help="Override REVIEW_TO_EMAIL.")
    args = parser.parse_args(argv)

    campaign_id = args.campaign or _latest_campaign_for_niche(args.niche)
    if not campaign_id:
        print(f"No campaign found for niche {args.niche}. Run daily_dig.py first.",
              file=sys.stderr)
        return 1

    meta = cs.get_campaign(campaign_id)
    rows = cs.items_with_outcomes(campaign_id)

    # Determine current phase label from stored campaign meta + elapsed days.
    phase_name = None
    if meta:
        try:
            created = date.fromisoformat(meta["created_on"])
            day = max(1, (date.today() - created).days + 1)
            phase_name = (
                "PLANT FLAG"   if day <= 14 else
                "BUILD CADENCE" if day <= 45 else
                "DOUBLE DOWN"  if day <= 75 else
                "EXPAND"
            )
        except Exception:
            pass

    subject, body = build_review(
        rows, niche=args.niche, campaign_id=campaign_id,
        week_of=date.today(), phase_name=phase_name,
        app_url=os.environ.get("APP_URL", ""),
    )

    if args.dry_run:
        print("SUBJECT:", subject)
        print("-" * 60)
        print(body)
        return 0

    to_email = args.to or os.environ.get("REVIEW_TO_EMAIL", "").strip()
    if not to_email:
        print("ERROR: set REVIEW_TO_EMAIL (or pass --to). Use --dry-run to preview.",
              file=sys.stderr)
        return 1

    sender = get_sender_from_env()
    try:
        sender(to_email, subject, body)
    except Exception as e:
        print(f"ERROR sending email: {e}", file=sys.stderr)
        return 1
    print(f"Weekly review emailed to {to_email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
