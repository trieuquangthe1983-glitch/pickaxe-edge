"""Weekly review — compose the learner's findings into an emailable digest.

Pure composition (no I/O): takes a campaign's items_with_outcomes rows + the
campaign meta, runs the learner, and renders a plain-text email body plus a
subject line. The script `scripts/weekly_review.py` wires this to Resend (the
same email provider already configured for the Gumroad webhook).
"""

from __future__ import annotations

from datetime import date

from .learner import LearningReport, evaluate


def _bar(value: float, max_value: float, width: int = 20) -> str:
    if max_value <= 0:
        return ""
    filled = int(round(value / max_value * width))
    return "#" * filled + "-" * (width - filled)


def compose_subject(niche: str, report: LearningReport, week_of: date) -> str:
    if report.has_signal and report.by_platform:
        top = report.by_platform[0]
        return (
            f"[PICKAXE dig] {niche} · week of {week_of.isoformat()} · "
            f"best: {top.key} ({top.avg_engagement_rate}/1k) · "
            f"followers {report.total_followers_delta:+d}"
        )
    return (
        f"[PICKAXE dig] {niche} · week of {week_of.isoformat()} · "
        f"{report.n_posted} posts logged · keep shipping"
    )


def compose_body(
    *,
    niche: str,
    campaign_id: str,
    report: LearningReport,
    week_of: date,
    phase_name: str | None = None,
    app_url: str = "",
) -> str:
    lines = [
        f"PICKAXE-EDGE weekly dig review",
        f"Niche: {niche}   Campaign: {campaign_id}",
        f"Week of: {week_of.isoformat()}" + (f"   Phase: {phase_name}" if phase_name else ""),
        "=" * 60,
        "",
        f"Posts logged:        {report.n_posted}",
        f"Posts with outcomes: {report.n_with_outcomes}",
        f"Baseline eng/1k:     {report.baseline_engagement_rate}",
        f"Net followers:       {report.total_followers_delta:+d}",
        "",
        "WHAT TO DO NEXT WEEK",
        "-" * 60,
    ]
    for r in report.recommendations:
        lines.append(f"  * {r}")
    lines.append("")

    if report.by_platform:
        lines.append("BY PLATFORM (engagement / 1k impressions)")
        lines.append("-" * 60)
        top = max((s.avg_engagement_rate for s in report.by_platform), default=0.0)
        for s in report.by_platform:
            bar = _bar(s.avg_engagement_rate, top)
            lines.append(
                f"  {s.key:10} {s.avg_engagement_rate:7.1f}  {bar}  "
                f"[{s.verdict}] ({s.n_posts}p, {s.total_followers_delta:+d}f)"
            )
        lines.append("")

    if report.by_format:
        lines.append("BY FORMAT")
        lines.append("-" * 60)
        for s in report.by_format:
            lines.append(f"  {s.key:14} {s.avg_engagement_rate:7.1f}  [{s.verdict}]")
        lines.append("")

    if app_url:
        lines += [
            "Full dashboard:",
            f"  {app_url}/Self_Mining",
            "",
        ]
    lines += [
        "-" * 60,
        "Reply to this email with notes-to-self; they won't go anywhere, but "
        "writing the week's lesson down is the highest-ROI 2 minutes you'll spend.",
    ]
    return "\n".join(lines)


def build_review(
    rows,
    *,
    niche: str,
    campaign_id: str,
    week_of: date,
    phase_name: str | None = None,
    app_url: str = "",
) -> tuple[str, str]:
    """Convenience: run the learner and return (subject, body)."""
    report = evaluate(rows, campaign_id=campaign_id, phase_name=phase_name)
    subject = compose_subject(niche, report, week_of)
    body = compose_body(
        niche=niche, campaign_id=campaign_id, report=report,
        week_of=week_of, phase_name=phase_name, app_url=app_url,
    )
    return subject, body
