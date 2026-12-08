"""A fictional maintenance shift at North Ridge, so the desk is not empty.

Duties sit on a machine. Times are relative to the site clock, so tomorrow
still shows an overdue chock on the 793F and a hose job due at shift start.
"""

from datetime import datetime, time, timedelta

from app.domain.models import Category, Criterion, Priority, Safety, Status, TaskIn
from app.services.tasks import TaskService


def _at(now: datetime, *, days: int, hour: int, minute: int = 0) -> datetime:
    day = (now + timedelta(days=days)).date()
    return datetime.combine(day, time(hour, minute), tzinfo=now.tzinfo)


def seed_board(service: TaskService, now: datetime) -> None:
    samples = [
        TaskIn(
            title="Replace the missing wheel chock",
            notes="Called in on the radio. The 793F was parked on grade at park-up 2.",
            priority=Priority.critical,
            category=Category.safety,
            criterion=Criterion.safety,
            safety=Safety.live_risk,
            reason="A missing wheel chock on grade is an immediate safety threat.",
            location="Park-up 2",
            asset="793F",
            due_at=now - timedelta(minutes=40),
        ),
        TaskIn(
            title="Inspect brakes, pull to the left",
            notes="Reported on the ramp out of bench 4. Hold the truck out of the circuit.",
            priority=Priority.high,
            category=Category.maintenance,
            criterion=Criterion.safety,
            safety=Safety.live_risk,
            reason="Brakes pulling left are a live risk. The truck must be attended now.",
            location="Bench 4",
            asset="793F",
            due_at=now + timedelta(hours=3),
        ),
        TaskIn(
            title="Check steering accumulator pressure",
            notes="Night shift heard the alarm once and cleared it. Confirm it stays down.",
            priority=Priority.medium,
            category=Category.maintenance,
            location="Workshop",
            asset="793F",
            due_at=_at(now, days=1, hour=7),
        ),
        TaskIn(
            title="Replace the hydraulic hose on the stick",
            notes="EX3600 is leaking. The workshop has the hose.",
            priority=Priority.high,
            category=Category.maintenance,
            location="Workshop",
            asset="SH-02",
            due_at=_at(now, days=1, hour=7),
        ),
        TaskIn(
            title="Inspect bucket teeth before day shift",
            priority=Priority.medium,
            category=Category.maintenance,
            location="Bench 2",
            asset="SH-02",
            due_at=now + timedelta(hours=5),
        ),
        TaskIn(
            title="Clear the blocked spray nozzles",
            notes="Dust suppression was short on haul road 2.",
            priority=Priority.medium,
            category=Category.maintenance,
            location="Haul road 2",
            asset="WT-7",
            due_at=now + timedelta(hours=6),
        ),
        TaskIn(
            title="Refuel",
            status=Status.done,
            priority=Priority.low,
            category=Category.maintenance,
            location="Workshop",
            asset="WT-7",
            due_at=now - timedelta(hours=6),
        ),
        TaskIn(
            title="Measure mouldboard edge wear",
            priority=Priority.low,
            category=Category.maintenance,
            location="Pit north",
            asset="GR-04",
            due_at=now + timedelta(days=2),
        ),
        TaskIn(
            title="Prestart walk-around",
            status=Status.done,
            priority=Priority.medium,
            category=Category.safety,
            location="Park-up 1",
            asset="GR-04",
            due_at=now - timedelta(hours=5),
        ),
    ]
    for item in samples:
        service.create(item, now=now)
