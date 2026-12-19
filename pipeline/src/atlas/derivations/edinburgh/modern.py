"""Today's buildings of Edinburgh, with the years they were built.

Outlines, and for some floors, heights and years, come from OpenStreetMap. A building without a year takes one by rule
from its part of the city: the Old Town has lands of the 17th and 18th centuries and many of the improvements after
1860, the First New Town was built from 1767 to about 1800, the Second New Town and the western one from 1802 to the
1830s and 1860s, and Leith's old town mostly in the 19th century. Elsewhere the year the town reached a place, drawn by
hand for eleven dates, comes first, then the growth of the built-up ground that satellites saw since 1975, then the
building's floors and use. The rules are estimates and can be wrong by decades for a single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres in the city of 1914 and beyond it. Far out the smallest houses are
# left out too, which keeps the city's files small.
SMALLEST = (25, 55)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 40
# Uses that came with the last century or so, wherever they stand.
LATE = {"theatre", "cinema", "hotel", "office", "commercial", "school", "hospital", "university", "college", "public", "civic", "government"}
ZONES = ("castle", "oldtown", "firstnewtown", "secondnewtown", "westend", "southside", "leith")
# Years, as (share, first, last), in each part of the city.
RULES = {
    "castle": ((0.6, 1700, 1800), (0.3, 1800, 1900), (0.1, 1900, 1990)),
    "oldtown": ((0.15, 1600, 1750), (0.25, 1750, 1860), (0.35, 1860, 1914), (0.1, 1920, 1975), (0.15, 1975, 2020)),
    "firstnewtown": ((0.65, 1768, 1800), (0.25, 1800, 1914), (0.1, 1920, 2015)),
    "secondnewtown": ((0.75, 1802, 1835), (0.15, 1835, 1914), (0.1, 1920, 2015)),
    "westend": ((0.6, 1814, 1860), (0.3, 1860, 1914), (0.1, 1920, 2015)),
    "southside": ((0.25, 1765, 1820), (0.4, 1820, 1914), (0.35, 1920, 2020)),
    "leith": ((0.15, 1600, 1800), (0.55, 1800, 1914), (0.1, 1920, 1970), (0.2, 1970, 2020)),
}


def outlines(features: list[Feature], taken: set[str], inner: shapely.Geometry) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    near = prep(inner)
    out = []
    for o in today.outlines(features, taken):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall", "ruins", "static_caravan", "houseboat"):
            continue
        if o.shape.area >= SMALLEST[0 if near.contains(o.middle) else 1]:
            out.append(o)
    return out


def _in_zone(zones: dict, at: shapely.Point) -> str | None:
    return next((name for name in ZONES if zones[name].contains(at)), None)


def _by_zone(zone: str, rng: np.random.Generator) -> int:
    throw, total = rng.random(), 0.0
    for share, first, last in RULES[zone]:
        total += share
        if throw < total:
            return int(rng.integers(first, last))
    return int(rng.integers(1975, 2020))


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors where the town came after 1965."""
    if use in HOUSES or (levels is not None and levels <= 2 and use in ("yes", "residential")):
        return int(rng.integers(1960, 1990)) if rng.random() < 0.5 else int(rng.integers(1990, 2022))
    if levels is not None and levels >= 9:
        # The tower blocks of the council estates.
        return int(rng.triangular(1960, 1966, 1978))
    return int(rng.triangular(1960, 1985, 2022))


def reached_years(rows: list[Outline], growth: Growth, blocks: list[shapely.Polygon]) -> list[int | None]:
    """The year the town reached each building: the year it reached the middle of its street block, so that the edges
    of the town follow its streets, or of its own place outside every block."""
    within = dict(zip(*shapely.STRtree(blocks).query([r.middle for r in rows], predicate="within").tolist(), strict=True)) if blocks else {}
    years = {j: growth.year(blocks[j].representative_point()) for j in sorted(set(within.values()))}
    return [years[within[i]] if i in within else growth.year(row.middle) for i, row in enumerate(rows)]


def buildings(rows: list[Outline], data_dir: Path, zones: dict, growth: Growth, last: int, blocks: list[shapely.Polygon] = ()) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    towns = reached_years(rows, growth, list(blocks))
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    out = []
    for row, drawn, usual, town in zip(rows, seen.tolist(), mean.tolist(), towns, strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        zone = _in_zone(zones, row.middle)
        year = started(tags, own)
        if year is None:
            reached = town
            if use in HALLS or use in LATE or row.shape.area > 2500 or (zone is None and row.shape.area > 1500):
                # Halls, shops, works and large blocks: mostly of the last century wherever they stand.
                year = drawn if drawn > SEEN else int(own.triangular(1880, 1965, 2022))
            elif zone is not None:
                year = _by_zone(zone, own)
            elif reached is not None and reached < last:
                # Most houses went up within a generation of the town reaching their ground; some came later.
                year = reached + int(own.integers(0, 30)) if own.random() < 0.75 else int(own.integers(reached + 30, 2022))
                if levels is not None and levels >= 9:
                    year = max(year, int(own.triangular(1960, 1966, 1978)))
            elif drawn > SEEN:
                year = drawn
            else:
                year = _by_floors(levels, use, own)
            if reached is not None and reached > year:
                year = reached + int(own.integers(0, 20))
        kind, height, roof = looks(row, year, usual, levels, zone, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if roof and row.shape.area < 4000:
            building = roofed(building, roof)
            building.height = max(building.height - building.rise * 0.8, 2.6)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, zone: str | None, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, or 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    home = use in HOUSES or (area < 160 and zone is None)
    guess = (usual or 8) * rng.uniform(0.8, 1.25)
    if zone in ("oldtown", "castle") and not home:
        guess = rng.uniform(15, 24)
    elif zone is not None and not home:
        guess = rng.uniform(13, 19)
    height = levels * 3.2 + 1.5 if levels and levels < 90 else float(np.clip(guess, 3.5, 60))
    if tagged and 2 < tagged < 300 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35), 1.0
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office")):
        return "hall", min(height, rng.uniform(7, 14)) if not levels else height, 0.0
    if home:
        if year < 1919:
            # Villas and cottages of sandstone.
            return "ashlar", min(height, 11), 0.7
        if year < 1945:
            return ("semi" if rng.random() < 0.6 else "villa"), min(height, 9), 0.7
        return ("semi" if rng.random() < 0.5 else "villa"), min(height, 9), 0.6 if rng.random() < 0.85 else 0.0
    if height > TOWER and year > 1985:
        return "glass", height, 0.0
    if year < 1767 and zone in ("oldtown", "castle", "leith"):
        return "harled", height, 0.65
    if year < 1919:
        return "ashlar", height, 0.5 if rng.random() < 0.85 else 0.0
    if year < 1945:
        return ("ashlar" if rng.random() < 0.4 else "flats"), height, 0.5 if rng.random() < 0.7 else 0.0
    if year < 1985:
        return ("slab" if height > 24 else "flats"), height, 0.0 if height > 12 or rng.random() < 0.5 else 0.45
    return ("glass" if height > 24 and rng.random() < 0.4 else "flats"), height, 0.0 if rng.random() < 0.6 else 0.4
