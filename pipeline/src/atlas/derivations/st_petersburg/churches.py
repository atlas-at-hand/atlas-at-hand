"""Today's lesser Orthodox churches of St Petersburg, drawn as Moscow's are (moscow/churches.py), with years of this city.

The city was founded in 1703, so a church of the old town without a year of its own is of the 18th or 19th century.
"""

from __future__ import annotations

from shapely.geometry.base import BaseGeometry

from atlas.derivations.city.ground import Ground
from atlas.derivations.city.today import Outline, dice
from atlas.derivations.moscow.churches import minor as moscow_minor


def minor(rows: list[Outline], heights: Ground, old: BaseGeometry, taken: BaseGeometry) -> tuple[list[dict], set[str], list[tuple]]:
    out, names, land = moscow_minor(rows, heights, old, taken)
    for entry in out:
        phase = entry["phases"][0]
        if phase["from"] < 1720:
            rng = dice(f"{entry['at'][0]},{entry['at'][1]}")
            phase["from"] = int(rng.integers(1740, 1910))
    # Their land, which keeps other houses off it, has the same years.
    fixed = []
    for (shape, _, end), entry in zip(land, out, strict=True):
        fixed.append((shape, entry["phases"][0]["from"], end))
    return out, names, fixed
