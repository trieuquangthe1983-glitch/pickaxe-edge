"""Daily brief generation + pluggable auto-publishing.

Two responsibilities:
1. Turn today's calendar entry into a ready-to-post DRAFT (hook + structure +
   CTA, native to the target platform).
2. Publish that draft via a pluggable backend.

Honest scope on "auto-post": managing OAuth for 6 platforms (X, LinkedIn,
TikTok, YouTube, Reddit, Substack) is a maintenance swamp and several have
hostile or paid APIs. The pragmatic, reliable auto-publish path is a single
outbound webhook to an automation hub (Make.com / Zapier / n8n / Buffer's
API), which fans out to every platform the operator has connected there.

So we ship:
- `DryRunPublisher`     — default; prints/returns the draft (no network).
- `MarkdownQueuePublisher` — appends drafts to a file the operator can review
                          and copy-paste, or feed to a scheduler.
- `WebhookPublisher`    — POSTs the draft JSON to ONE configured webhook
                          (Make/Zapier/Buffer). This is the real auto-post.

All publishers share the `Publisher` protocol so the daily script and UI don't
care which is active.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import asdict, dataclass
from datetime import date
from typing import Protocol

from .campaign import Campaign
from .content_calendar import CalendarEntry


# ----------------------------- Draft -----------------------------

@dataclass(frozen=True)
class PostDraft:
    """A ready-to-publish unit for one platform on one day."""
    campaign_id: str
    niche: str
    date_iso: str
    target_platform: str
    source_platform: str
    topic: str
    target_format: str
    hook: str
    body_outline: tuple[str, ...]
    cta: str
    estimated_minutes: int

    def to_text(self) -> str:
        """Plain-text rendering suitable for copy-paste or a queue file."""
        lines = [
            f"[{self.date_iso}] {self.target_platform.upper()} · {self.target_format}",
            f"Topic: {self.topic}  (demand proven on {self.source_platform})",
            "",
            f"HOOK: {self.hook}",
            "",
            "OUTLINE:",
        ]
        lines += [f"  {i}. {step}" for i, step in enumerate(self.body_outline, 1)]
        lines += ["", f"CTA: {self.cta}", f"(~{self.estimated_minutes} min to produce)"]
        return "\n".join(lines)


@dataclass(frozen=True)
class PublishResult:
    ok: bool
    backend: str
    detail: str
    draft: PostDraft


# -------------------- draft construction --------------------

def _outline_for(campaign: Campaign, entry: CalendarEntry) -> tuple[str, ...]:
    """Pull the platform-specific deep-dive structure if the niche content has one."""
    content = None
    # campaign.calendar doesn't carry niche_content; the structure templates live
    # on NicheContent. We reconstruct a sensible generic outline from the entry,
    # and let the niche template override when available via the campaign gaps.
    tmpl_struct = _structure_from_gap(campaign, entry.target_platform)
    if tmpl_struct:
        return tmpl_struct
    return (
        f"Open with the hook (first line / first 3 seconds).",
        f"State the insight proven on {entry.source_platform}.",
        f"Adapt it natively to {entry.target_platform} ({entry.target_format}).",
        "Add one concrete example with a number.",
        "Close with the CTA; reply to early comments fast.",
    )


def _structure_from_gap(campaign: Campaign, platform: str) -> tuple[str, ...]:
    """If the niche content attached a deep-dive template for this platform, use it.

    Campaign doesn't store NicheContent directly (kept serializable), so this is
    a no-op hook point; the generic outline covers the default. UI/script may
    pass richer drafts. Kept for forward-compat.
    """
    return ()


def draft_for_entry(campaign: Campaign, entry: CalendarEntry) -> PostDraft:
    return PostDraft(
        campaign_id=campaign.campaign_id,
        niche=campaign.niche,
        date_iso=entry.date_iso,
        target_platform=entry.target_platform,
        source_platform=entry.source_platform,
        topic=entry.topic,
        target_format=entry.target_format,
        hook=entry.hook,
        body_outline=_outline_for(campaign, entry),
        cta=entry.cta,
        estimated_minutes=entry.estimated_minutes,
    )


def briefs_for_date(campaign: Campaign, target: date) -> list[PostDraft]:
    """All post drafts scheduled for a given date. Skips rest/queue-exhausted days."""
    iso = target.isoformat()
    out: list[PostDraft] = []
    for e in campaign.calendar.entries:
        if e.date_iso != iso:
            continue
        if e.topic.startswith("[") and e.topic.endswith("]"):
            continue  # rest / plan / queue-exhausted markers — nothing to post
        out.append(draft_for_entry(campaign, e))
    return out


# ----------------------------- Publishers -----------------------------

class Publisher(Protocol):
    name: str
    def publish(self, draft: PostDraft) -> PublishResult: ...


@dataclass
class DryRunPublisher:
    """Default. Returns the draft without touching the network."""
    name: str = "dry_run"

    def publish(self, draft: PostDraft) -> PublishResult:
        return PublishResult(
            ok=True, backend=self.name,
            detail="dry-run (not posted); review and post manually",
            draft=draft,
        )


@dataclass
class MarkdownQueuePublisher:
    """Append drafts to a queue file for manual review / external scheduling."""
    path: str
    name: str = "markdown_queue"

    def publish(self, draft: PostDraft) -> PublishResult:
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write("\n\n" + "=" * 70 + "\n")
                f.write(draft.to_text())
                f.write("\n")
            return PublishResult(
                ok=True, backend=self.name,
                detail=f"appended to {self.path}", draft=draft,
            )
        except Exception as e:
            return PublishResult(
                ok=False, backend=self.name,
                detail=f"write failed: {e}", draft=draft,
            )


@dataclass
class WebhookPublisher:
    """POST the draft JSON to ONE automation webhook (Make/Zapier/n8n/Buffer).

    The automation hub is responsible for fan-out to actual platforms. This
    keeps PICKAXE-EDGE out of the OAuth-maintenance business while still
    enabling true hands-off posting.

    `fetch` is injectable for tests.
    """
    webhook_url: str
    name: str = "webhook"
    timeout: int = 10

    def publish(self, draft: PostDraft, *, fetch=None) -> PublishResult:
        if not self.webhook_url:
            return PublishResult(
                ok=False, backend=self.name,
                detail="no webhook_url configured", draft=draft,
            )
        payload = json.dumps(asdict(draft)).encode("utf-8")
        try:
            if fetch is not None:
                fetch(self.webhook_url, payload)
            else:
                req = urllib.request.Request(
                    self.webhook_url, data=payload, method="POST",
                    headers={"Content-Type": "application/json",
                             "User-Agent": "pickaxe-edge-publisher/0.1"},
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    if resp.status >= 300:
                        raise RuntimeError(f"HTTP {resp.status}")
            return PublishResult(
                ok=True, backend=self.name,
                detail=f"posted to webhook", draft=draft,
            )
        except Exception as e:
            return PublishResult(
                ok=False, backend=self.name,
                detail=f"webhook failed: {e}", draft=draft,
            )


def publisher_from_env(env: dict | None = None) -> Publisher:
    """Pick a publisher from environment.

    PICKAXE_PUBLISHER = dry_run (default) | markdown_queue | webhook
    PICKAXE_QUEUE_PATH = file path (for markdown_queue)
    PICKAXE_PUBLISH_WEBHOOK = url (for webhook)
    """
    import os
    e = env if env is not None else os.environ
    mode = (e.get("PICKAXE_PUBLISHER") or "dry_run").lower()
    if mode == "markdown_queue":
        return MarkdownQueuePublisher(path=e.get("PICKAXE_QUEUE_PATH", "publish_queue.txt"))
    if mode == "webhook":
        return WebhookPublisher(webhook_url=e.get("PICKAXE_PUBLISH_WEBHOOK", ""))
    return DryRunPublisher()
