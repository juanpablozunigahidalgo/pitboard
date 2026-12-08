"""The rules net, with the clock frozen so 'before 6am' means one instant."""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.models import Category, Priority, Source, Status
from app.llm.fallback import rules_capture

NOW = datetime(2026, 12, 8, 15, 30, tzinfo=ZoneInfo("Australia/Perth"))
PERTH = ZoneInfo("Australia/Perth")


def test_radio_note_becomes_a_reviewable_brake_job():
    note = (
        "Night shift, get the 793F on bench 3 looked at, brakes pulling left, "
        "before 6am, safety critical."
    )
    draft = rules_capture(note, NOW)

    assert draft.title.startswith("Get the 793F")
    assert draft.priority == Priority.critical
    assert draft.category == Category.maintenance
    assert draft.asset == "793F"
    assert draft.location == "Bench 3"
    assert draft.due_at == datetime(2026, 12, 9, 6, 0, tzinfo=PERTH)
    assert draft.needs_review is True
    assert draft.status == Status.open
    assert draft.source == Source.capture
    notes = draft.notes or ""
    assert "Time: before 6am" in notes
    assert "Machine: 793F" in notes
    assert "brakes pulling left" in notes.lower()
    assert "Safety: safety critical" in notes
    assert draft.criterion.value == "safety"
    assert draft.safety.value == "live_risk"
    assert "safety threat" in (draft.reason or "")


def test_a_cab_fault_waits_for_the_next_window():
    draft = rules_capture("WT-7 cab air conditioning is weak", NOW)
    assert draft.priority == Priority.medium
    assert "planned window" in (draft.reason or "")


def test_an_excerpt_supplies_a_guide_only_when_it_mentions_the_fault():
    excerpt = "793F service brakes\nAllow 2 hours to inspect the callipers."
    draft = rules_capture("793F brakes pulling left", NOW, excerpt)
    assert draft.priority == Priority.critical
    assert draft.guide_heading == "793F service brakes"
    assert draft.estimate_hours == 2.0
    silent = rules_capture("793F brakes pulling left", NOW, "Tyre pressure chart")
    assert silent.guide is None
    assert silent.estimate_hours is None


def test_six_am_still_today_when_the_shift_has_not_reached_it():
    early = datetime(2026, 12, 8, 5, 0, tzinfo=PERTH)
    draft = rules_capture("Inspect the belts before 6am", early)
    assert draft.due_at == datetime(2026, 12, 8, 6, 0, tzinfo=PERTH)


def test_relative_days_and_clock_times():
    tomorrow = rules_capture("Sample the tailings tomorrow at noon", NOW)
    assert tomorrow.category == Category.environment
    assert tomorrow.due_at == datetime(2026, 12, 9, 12, 0, tzinfo=PERTH)

    monday = rules_capture("Audit the workshop next Monday", NOW)
    assert monday.category == Category.compliance
    assert monday.location == "Workshop"
    assert monday.due_at == datetime(2026, 12, 14, 7, 0, tzinfo=PERTH)

    later_today = rules_capture("Refuel at 4pm", NOW)
    assert later_today.due_at == datetime(2026, 12, 8, 16, 0, tzinfo=PERTH)

    rolled = rules_capture("Call the pit at 2pm", NOW)
    assert rolled.due_at == datetime(2026, 12, 9, 14, 0, tzinfo=PERTH)


def test_a_permit_number_is_not_an_asset():
    draft = rules_capture("Close permit PTW-1844 at the plant tomorrow", NOW)
    assert draft.asset is None
    assert draft.category == Category.compliance
    assert draft.location == "Plant"
    assert draft.due_at == datetime(2026, 12, 9, 7, 0, tzinfo=PERTH)


def test_equipment_ids_and_a_safety_only_note():
    machine = rules_capture("Hydraulic leak on EX3600 in the workshop", NOW)
    assert machine.asset == "EX3600"
    assert machine.category == Category.maintenance
    assert machine.location == "Workshop"

    shovel = rules_capture("Hose on SH-02", NOW)
    assert shovel.asset == "SH-02"

    safety = rules_capture("safety critical chock missing at park-up 2", NOW)
    assert safety.priority == Priority.critical
    assert safety.category == Category.safety
    assert safety.location == "Park-up 2"


def test_a_note_with_no_time_stays_undated():
    draft = rules_capture("Check the radio", NOW)
    assert draft.due_at is None
    assert draft.category == Category.uncategorized
    assert draft.priority == Priority.medium
    assert draft.needs_review is True
