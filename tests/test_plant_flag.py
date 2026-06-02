"""PLANT FLAG generator tests."""

from datetime import date

import pytest

from core.plant_flag import (
    AngleSpec,
    build_plant_flag,
    render_plant_flag_markdown,
)

START = date(2026, 5, 23)


def _angles(n=14):
    return [
        AngleSpec(angle=f"angle {i}", title=f"Title {i}",
                  outline=(f"point {i}a", f"point {i}b", f"point {i}c"))
        for i in range(1, n + 1)
    ]


def test_builds_14_days_by_default():
    plan = build_plant_flag(
        topic="perp basis decay", platform="reddit", target="r/CryptoCurrency",
        angles=_angles(), start_date=START,
    )
    assert len(plan.days) == 14
    assert plan.days[0].day == 1
    assert plan.days[-1].day == 14


def test_dates_are_consecutive():
    plan = build_plant_flag(
        topic="t", platform="reddit", target="r/x", angles=_angles(), start_date=START,
    )
    assert plan.days[0].date_iso == "2026-05-23"
    assert plan.days[1].date_iso == "2026-05-24"
    assert plan.days[13].date_iso == "2026-06-05"


def test_angles_cycle_when_fewer_than_days():
    plan = build_plant_flag(
        topic="t", platform="reddit", target="r/x",
        angles=_angles(3), start_date=START, days=7,
    )
    # day 1 and day 4 reuse angle 1
    assert plan.days[0].angle == plan.days[3].angle
    assert plan.days[0].title == "Title 1"


def test_empty_angles_raises():
    with pytest.raises(ValueError):
        build_plant_flag(topic="t", platform="reddit", target="r/x", angles=[])


def test_day7_and_day14_have_review_measures():
    plan = build_plant_flag(
        topic="t", platform="reddit", target="r/x", angles=_angles(), start_date=START,
    )
    assert "learner" in plan.days[6].measure  # day 7
    assert "totals" in plan.days[13].measure  # day 14


def test_day1_note_is_warmup():
    plan = build_plant_flag(
        topic="t", platform="reddit", target="r/x", angles=_angles(), start_date=START,
    )
    assert "WARM UP" in plan.days[0].operator_note


def test_exit_checklist_present():
    plan = build_plant_flag(
        topic="t", platform="reddit", target="r/x", angles=_angles(), start_date=START,
    )
    assert len(plan.exit_checklist) >= 4


def test_render_markdown_contains_all_days_and_checklist():
    plan = build_plant_flag(
        topic="perp basis decay", platform="reddit", target="r/CryptoCurrency",
        angles=_angles(), start_date=START,
    )
    md = render_plant_flag_markdown(plan)
    assert "PLANT FLAG" in md
    assert "perp basis decay" in md
    assert "r/CryptoCurrency" in md
    for d in range(1, 15):
        assert f"Day {d} (" in md
    assert "Phase-exit checklist" in md
    assert "BUILD CADENCE" in md


def test_render_warns_about_subreddit_rules():
    plan = build_plant_flag(
        topic="t", platform="reddit", target="r/x", angles=_angles(), start_date=START,
    )
    md = render_plant_flag_markdown(plan)
    assert "rules" in md.lower()
    assert "external links" in md.lower()
