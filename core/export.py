"""Export helpers: CSV + PDF rendering for packs and reports.

CSV is for buyers who prefer spreadsheet workflows; PDF is for the higher
service tiers ($500 / $2k) where Markdown looks like a draft instead of a
deliverable.

PDF rendering uses fpdf2 — pure Python, no system deps, works on Streamlit
Cloud. The renderer is deliberately minimal: it does NOT parse Markdown
fully; it emits each line as plain text. Tables show up as monospaced rows.
This trades typographic fidelity for portability — if a client demands
pretty PDFs, fall back to a Word doc via the docx skill.
"""

from __future__ import annotations

import csv
import io
from typing import Iterable

from .types import ArbitrageOpportunity
from .content_calendar import ContentCalendar
from .vertical_pack import VerticalPack


def opportunities_to_csv(opps: Iterable[ArbitrageOpportunity]) -> str:
    """Render opportunities as a CSV string (RFC 4180-style)."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "topic", "source_platform", "target_platform",
        "demand_at_source", "supply_at_target",
        "score", "difficulty", "expected_value", "rationale",
    ])
    for o in opps:
        writer.writerow([
            o.topic, o.source_platform, o.target_platform,
            o.demand_at_source, o.supply_at_target,
            o.score, o.difficulty, round(o.expected_value, 4),
            o.rationale,
        ])
    return buf.getvalue()


def calendar_to_csv(calendar: ContentCalendar) -> str:
    """Render the 30-day calendar as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "day", "date", "weekday", "target_platform", "source_platform",
        "topic", "target_format", "hook", "cta", "estimated_minutes", "notes",
    ])
    for e in calendar.entries:
        writer.writerow([
            e.day, e.date_iso, e.weekday, e.target_platform, e.source_platform,
            e.topic, e.target_format, e.hook, e.cta, e.estimated_minutes, e.notes,
        ])
    return buf.getvalue()


def pack_to_csv_bundle(pack: VerticalPack) -> dict[str, str]:
    """Return a dict of filename -> CSV string for the pack's exportable tables."""
    out = {
        f"{pack.niche}_opportunities.csv":
            opportunities_to_csv(pack.arbitrage_opportunities),
    }
    if pack.calendar is not None:
        out[f"{pack.niche}_calendar.csv"] = calendar_to_csv(pack.calendar)
    return out


# ---------------- PDF ----------------

# fpdf2 is lazily imported so test runs without the dep can still import
# this module — the test for PDF skips if fpdf2 missing.
def _require_fpdf():
    try:
        from fpdf import FPDF  # type: ignore[import-not-found]
        return FPDF
    except ImportError as e:
        raise ImportError(
            "PDF export requires fpdf2. Install with: pip install fpdf2"
        ) from e


def _sanitize_for_latin1(text: str) -> str:
    """fpdf2's default core fonts only support latin-1. Replace common Unicode."""
    replacements = {
        "—": "-", "–": "-", "•": "-", "‒": "-",
        "“": '"', "”": '"', "’": "'", "‘": "'",
        "→": "->", "←": "<-", "⇒": "=>", "⇐": "<=",
        "…": "...", "·": "-", "✓": "v", "✗": "x",
        "•": "-",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Drop anything still non-latin1.
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _hard_wrap(line: str, max_chars: int = 110) -> list[str]:
    """Hard-break lines that contain runs of non-whitespace longer than
    `max_chars` — fpdf2 cannot wrap mid-word and will error on unbreakable rows.
    """
    if len(line) <= max_chars:
        return [line]
    out: list[str] = []
    while len(line) > max_chars:
        # Prefer breaking at last whitespace within the window.
        cut = line.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
        out.append(line[:cut])
        line = line[cut:].lstrip()
    if line:
        out.append(line)
    return out


def markdown_to_pdf_bytes(
    md_text: str,
    *,
    title: str = "PICKAXE-EDGE",
) -> bytes:
    """Render Markdown source as a plain-text PDF.

    Not a Markdown parser — emits each line in monospace at a fixed size.
    Tables render as fixed-width rows. Good enough for client deliverables
    where the spreadsheet/data is what matters; if you need real typography,
    convert to .docx instead.
    """
    FPDF = _require_fpdf()
    pdf = FPDF(orientation="L", unit="mm", format="A4")   # landscape: more room for tables
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", size=14)
    pdf.cell(0, 10, _sanitize_for_latin1(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Courier", size=8)
    for raw_line in md_text.splitlines():
        line = _sanitize_for_latin1(raw_line)
        if not line.strip():
            pdf.ln(2)
            continue
        for chunk in _hard_wrap(line, max_chars=110):
            pdf.multi_cell(0, 4, chunk, new_x="LMARGIN", new_y="NEXT")
    out = pdf.output()
    return bytes(out)
