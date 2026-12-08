"""Map old desk nicknames onto OP company numbers once the fleet exists."""

from __future__ import annotations

from app.domain.assets import Asset
from app.db.repository import TaskRepository


# Seed-era codes → preferred OP unit on the North Ridge register.
_CANONICAL = {
    "793F": "OP20181201",
    "SH-02": "OP20160508",
    "EX3600": "OP20160508",
    "WT-7": "OP20180930",
    "WT-777": "OP20180930",
    "GR-04": "OP20150822",
    "16M": "OP20150822",
    "PC8000": "OP20170411",
    "MD6420": "OP20210615",
    "930E": "OP20203344",
}


def remap_legacy_task_assets(repo: TaskRepository, fleet: list[Asset]) -> int:
    ids = {unit.id.upper() for unit in fleet}
    mapping = {
        old: new
        for old, new in _CANONICAL.items()
        if new.upper() in ids
    }
    if not mapping:
        return 0
    return repo.remap_task_assets(mapping)
