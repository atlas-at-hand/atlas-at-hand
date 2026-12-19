"""Today's buildings of Kyiv, with the years they were built: Moscow's rules (moscow/modern.py), which fit a Soviet city.

Khreshchatyk and the streets beside it were blown up in 1941 and rebuilt after the war, so a house there without a year
of its own takes one from the years of rebuilding (`rebuilt` in content/kyiv/geography.yaml), and their look.
"""

from __future__ import annotations

from pathlib import Path

from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import Outline, dice, started
from atlas.derivations.moscow import modern
from atlas.derivations.moscow.modern import outlines

__all__ = ["buildings", "outlines"]


def buildings(rows: list[Outline], data_dir: Path, geography: dict) -> list[Building]:
    out = modern.buildings(rows, data_dir, geography)
    entry = geography["rebuilt"]
    area = prep(place.area(entry["area"]))
    first, last = (place.year(y) for y in entry["years"])
    for row, building in zip(rows, out, strict=True):
        if area.contains(row.middle) and started(row.tags, dice(row.name)) is None and building.start < first:
            building.start = int(dice(row.name + "rebuilt").integers(first, last + 1))
            if building.kind not in ("church", "hall"):
                building.kind = "stalinka"
    return out
