"""Starter haul fleet for North Ridge — real mining models, OP equipment numbers.

Equipment number = OP + year manufactured + 4-digit internal serial.
Example: OP20203344
"""

from __future__ import annotations

from app.domain.assets import EQUIPMENT_NUMBER, AssetIn, AssetSpecs
from app.services.assets import AssetService

FLEET = [
    AssetIn(
        id="OP20181201",
        model_name="Cat 793F",
        kind="Haul truck",
        manufacturer="Caterpillar",
        description="Primary ore haul. Park-up 1 and 2.",
        specs=AssetSpecs(
            year_manufactured=2018,
            payload_tonnes=226,
            gross_power_kw=1976,
            empty_weight_kg=167_833,
            max_speed_kmh=60,
            fuel="diesel",
            drive="mechanical",
            tire_or_undercarriage="59/80R63",
            notes="Ultra-class rigid frame dump truck.",
        ),
    ),
    AssetIn(
        id="OP20191202",
        model_name="Cat 793F",
        kind="Haul truck",
        manufacturer="Caterpillar",
        description="Second 793F on the north circuit.",
        specs=AssetSpecs(
            year_manufactured=2019,
            payload_tonnes=226,
            gross_power_kw=1976,
            empty_weight_kg=167_833,
            max_speed_kmh=60,
            fuel="diesel",
            drive="mechanical",
            tire_or_undercarriage="59/80R63",
            notes="Ultra-class rigid frame dump truck.",
        ),
    ),
    AssetIn(
        id="OP20203344",
        model_name="Komatsu 930E-5",
        kind="Haul truck",
        manufacturer="Komatsu",
        description="Electric-drive waste haul on the south ramp.",
        specs=AssetSpecs(
            year_manufactured=2020,
            payload_tonnes=290,
            gross_power_kw=2014,
            empty_weight_kg=210_000,
            max_speed_kmh=64,
            fuel="diesel-electric",
            drive="AC electric",
            tire_or_undercarriage="59/80R63",
            notes="Ultra-class electric drive truck.",
        ),
    ),
    AssetIn(
        id="OP20170411",
        model_name="Komatsu PC8000-6",
        kind="Hydraulic shovel",
        manufacturer="Komatsu",
        description="Loading shovel on bench 2.",
        specs=AssetSpecs(
            year_manufactured=2017,
            payload_tonnes=None,
            bucket_m3=42,
            gross_power_kw=3000,
            empty_weight_kg=710_000,
            max_speed_kmh=2.4,
            fuel="diesel",
            drive="hydraulic crawler",
            tire_or_undercarriage="crawler tracks",
            notes="Face shovel / backhoe capable.",
        ),
    ),
    AssetIn(
        id="OP20160508",
        model_name="Hitachi EX3600-6",
        kind="Hydraulic excavator",
        manufacturer="Hitachi",
        description="Loading EX3600 on the west face.",
        specs=AssetSpecs(
            year_manufactured=2016,
            payload_tonnes=None,
            bucket_m3=22,
            gross_power_kw=1450,
            empty_weight_kg=359_000,
            max_speed_kmh=2.5,
            fuel="diesel",
            drive="hydraulic crawler",
            tire_or_undercarriage="crawler tracks",
            notes="Mining-class excavator.",
        ),
    ),
    AssetIn(
        id="OP20210615",
        model_name="Cat MD6420",
        kind="Blast-hole drill",
        manufacturer="Caterpillar",
        description="Production drill on bench 4.",
        specs=AssetSpecs(
            year_manufactured=2021,
            payload_tonnes=None,
            bucket_m3=None,
            gross_power_kw=708,
            empty_weight_kg=95_000,
            max_speed_kmh=3.2,
            fuel="diesel",
            drive="crawler",
            tire_or_undercarriage="crawler tracks",
            notes="Rotary blasthole drill. Hole diameter ~270–311 mm.",
        ),
    ),
    AssetIn(
        id="OP20150822",
        model_name="Cat 16M",
        kind="Motor grader",
        manufacturer="Caterpillar",
        description="Haul-road grade and windrow work.",
        specs=AssetSpecs(
            year_manufactured=2015,
            payload_tonnes=None,
            bucket_m3=None,
            gross_power_kw=216,
            empty_weight_kg=27_200,
            max_speed_kmh=53,
            fuel="diesel",
            drive="articulated",
            tire_or_undercarriage="23.5R25",
            notes="Mining motor grader for road maintenance.",
        ),
    ),
    AssetIn(
        id="OP20180930",
        model_name="Cat 777 water cart",
        kind="Water cart",
        manufacturer="Caterpillar",
        description="Dust suppression on haul road 2.",
        specs=AssetSpecs(
            year_manufactured=2018,
            payload_tonnes=90,
            bucket_m3=None,
            gross_power_kw=758,
            empty_weight_kg=72_500,
            max_speed_kmh=67,
            fuel="diesel",
            drive="mechanical",
            tire_or_undercarriage="27.00R49",
            notes="777 chassis with water tank and spray bars. Capacity ~90,000 L class.",
        ),
    ),
]


def seed_fleet(service: AssetService) -> None:
    for unit in FLEET:
        service.create(unit)


def ensure_op_fleet(service: AssetService) -> None:
    """Seed when empty, or replace legacy model-code ids with OP numbers."""
    current = service.list_assets()
    if not current:
        seed_fleet(service)
        return
    if all(EQUIPMENT_NUMBER.match(unit.id) for unit in current):
        return
    for unit in current:
        service.delete(unit.id)
    seed_fleet(service)
