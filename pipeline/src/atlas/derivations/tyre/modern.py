"""Today's buildings of Tyre, with the years they were built.

The outlines come from OpenStreetMap, which has the city, the camps and the villages in full. Hardly any has a year, so hand-drawn outlines of the older town and the camps give it, and satellites elsewhere. Nobody has published which houses the wars destroyed under a
licence that the atlas can use. Some that the outlines still show may be gone.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

# In the old town most houses of today came after the first of these years and before the last. The share KEPT is older than that.
REBUILT, KEPT = (1875, 1955, 2000), 0.18
# One outline there can hold a whole block. Larger ones without a name are left out, so the old houses laid out by rule stay.
BLOCK = 1400
TOWER = 40


def outlines(features: list[Feature], taken: set[str], old: BaseGeometry) -> list[today.Outline]:
    rows = today.outlines(features, taken)
    shapely.prepare(old)
    return [r for r in rows if not (r.shape.area > BLOCK and set(r.tags) <= {"building"} and old.contains(r.middle))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1948) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=20)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    camps = [(prep(place.area(c["area"])), place.year(c["from"])) for c in geography["camps"]]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        camp = next((since for area, since in camps if area.contains(row.middle)), None)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1770, 1875))
        elif camp:
            # Blocks of cement took the place of the tents from the 1950s on, floor by floor, and the camps were rebuilt after 1982.
            year = max(camp + 4, int(own.triangular(1954, 1986, 2012)))
        else:
            year = later.year(row.middle) or drawn
            if year < 1965 and own.random() < 0.5:
                year = max(drawn, int(own.integers(1970, 2012)))
        kind, height = looks(row, year, usual, old=in_old, camp=camp is not None, rng=own)
        house = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(house, 0.38) if in_old and year < 1930 and own.random() < 0.4 else house)
    return out


def looks(row: today.Outline, year: int, usual: float, *, old: bool, camp: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    height = float(np.clip(round((usual or 6) * rng.uniform(0.85, 1.6) / 3.1), 1, 12)) * 3.1 + 0.8
    if area < 90:
        height = min(height, 7.0)
    if use == "greenhouse":
        return "glass", 3.4
    if use in CHURCHES:
        return "church", min(6 + area**0.5 * 0.35, 16)
    if use in HALLS or (area > 2000 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 40:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 150:
        height = tagged
    if old and year < 1940:
        return ("ashlar" if rng.random() < 0.6 else "whitewashed"), min(height, 8.5)
    if camp:
        return ("dusty" if rng.random() < 0.75 else "whitewashed"), min(height, 10.2)
    if old:
        return ("whitewashed" if rng.random() < 0.4 else "dusty"), min(height, 13.2)
    if height > TOWER:
        return "slab", height
    if use in HOUSES and height < 9:
        return "villa", height
    if height < 7.5:
        return ("dusty" if rng.random() < 0.6 else "villa"), height
    # Blocks of flats of three to twelve floors, plastered, with deep balconies.
    return ("polykatoikia" if rng.random() < 0.65 else "flats"), height
