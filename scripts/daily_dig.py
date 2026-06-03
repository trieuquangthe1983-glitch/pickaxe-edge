"""Daily self-mining runner — the automation entry point.

Run this once a day (Windows Task Scheduler / cron). It:
  1. Loads (or creates) today's campaign for a niche.
  2. Generates today's post brief(s) from the roadmap calendar.
  3. Persists each as a planned content_item.
  4. Publishes via the configured backend (dry_run / markdown_queue / webhook).
  5. Prints the brief so you can act / verify.

Usage:
    python scripts/daily_dig.py crypto_trading
    python scripts/daily_dig.py crypto_trading --publish markdown_queue --queue C:\\path\\queue.txt
    python scripts/daily_dig.py crypto_trading --publish webhook   # uses PICKAXE_PUBLISH_WEBHOOK

Windows Task Scheduler (daily 08:00):
    Program:   python
    Arguments: C:\\Users\\Administrator\\pickaxe-edge\\scripts\\daily_dig.py crypto_trading --publish markdown_queue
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
from core.arbitrage_engine import find_opportunities  # noqa: E402
from core.campaign import build_campaign  # noqa: E402
from core import campaign_store as cs  # noqa: E402
from core.publisher import briefs_for_date, publisher_from_env  # noqa: E402
from data.sources import get_signals  # noqa: E402

# Lazy niche-content registry (avoid importing all packs unless needed)
_NICHE_CONTENT = {
    "crypto_trading":   "data.crypto_trading_pack:CRYPTO_TRADING_CONTENT",
    "ai_engineering":   "data.ai_engineering_pack:AI_ENGINEERING_CONTENT",
    "indie_saas":       "data.indie_saas_pack:INDIE_SAAS_CONTENT",
    "longevity":        "data.longevity_pack:LONGEVITY_CONTENT",
    "personal_finance": "data.personal_finance_pack:PERSONAL_FINANCE_CONTENT",
    "home_automation":  "data.home_automation_pack:HOME_AUTOMATION_CONTENT",
}


def _load_niche_content(niche: str):
    spec = _NICHE_CONTENT.get(niche)
    if not spec:
        return None
    module_path, attr = spec.split(":")
    mod = __import__(module_path, fromlist=[attr])
    return getattr(mod, attr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run today's self-mining brief.")
    parser.add_argument("niche", choices=list(_NICHE_CONTENT.keys()))
    parser.add_argument("--publish", default=None,
                        choices=["dry_run", "markdown_queue", "webhook"],
                        help="Override PICKAXE_PUBLISHER for this run.")
    parser.add_argument("--queue", default=None, help="Queue file for markdown_queue.")
    parser.add_argument("--date", default=None, help="ISO date override (testing).")
    args = parser.parse_args(argv)

    if args.publish:
        os.environ["PICKAXE_PUBLISHER"] = args.publish
    if args.queue:
        os.environ["PICKAXE_QUEUE_PATH"] = args.queue

    today = date.fromisoformat(args.date) if args.date else date.today()

    content = _load_niche_content(args.niche)
    if content is None:
        print(f"ERROR: no niche content for {args.niche}", file=sys.stderr)
        return 1

    # One campaign per niche per start-day. We re-derive deterministically so the
    # script is idempotent: the calendar for `today` is stable.
    opps = find_opportunities(get_signals(args.niche), niche=args.niche, max_results=30)
    campaign = build_campaign(content, opps, today=today)
    if campaign is None:
        print(f"No executable gap found for {args.niche} today — nothing to dig.")
        return 0

    # Persist campaign (idempotent upsert)
    cs.save_campaign(
        campaign_id=campaign.campaign_id, niche=campaign.niche,
        title=campaign.title, created_on=campaign.created_on.isoformat(),
        primary_topic=campaign.primary_gap.topic,
        target_platform=campaign.primary_gap.target_platform,
        horizon_days=campaign.horizon_days, goal_posts=campaign.goal_posts,
    )

    drafts = briefs_for_date(campaign, today)
    if not drafts:
        phase = campaign.current_phase(today)
        print(f"[{today.isoformat()}] Rest/plan day in phase {phase.name}. "
              "No post scheduled. Review last week's learner report.")
        return 0

    publisher = publisher_from_env()
    print(f"=== Daily dig: {args.niche} · {today.isoformat()} · "
          f"phase {campaign.current_phase(today).name} · publisher={publisher.name} ===\n")

    for draft in drafts:
        item_id = cs.add_content_item(
            campaign_id=campaign.campaign_id, date_iso=draft.date_iso,
            target_platform=draft.target_platform, source_platform=draft.source_platform,
            topic=draft.topic, target_format=draft.target_format, hook=draft.hook,
            status="planned",
        )
        result = publisher.publish(draft)
        if result.ok and publisher.name != "dry_run":
            cs.mark_item_status(item_id, "posted")
        print(draft.to_text())
        print(f"\n--> publisher[{result.backend}]: {result.detail} (item #{item_id})\n")
        print("-" * 70)

    print(f"\nLogged {len(drafts)} item(s). After posting, record outcomes in the "
          "Self-Mining UI or via campaign_store.record_outcome().")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
