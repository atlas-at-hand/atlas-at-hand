"""Today's buildings of St. Louis, East St. Louis and the towns around the mounds, with the years they were built.

Outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from pictures,
because OpenStreetMap has few of the houses here. A building without a year takes one by rule: the year the towns
reached its ground, drawn by hand for twelve dates, comes first, then the growth of the built-up ground that satellites
saw since 1975, then its floors and use. The city's own table of building years was not used, since its server does not
answer automated requests. The rules can be wrong by decades for a single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.baghdad.modern import outlines as joined
from atlas.derivations.cahokia.fabric import at_missouri
from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, Outline, dice, number, started
from atlas.derivations.edinburgh.modern import reached_years
from atlas.importers.osm import Feature

SOURCE_ID = "overture-cahokia-2026"
# Garages on the alleys and sheds are left out: square metres near the middle of the two cities, and beyond this many
# metres from the river front, where the files would grow too large.
SMALLEST, FAR = (62, 82), 6_500
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 40
# Metres from which a building without a year counts as one of the towers of the 1960s and later. The older ones are landmarks.
HIGH = 58
LATE = {"theatre", "cinema", "hotel", "office", "commercial", "school", "hospital", "university", "college", "public", "civic", "government", "parking"}
# Years, as (share, first, last), in the parts of the cities that were rebuilt most.
RULES = {
    "downtown": ((0.12, 1850, 1885), (0.38, 1885, 1931), (0.25, 1950, 1985), (0.25, 1985, 2023)),
    "south": ((0.35, 1862, 1892), (0.42, 1892, 1925), (0.23, 1950, 2022)),
    "north": ((0.18, 1865, 1892), (0.42, 1892, 1925), (0.4, 1950, 2022)),
    "eastside": ((0.4, 1890, 1928), (0.25, 1928, 1960), (0.35, 1960, 2022)),
}


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but garages, sheds and the landmarks'."""
    front = shapely.Point(place.spot([38.6270, -90.1800]))
    return [o for o in joined(data_dir, features, taken, SOURCE_ID) if o.shape.area >= SMALLEST[int(o.middle.distance(front) > FAR)]]


def _by_zone(zone: str, rng: np.random.Generator) -> int:
    throw, total = rng.random(), 0.0
    for share, first, last in RULES[zone]:
        total += share
        if throw < total:
            break
    return int(rng.integers(first, last))


def buildings(rows: list[Outline], data_dir: Path, zones: dict, growth, last: int, blocks: list[shapely.Polygon]) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    towns = reached_years(rows, growth, list(blocks))
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    out = []
    for row, drawn, usual, town in zip(rows, seen.tolist(), mean.tolist(), towns, strict=True):
        own = dice(row.name)
        use, area = row.tags["building"], row.shape.area
        levels = number(row.tags.get("building:levels"))
        zone = next((name for name in RULES if zones[name].contains(row.middle)), None)
        year = started(row.tags, own)
        if year is None:
            if max(number(row.tags.get("height")) or 0, (levels or 0) * 3.5) > HIGH:
                year = int(own.triangular(1960, 1970, 2005))
            elif use in HALLS or use in LATE or area > 1500:
                # Works, shops and schools: mostly of the last hundred years wherever they stand.
                year = drawn if drawn > SEEN else int(own.triangular(1895, 1965, 2022))
            elif zone is not None:
                year = _by_zone(zone, own)
            elif town is not None and town < last:
                # Most houses went up within a generation of the town reaching their ground; some came later.
                year = town + int(own.integers(0, 22)) if own.random() < 0.8 else int(own.integers(town + 22, 2022))
            elif drawn > SEEN:
                year = drawn
            else:
                year = int(own.triangular(1935, 1962, 1990))
            if town is not None and town > year:
                year = town + int(own.integers(0, 20))
        kind, height, roof = looks(row, year, usual, levels, zone, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if roof and area < 4000:
            building = roofed(building, roof)
            building.height = max(building.height - building.rise * 0.8, 2.6)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, zone: str | None, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, or 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    brick = at_missouri(row.shape)
    home = use in HOUSES or (area < 300 and use in ("yes", "residential") and zone != "downtown")
    guess = (usual or 6) * rng.uniform(0.8, 1.25)
    if zone == "downtown" and not home:
        guess = rng.triangular(8, 14, 34)
    height = levels * 3.5 + 1.5 if levels and levels < 90 else float(np.clip(guess, 3.5, 60))
    if tagged and 2 < tagged < 300 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35), 1.0
    if home:
        if year < 1935:
            # Two storeys of red brick west of the river, frame houses and bungalows east of it.
            if brick:
                return "redbrick", min(height, 10), 0.7 if rng.random() < 0.45 else 0.0
            return ("painted" if rng.random() < 0.65 else "redbrick"), min(height, 7.5), 0.6
        if year < 1980:
            return "semi", min(height, 6), 0.45
        return ("villa" if rng.random() < 0.5 else "semi"), min(height, 9), 0.5
    if height > TOWER:
        return ("glass" if year > 1978 else "slab" if year > 1950 else "portland"), height, 0.0
    if year < 1935 and zone is not None:
        return ("redbrick" if rng.random() < 0.7 else "victorian"), height, 0.0
    if use in HALLS or area > 2500:
        return ("redbrick" if year < 1935 else "hall"), height if levels else min(height, rng.uniform(6, 13)), 0.0
    if year < 1935:
        return "redbrick", height, 0.0
    return ("glass" if height > 24 and year > 1975 and rng.random() < 0.4 else "slab" if height > 20 else "flats"), height, 0.0
