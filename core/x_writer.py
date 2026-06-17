"""X (Twitter) post writer — turns a daily brief into a ready-to-paste thread.

The rest of the pipeline (`publisher.PostDraft`) produces a BRIEF: a hook line,
an outline of instructions, and a CTA. That's guidance, not a finished post.

This module closes the last mile for ONE platform — X — by composing the brief
into actual tweet-shaped prose: a numbered thread where every tweet is <=280
chars, threaded in order, with the curated hooks offered as swap-in alternatives
and the operator instructions (posting window, source credit) kept separate from
the postable text.

Honesty rule (deliberate): the composer never fabricates specific numbers, P&L,
or chart data. Where a real data point is required it emits an explicit
`[fill: ...]` slot for the operator to complete before posting. This keeps the
output legally safe (no invented trading claims) and forces the human-in-the-loop
the campaign assumes.

Pure logic, no I/O — same contract as the rest of `core/`. Deterministic so
tests can pin the output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .publisher import PostDraft

if TYPE_CHECKING:
    from .vertical_pack import NicheContent

TWEET_LIMIT = 280
_FILL = "[fill:"  # marker prefix for operator-completed slots


# ----------------------------- XPost -----------------------------

@dataclass(frozen=True)
class XPost:
    """A ready-to-paste X thread composed from a daily brief."""
    campaign_id: str
    niche: str
    date_iso: str
    topic: str
    source_platform: str
    tweets: tuple[str, ...]
    operator_notes: tuple[str, ...] = ()
    alt_hooks: tuple[str, ...] = ()

    # ----- validation helpers -----
    def char_counts(self) -> tuple[int, ...]:
        return tuple(len(t) for t in self.tweets)

    def over_limit(self) -> tuple[int, ...]:
        """1-based indices of tweets exceeding the 280-char limit."""
        return tuple(i for i, t in enumerate(self.tweets, 1) if len(t) > TWEET_LIMIT)

    def fill_slots(self) -> tuple[int, ...]:
        """1-based indices of tweets that still contain a [fill: ...] slot."""
        return tuple(i for i, t in enumerate(self.tweets, 1) if _FILL in t)

    def is_postable(self) -> bool:
        """True when nothing exceeds the limit (fill slots are warnings, not errors)."""
        return not self.over_limit()

    # ----- renderings -----
    def to_paste_text(self) -> str:
        """Human-facing copy-paste block: numbered tweets + counts + notes."""
        n = len(self.tweets)
        lines = [
            f"X THREAD — {self.topic}",
            f"(demand validated on {self.source_platform} · {n} tweet"
            f"{'s' if n != 1 else ''} · {self.date_iso})",
            "",
        ]
        for i, t in enumerate(self.tweets, 1):
            count = len(t)
            flag = "" if count <= TWEET_LIMIT else f"  ⚠ {count} > {TWEET_LIMIT}, TRIM"
            label = f"--- Tweet {i}/{n} ({count} chars){flag} ---" if n > 1 \
                else f"--- ({count} chars){flag} ---"
            lines += [label, t, ""]
        if self.fill_slots():
            lines += [
                f"NOTE: complete the [fill: ...] slot(s) in tweet(s) "
                f"{', '.join(map(str, self.fill_slots()))} with real data before posting.",
                "",
            ]
        if self.alt_hooks:
            lines += ["ALT HOOKS (swap into tweet 1 if it fits your angle better):"]
            lines += [f"  - {h}" for h in self.alt_hooks]
            lines.append("")
        if self.operator_notes:
            lines += ["OPERATOR NOTES:"]
            lines += [f"  - {note}" for note in self.operator_notes]
        return "\n".join(lines).rstrip() + "\n"

    def to_dict(self) -> dict:
        return {
            "campaign_id": self.campaign_id,
            "niche": self.niche,
            "date_iso": self.date_iso,
            "topic": self.topic,
            "source_platform": self.source_platform,
            "tweets": list(self.tweets),
            "operator_notes": list(self.operator_notes),
            "alt_hooks": list(self.alt_hooks),
        }

    def to_post_to_x_json(self) -> dict:
        """Queue format consumed by the HomeLabsGuide `post_to_x.py` poster.

        Shape: {"name": <label>, "tweets": [<tweet>, ...]}. Drop this into the
        poster's queue/ folder to auto-post once X API credits are funded.
        """
        return {"name": f"{self.topic} ({self.date_iso})", "tweets": list(self.tweets)}


# ----------------------------- composition -----------------------------

def _topic_phrase(topic: str) -> str:
    """Normalize a topic into a clean inline phrase (strip parenthetical notes)."""
    t = topic.split("(")[0].strip().rstrip(".")
    return t or topic.strip()


def _lead_phrase(topic: str) -> str:
    """Topic as a sentence lead (first letter upper, rest untouched)."""
    p = _topic_phrase(topic)
    return p[:1].upper() + p[1:] if p else p


def compose_x_thread(
    draft: PostDraft,
    niche_content: "NicheContent | None" = None,
) -> XPost:
    """Compose a ready-to-paste X thread from a daily brief.

    Writes for X regardless of the draft's native target platform (the operator
    asked for X content), using the niche's twitter deep-dive structure as the
    skeleton and the topic + source-validation framing as the substance. Every
    tweet is authored short enough to clear the 280 limit; the only blanks are
    explicit `[fill: ...]` slots for data only the operator has.
    """
    topic = _topic_phrase(draft.topic)
    lead = _lead_phrase(draft.topic)
    src = draft.source_platform

    # Curated twitter material from the pack, if available.
    alt_hooks: tuple[str, ...] = ()
    tw_cta = ""
    posting_time = ""
    if niche_content is not None:
        alt_hooks = tuple(niche_content.platform_hooks.get("twitter", ()))
        tmpl = niche_content.deep_dive_template_by_target.get("twitter", {})
        tw_cta = tmpl.get("cta", "")
        posting_time = tmpl.get("posting_time_utc", "")

    tweets: list[str] = [
        # 1 — hook
        f"{lead}: the part almost nobody explains.\n\n"
        f"It's getting real traction on {src}, but the mechanics keep getting "
        f"skipped. Quick thread on what's actually going on 🧵",
        # 2 — evidence 1 (needs real data)
        f"First, what's actually happening:\n\n"
        f"[fill: one concrete data point on \"{topic}\" — a specific rate, %, "
        f"level, or number. No vague claims.]",
        # 3 — evidence 2 / consequence
        f"Why it matters:\n\n"
        f"[fill: the second piece of evidence, tied to a consequence a reader "
        f"can act on.]",
        # 4 — counter-argument
        "The obvious objection: \"isn't this already priced in / common knowledge?\"\n\n"
        f"[fill: one sentence on why the consensus misses it.]",
        # 5 — visual
        f"[Attach a chart or screenshot of {topic} here — one clear visual beats "
        f"three paragraphs of text.]",
        # 6 — what would change my mind (trust)
        "What would change my mind:\n\n"
        f"[fill: the specific signal that would prove this wrong.] "
        f"Stating it up front keeps me honest.",
        # 7 — conclusion + genuine question
        f"Bottom line: {topic} is under-covered relative to how much it moves.\n\n"
        f"If you watch this closely — what's your read right now?",
    ]

    notes: list[str] = []
    if tw_cta:
        notes.append(f"CTA / credit: {tw_cta}")
    if posting_time:
        notes.append(f"Best posting window: {posting_time}")
    notes.append(
        "Replace every [fill: ...] with real data you can stand behind. "
        "Do not invent numbers — this account's credibility depends on it."
    )
    notes.append("Reply to early comments within the first hour to seed reach.")

    return XPost(
        campaign_id=draft.campaign_id,
        niche=draft.niche,
        date_iso=draft.date_iso,
        topic=topic,
        source_platform=src,
        tweets=tuple(tweets),
        operator_notes=tuple(notes),
        alt_hooks=alt_hooks,
    )


# ----------------------- single-unit posts (LinkedIn / Reddit) -----------------------

# Hard platform limits (chars). LinkedIn truncates a post at 3000; Reddit caps
# titles at 300 and self-text well above anything we generate.
PLATFORM_LIMITS: dict[str, int] = {
    "linkedin": 3000,
    "reddit_title": 300,
    "reddit_body": 40000,
}


@dataclass(frozen=True)
class ComposedPost:
    """A ready-to-paste single-unit post (LinkedIn post, Reddit discussion)."""
    platform: str
    campaign_id: str
    niche: str
    date_iso: str
    topic: str
    source_platform: str
    body: str
    title: str = ""               # used by Reddit; empty for LinkedIn
    char_limit: int = 0           # body soft/hard limit for this platform
    operator_notes: tuple[str, ...] = ()
    alt_hooks: tuple[str, ...] = ()

    def fill_slots(self) -> bool:
        return _FILL in self.body or _FILL in self.title

    def is_postable(self) -> bool:
        body_ok = (self.char_limit == 0) or (len(self.body) <= self.char_limit)
        title_ok = (not self.title) or len(self.title) <= PLATFORM_LIMITS["reddit_title"]
        return body_ok and title_ok

    def to_paste_text(self) -> str:
        lines = [
            f"{self.platform.upper()} POST — {self.topic}",
            f"(demand validated on {self.source_platform} · {self.date_iso})",
            "",
        ]
        if self.title:
            tlen = len(self.title)
            tflag = "" if tlen <= PLATFORM_LIMITS["reddit_title"] else "  ⚠ title too long"
            lines += [f"TITLE ({tlen} chars){tflag}:", self.title, ""]
        blen = len(self.body)
        bflag = ""
        if self.char_limit and blen > self.char_limit:
            bflag = f"  ⚠ {blen} > {self.char_limit}, TRIM"
        lines += [f"BODY ({blen} chars{f', limit {self.char_limit}' if self.char_limit else ''}){bflag}:",
                  self.body, ""]
        if self.fill_slots():
            lines += ["NOTE: complete every [fill: ...] slot with real data before posting.", ""]
        if self.alt_hooks:
            lines += ["ALT OPENERS:"] + [f"  - {h}" for h in self.alt_hooks] + [""]
        if self.operator_notes:
            lines += ["OPERATOR NOTES:"] + [f"  - {n}" for n in self.operator_notes]
        return "\n".join(lines).rstrip() + "\n"

    def to_dict(self) -> dict:
        return {
            "platform": self.platform,
            "campaign_id": self.campaign_id,
            "niche": self.niche,
            "date_iso": self.date_iso,
            "topic": self.topic,
            "source_platform": self.source_platform,
            "title": self.title,
            "body": self.body,
            "operator_notes": list(self.operator_notes),
            "alt_hooks": list(self.alt_hooks),
        }


def _pack_bits(niche_content, platform: str) -> tuple[tuple[str, ...], str, str]:
    """(alt_hooks, cta, posting_time) for a platform, defensive against no pack."""
    if niche_content is None:
        return (), "", ""
    hooks = tuple(niche_content.platform_hooks.get(platform, ()))
    tmpl = niche_content.deep_dive_template_by_target.get(platform, {})
    return hooks, tmpl.get("cta", ""), tmpl.get("posting_time_utc", "")


def compose_linkedin_post(draft: PostDraft, niche_content=None) -> ComposedPost:
    """A professional single LinkedIn post: lead with a claim, no slang, end on a
    decision-maker question. Specifics are [fill:] slots, never invented."""
    topic = _topic_phrase(draft.topic)
    src = draft.source_platform
    alt_hooks, cta, posting = _pack_bits(niche_content, "linkedin")

    body = (
        f"[fill: open with a specific number or claim about {topic} — no preamble, "
        f"no \"in this post\".]\n\n"
        f"The context: {topic} has been validated on {src}, but the structural "
        f"story behind it keeps getting missed.\n\n"
        f"The mechanism, in plain terms: [fill: explain {topic} for a "
        f"non-specialist in 2-3 sentences.]\n\n"
        f"Why it matters for your strategy: [fill: the concrete implication for a "
        f"decision-maker or their portfolio.]\n\n"
        f"Question for the operators here: [fill: one sharp, specific question that "
        f"invites a professional reply.]"
    )
    notes = []
    if cta:
        notes.append(f"CTA: {cta}")
    if posting:
        notes.append(f"Best posting window: {posting}")
    notes.append("Strip ALL slang/jargon — LinkedIn punishes it. Keep it scannable (1000-1400 chars).")
    notes.append("Replace every [fill: ...] with real data — do not invent numbers.")
    return ComposedPost(
        platform="linkedin", campaign_id=draft.campaign_id, niche=draft.niche,
        date_iso=draft.date_iso, topic=topic, source_platform=src, body=body,
        char_limit=PLATFORM_LIMITS["linkedin"], operator_notes=tuple(notes),
        alt_hooks=alt_hooks,
    )


def compose_reddit_post(draft: PostDraft, niche_content=None) -> ComposedPost:
    """A Reddit self-post: falsifiable-claim title + TL;DR + analysis + sources +
    'where I might be wrong' + a genuine question. Honest [fill:] slots throughout."""
    topic = _topic_phrase(draft.topic)
    src = draft.source_platform
    alt_hooks, cta, posting = _pack_bits(niche_content, "reddit")

    title = f"{_lead_phrase(draft.topic)}: [fill: a specific, falsifiable claim — not clickbait]"
    body = (
        f"TL;DR: [fill: 3 lines max summarizing the claim and why it holds.]\n\n"
        f"The full picture:\n"
        f"[fill: the analysis. Use headers/lists, show the math. This is "
        f"validated on {src} — bring the receipts.]\n\n"
        f"Sources:\n"
        f"- [fill: link on-chain data, a paper, or a prior thread.]\n\n"
        f"Where I might be wrong:\n"
        f"[fill: the assumption that, if false, breaks this take.]\n\n"
        f"Genuine question: [fill: what's the community's experience with {topic}?]"
    )
    notes = []
    if cta:
        notes.append(f"CTA: {cta}")
    if posting:
        notes.append(f"Best posting window: {posting}")
    notes.append("Contribute 10:1 before self-promoting, or the sub will ban you.")
    notes.append("Replace every [fill: ...] with real data — do not invent numbers.")
    return ComposedPost(
        platform="reddit", campaign_id=draft.campaign_id, niche=draft.niche,
        date_iso=draft.date_iso, topic=topic, source_platform=src, body=body,
        title=title, char_limit=PLATFORM_LIMITS["reddit_body"],
        operator_notes=tuple(notes), alt_hooks=alt_hooks,
    )


def compose_for_platform(draft: PostDraft, niche_content=None, platform: str | None = None):
    """Dispatch to the right composer. Defaults to the draft's native target.

    Returns an XPost (twitter) or a ComposedPost (linkedin/reddit). Any other
    platform falls back to an X thread, since X is the operator's primary account.
    """
    plat = (platform or draft.target_platform or "twitter").lower()
    if plat == "linkedin":
        return compose_linkedin_post(draft, niche_content)
    if plat == "reddit":
        return compose_reddit_post(draft, niche_content)
    return compose_x_thread(draft, niche_content)
