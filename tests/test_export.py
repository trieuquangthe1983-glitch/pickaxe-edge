"""Tests for export helpers (CSV + PDF)."""

from __future__ import annotations

import csv
import io
from datetime import date

import pytest

from core.content_calendar import build_calendar
from core.export import (
    calendar_to_csv,
    markdown_to_pdf_bytes,
    opportunities_to_csv,
    pack_to_csv_bundle,
)
from core.types import ArbitrageOpportunity
from core.vertical_pack import build_pack
from data.crypto_trading_pack import CRYPTO_TRADING_CONTENT
from data.sources import get_signals


def _make_opps():
    return [
        ArbitrageOpportunity(
            topic="t1", source_platform="reddit", target_platform="linkedin",
            demand_at_source=0.7, supply_at_target=2,
            score=0.5, difficulty=0.3, rationale="r,with,commas",
        ),
        ArbitrageOpportunity(
            topic="t2", source_platform="twitter", target_platform="tiktok",
            demand_at_source=0.8, supply_at_target=1,
            score=0.6, difficulty=0.2, rationale='r"quoted"',
        ),
    ]


def test_opportunities_to_csv_round_trip():
    csv_text = opportunities_to_csv(_make_opps())
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = list(reader)
    assert len(rows) == 2
    assert rows[0]["topic"] == "t1"
    assert rows[0]["target_platform"] == "linkedin"
    assert rows[1]["rationale"] == 'r"quoted"'


def test_calendar_to_csv_has_correct_header_and_rows():
    cal = build_calendar(
        _make_opps(), CRYPTO_TRADING_CONTENT,
        start_date=date(2026, 1, 5), days=7,
    )
    text = calendar_to_csv(cal)
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    assert rows
    assert "hook" in reader.fieldnames
    assert "estimated_minutes" in reader.fieldnames


def test_pack_to_csv_bundle_includes_opportunities_and_calendar():
    signals = get_signals("crypto_trading")
    pack = build_pack(
        CRYPTO_TRADING_CONTENT, signals,
        now=date(2026, 5, 1), validity_days=30,
    )
    bundle = pack_to_csv_bundle(pack)
    assert "crypto_trading_opportunities.csv" in bundle
    assert "crypto_trading_calendar.csv" in bundle
    # Sanity: each CSV is parseable
    for filename, text in bundle.items():
        rows = list(csv.reader(io.StringIO(text)))
        assert len(rows) >= 2, f"{filename} should have header + data"


def test_markdown_to_pdf_returns_bytes_starting_with_pdf_magic():
    pytest.importorskip("fpdf")
    out = markdown_to_pdf_bytes("# Title\n\nHello world\n", title="Test")
    assert isinstance(out, bytes)
    assert out[:4] == b"%PDF"


def test_pdf_handles_unicode_arrows():
    """Sanity check: unicode characters should not crash the renderer."""
    pytest.importorskip("fpdf")
    md = "Source -> Target. Quote: “hello”. Bullet: • item"
    out = markdown_to_pdf_bytes(md)
    assert out[:4] == b"%PDF"


def test_pdf_renders_a_full_pack():
    pytest.importorskip("fpdf")
    signals = get_signals("crypto_trading")
    pack = build_pack(
        CRYPTO_TRADING_CONTENT, signals,
        now=date(2026, 5, 1), validity_days=30,
    )
    from core.vertical_pack import render_pack_markdown
    md = render_pack_markdown(pack)
    out = markdown_to_pdf_bytes(md, title=pack.title)
    assert out[:4] == b"%PDF"
    # Reasonable lower bound on size for a 3000+ word pack
    assert len(out) > 10_000
