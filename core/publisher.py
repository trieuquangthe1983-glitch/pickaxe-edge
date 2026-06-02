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


@dataclass
class RedditPublisher:
    """Real auto-post to Reddit via the OAuth API (script app, password grant).

    Reddit is the ONLY one of the 6 platforms with a free, usable posting API,
    so this is a genuine end-to-end auto-poster (no Make/Zapier hub needed).
    It posts ONLY drafts whose target_platform == 'reddit'; other drafts are
    returned as skipped so a mixed daily run doesn't error.

    Auth: create a 'script' app at https://www.reddit.com/prefs/apps to get a
    client_id + secret, then use your account username/password. See AUTOPOST.md.

    `fetch_token` and `fetch_submit` are injectable for tests (no network).
    """
    client_id: str
    client_secret: str
    username: str
    password: str
    subreddit: str
    user_agent: str = "pickaxe-edge/0.1 (self-mining auto-poster)"
    name: str = "reddit"

    def _build_title(self, draft: PostDraft) -> str:
        title = (draft.hook or draft.topic).strip()
        return title[:300]  # Reddit hard limit

    def _build_selftext(self, draft: PostDraft) -> str:
        lines = [
            f"_(Validated on {draft.source_platform}; adapting here.)_",
            "",
        ]
        lines += [f"{i}. {step}" for i, step in enumerate(draft.body_outline, 1)]
        if draft.cta and draft.cta != "-":
            lines += ["", draft.cta]
        return "\n".join(lines)

    def _get_token(self, fetch_token) -> str:
        import base64
        auth = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        url = "https://www.reddit.com/api/v1/access_token"
        data = urllib.parse.urlencode({
            "grant_type": "password",
            "username": self.username,
            "password": self.password,
        }).encode()
        headers = {
            "Authorization": f"Basic {auth}",
            "User-Agent": self.user_agent,
            "Content-Type": "application/x-www-form-urlencoded",
        }
        if fetch_token is not None:
            resp = fetch_token(url, data, headers)
        else:
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                resp = json.load(r)
        token = (resp or {}).get("access_token")
        if not token:
            raise RuntimeError(f"no access_token in response: {resp}")
        return token

    def publish(self, draft: PostDraft, *, fetch_token=None, fetch_submit=None) -> PublishResult:
        if draft.target_platform != "reddit":
            return PublishResult(
                ok=False, backend=self.name,
                detail=f"skipped: draft targets {draft.target_platform}, not reddit",
                draft=draft,
            )
        if not all([self.client_id, self.client_secret, self.username,
                    self.password, self.subreddit]):
            return PublishResult(
                ok=False, backend=self.name,
                detail="reddit credentials/subreddit not fully configured", draft=draft,
            )
        try:
            token = self._get_token(fetch_token)
            url = "https://oauth.reddit.com/api/submit"
            data = urllib.parse.urlencode({
                "api_type": "json",
                "sr": self.subreddit,
                "kind": "self",
                "title": self._build_title(draft),
                "text": self._build_selftext(draft),
            }).encode()
            headers = {
                "Authorization": f"bearer {token}",
                "User-Agent": self.user_agent,
                "Content-Type": "application/x-www-form-urlencoded",
            }
            if fetch_submit is not None:
                resp = fetch_submit(url, data, headers)
            else:
                req = urllib.request.Request(url, data=data, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=15) as r:
                    resp = json.load(r)
            errors = (((resp or {}).get("json") or {}).get("errors")) or []
            if errors:
                return PublishResult(
                    ok=False, backend=self.name,
                    detail=f"reddit rejected: {errors[0]}", draft=draft,
                )
            posted_url = (((resp.get("json") or {}).get("data")) or {}).get("url", "")
            return PublishResult(
                ok=True, backend=self.name,
                detail=f"posted to r/{self.subreddit}: {posted_url}".strip(),
                draft=draft,
            )
        except Exception as e:
            return PublishResult(
                ok=False, backend=self.name,
                detail=f"reddit post failed: {e}", draft=draft,
            )


def publisher_from_env(env: dict | None = None) -> Publisher:
    """Pick a publisher from environment.

    PICKAXE_PUBLISHER = dry_run (default) | markdown_queue | webhook | reddit
    PICKAXE_QUEUE_PATH      = file path (markdown_queue)
    PICKAXE_PUBLISH_WEBHOOK = url (webhook)
    REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET / REDDIT_USERNAME /
    REDDIT_PASSWORD / REDDIT_SUBREDDIT / REDDIT_USER_AGENT  (reddit)
    """
    import os
    e = env if env is not None else os.environ
    mode = (e.get("PICKAXE_PUBLISHER") or "dry_run").lower()
    if mode == "markdown_queue":
        return MarkdownQueuePublisher(path=e.get("PICKAXE_QUEUE_PATH", "publish_queue.txt"))
    if mode == "webhook":
        return WebhookPublisher(webhook_url=e.get("PICKAXE_PUBLISH_WEBHOOK", ""))
    if mode == "reddit":
        return RedditPublisher(
            client_id=e.get("REDDIT_CLIENT_ID", ""),
            client_secret=e.get("REDDIT_CLIENT_SECRET", ""),
            username=e.get("REDDIT_USERNAME", ""),
            password=e.get("REDDIT_PASSWORD", ""),
            subreddit=e.get("REDDIT_SUBREDDIT", ""),
            user_agent=e.get("REDDIT_USER_AGENT",
                             "pickaxe-edge/0.1 (self-mining auto-poster)"),
        )
    return DryRunPublisher()
