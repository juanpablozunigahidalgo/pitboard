"""A fictional day at North Ridge, so the desk is not empty on first launch.

Times are relative to the site clock. Re-opening the app tomorrow still shows
an overdue chock and a brake inspection due this shift.
"""

from datetime import datetime, time, timedelta

from app.domain.models import Category, Priority, Status, TaskIn
from app.services.tasks import TaskService


def _at(now: datetime, *, days: int, hour: int, minute: int = 0) -> datetime:
    day = (now + timedelta(days=days)).date()
    return datetime.combine(day, time(hour, minute), tzinfo=now.tzinfo)


def seed_board(service: TaskService, now: datetime) -> None:
    samples = [
        TaskIn(
            title="Replace the missing wheel chock at park-up 2",
            notes="Called in on the radio at shift start. The truck was parked on grade.",
            priority=Priority.critical,
            category=Category.safety,
            location="Park-up 2",
            due_at=now - timedelta(minutes=40),
        ),
        TaskIn(
            title="Inspect 793F brakes, pull to the left",
            notes="Reported on the ramp out of bench 4. Hold the truck out of the circuit.",
            priority=Priority.high,
            category=Category.maintenance,
            location="Bench 4",
            asset="793F",
            due_at=now + timedelta(hours=3),
        ),
        TaskIn(
            title="Replace the hydraulic hose on shovel SH-02",
            notes="EX3600 is leaking at the stick. Workshop has the hose.",
            priority=Priority.high,
            category=Category.maintenance,
            location="Workshop",
            asset="SH-02",
            due_at=_at(now, days=1, hour=7),
        ),
        TaskIn(
            title="Run dust suppression on haul road 2",
            priority=Priority.medium,
            category=Category.environment,
            location="Haul road 2",
            due_at=now + timedelta(hours=5),
        ),
        TaskIn(
            title="Close permit PTW-1844 for the conveyor isolation",
            notes="Night shift left the permit open. Plant supervisor needs it signed off.",
            priority=Priority.high,
            category=Category.compliance,
            location="Plant",
            due_at=_at(now, days=1, hour=16),
        ),
        TaskIn(
            title="Confirm the dig plan for pit north",
            priority=Priority.medium,
            category=Category.production,
            location="Pit north",
            due_at=_at(now, days=1, hour=6, minute=30),
        ),
        TaskIn(
            title="Sample the tailings return water",
            priority=Priority.low,
            category=Category.environment,
            due_at=now + timedelta(days=2),
        ),
        TaskIn(
            title="Walk ramp 3 before the first load",
            status=Status.done,
            priority=Priority.medium,
            category=Category.safety,
            location="Ramp 3",
            due_at=now - timedelta(hours=5),
        ),
        TaskIn(
            title="Refuel water truck WT-7",
            status=Status.done,
            priority=Priority.low,
            category=Category.maintenance,
            location="Workshop",
            asset="WT-7",
            due_at=now - timedelta(hours=6),
        ),
    ]
    for item in samples:
        service.create(item, now=now)
