"""Today's buildings around the Golden Gate, with the years they were built.

In San Francisco every building is the city's own outline of 2010 with its height, and the year of the assessor's roll for
its lot. The hall of records burned in 1906, so the roll gives 1900 for any older house. What was built after 2010 comes
from OpenStreetMap: buildings on ground where the city's map has none, and those that took the place of an older one. The
towns across the bay and the strait are OpenStreetMap's; they take their year from the map, from the hand-drawn growth of
the towns or from satellites (city/built.py), and their height from the map or from the mean of their hectare.

Houses that touch, are alike and stand far from the middle are joined into short rows, which keeps the city's folder small
(new_york/modern.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import Growth
from atlas.derivations.mexico_city.work import spread
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.new_york import modern as rows_of
from atlas.derivations.new_york.modern import House
from atlas.importers.osm import Feature
from atlas.importers.sf_buildings import Row

# Smaller outlines are sheds: near the middle and further out.
SMALLEST, SMALLEST_FAR = 24.0, 45.0
# The city's map shows it in this year.
MAPPED = 2010
# A lot built on after the map was drawn, or an outline of OpenStreetMap that is this much higher than what the city
# measured, is a new building in the place of an old one.
HIGHER = 14.0
# The roll's year for an old house whose papers burned, and the years from which and until when such houses were built.
BURNED_PAPERS, FIRST_LEFT, LAST_OLD = 1900, 1866, 1908
# Buildings of more than so many metres are not older than this: the roll keeps the year of what stood on the lot before.
# The few towers of the 1920s that are higher than 98 metres are landmarks.
EARLIEST = ((98, 1965), (60, 1907), (30, 1889))
# A high building without a year went up between these years.
HIGH, HIGH_YEARS = 30.0, (1958, 2009)
# Styles whose houses stand wall to wall, and how many square metres of them make one row far out and beyond OUTER.
ROWS = frozenset({"redwood", "whitewashed", "plastered"})
LARGEST = (260.0, 620.0)


def houses(rows: list[Row], features: list[Feature], data_dir: Path, growth: Growth, city, burned, wet: shapely.Geometry) -> list[House]:
    """Every building of today. `city` holds San Francisco, `burned` the ground of the fire of 1906."""
    shapely.prepare(wet)
    size = -(-len(rows) // 96)
    own = [h for part in spread(lambda i: _registered(rows[i * size:(i + 1) * size], growth, burned, wet), 96) for h in part]
    mapped = [o for o in today.outlines(features, set()) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST and not wet.contains(o.middle)]
    inside = [o for o in mapped if city.contains(o.middle)]
    own, new = _renewed(own, inside)
    out = [*own, *new, *_across([o for o in mapped if not city.contains(o.middle) and o.shape.area >= SMALLEST_FAR], data_dir, growth)]
    rows_of._from_neighbours(out)
    return out


def _registered(rows: list[Row], growth: Growth, burned, wet: shapely.Geometry) -> list[House]:
    """The city's outlines, cleaned. Many outlines of one building give one house each."""
    out = []
    for row in rows:
        for part, shape in enumerate(place.polygons(place.plane(row.shape))):
            middle = shape.centroid
            far = max(abs(middle.x), abs(middle.y))
            if shape.area < SMALLEST or far > place.HALF * 0.985 or wet.contains(middle):
                continue
            outline = clean(shape, 0.45 if far < place.INNER else 0.8)
            if outline is None or outline.area < SMALLEST:
                continue
            name = f"{row.id}.{part}"
            rng = today.dice(name)
            height = row.height or 0.0
            start = year(row.year, growth.year(middle, rng), burned.contains(middle), height, rng) if row.year else int(rng.integers(*HIGH_YEARS)) if height > HIGH else 0
            out.append(House(name, outline, middle.x, middle.y, start, height, True, {"lot": row.lot}))
    return out


def year(roll: int, reached: int | None, burned: bool, height: float, rng: np.random.Generator) -> int:
    """The year of a building from the roll's. Inside the burned district nothing is older than the fire but the
    landmarks, and a house of "1900" elsewhere went up between the city's arrival and the years after the fire."""
    if height and roll < (earliest := next((y for high, y in EARLIEST if height > high), 0)):
        return earliest + int(rng.integers(0, 22))
    if burned and roll < 1906:
        return 1906 + int(1 + 9 * rng.beta(1.3, 2.2))
    if roll == BURNED_PAPERS:
        first = min(max(reached or FIRST_LEFT + 18, FIRST_LEFT), LAST_OLD - 6)
        return int(first + (LAST_OLD - first) * rng.beta(1.8, 1.2))
    return roll


def _renewed(own: list[House], mapped: list[today.Outline]) -> tuple[list[House], list[House]]:
    """The city's houses without those that were replaced since its map, and what stands there and on empty ground now."""
    shapes = np.array([h.shape for h in own], dtype=object)
    tree = shapely.STRtree(shapes)
    ours = np.array([o.shape for o in mapped], dtype=object)
    new, old = tree.query(ours, predicate="intersects")
    both = shapely.area(shapely.intersection(ours[new], shapes[old]))
    covered = np.bincount(new, both, minlength=len(ours)) / shapely.area(ours)
    # The city's houses that lie mostly under each outline.
    under: dict[int, list[int]] = {}
    for i, j, area in zip(new.tolist(), old.tolist(), both.tolist(), strict=True):
        if area > 0.5 * own[j].shape.area:
            under.setdefault(i, []).append(j)
    gone, out = set(), []
    for i, o in enumerate(mapped):
        rng = today.dice(o.name)
        below = [own[j] for j in under.get(i, [])]
        height = today.number(o.tags.get("height")) or (today.number(o.tags.get("building:levels")) or 0) * 3.3
        since = max((h.start for h in below), default=0)
        tagged = today.started(o.tags, rng) or 0
        higher = below and height > HIGHER + max(h.height for h in below)
        if covered[i] >= 0.3 and not (below and (since > MAPPED or tagged > MAPPED)) and not higher:
            continue
        gone.update(under.get(i, []))
        start = tagged if tagged > MAPPED else since if since > MAPPED else MAPPED + int(rng.integers(1, 15)) if below or height > 12 else tagged
        out.append(House(o.name, o.shape, o.middle.x, o.middle.y, start, height, False, o.tags))
    return [h for j, h in enumerate(own) if j not in gone], out


def _across(mapped: list[today.Outline], data_dir: Path, growth: Growth) -> list[House]:
    """The buildings of the towns around the bay."""
    x, y = np.array([[o.middle.x, o.middle.y] for o in mapped]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([today.dice(o.name).random() for o in mapped]))
    mean = built.heights(data_dir, x, y)
    out = []
    for o, drawn, usual in zip(mapped, seen.tolist(), mean.tolist(), strict=True):
        rng = today.dice(o.name)
        big = o.shape.area > 700
        reached = growth.year(o.middle, rng)
        # A small house stands since the town came to its ground or some time after, a large one was often built later.
        start = today.started(o.tags, rng) or (int(reached + 40 * rng.beta(1, 2.5)) if reached and not big else max(int(drawn), 1938 + int(rng.integers(0, 60))) if big else int(drawn))
        height = today.number(o.tags.get("height")) or (today.number(o.tags.get("building:levels")) or 0) * 3.1
        if not height:
            height = float(np.clip((usual or 5.5) * rng.uniform(0.75, 1.25), 4, 9.5 if not big else 16))
        out.append(House(o.name, o.shape, o.middle.x, o.middle.y, start, float(height), False, o.tags))
    return out


def look(house: House, rng: np.random.Generator) -> tuple[str, str]:
    """A style and whether the roof slopes. The tags say which zone the house stands in."""
    area, start, height, zone = house.shape.area, house.start, house.height, house.tags.get("zone", "")
    use = house.tags.get("building", "")
    if use in today.CHURCHES and 7 < height < 30 and area > 150:
        return "church", "sloped"
    if height < 3 or (area > 1500 and height < 15) or (use in today.HALLS and height < 16 and area > 250):
        return "hall", "flat"
    if height > 34:
        if start < 1942:
            # The towers of brick, terracotta and stone between the wars.
            return ("portland" if rng.random() < 0.6 else "redbrick"), "flat"
        if start < 1985:
            return ("slab" if rng.random() < 0.6 else "glass"), "flat"
        return ("glass" if rng.random() < 0.75 else "flats"), "flat"
    if zone in ("core", "chinatown", "soma") and (height > 10 or area > 350):
        if start < 1945:
            return ("redbrick" if rng.random() < 0.3 else "portland" if rng.random() < 0.6 else "plastered"), "flat"
        return ("slab" if start < 1985 and rng.random() < 0.6 else "flats" if rng.random() < 0.7 else "glass"), "flat"
    if zone == "across":
        if area > 420 or height > 11:
            return ("plastered" if start < 1950 else "flats"), "flat"
        if start < 1915:
            return "redwood", "sloped"
        return ("redwood" if start < 1935 and rng.random() < 0.5 else "whitewashed"), "sloped"
    if zone == "dunes":
        # Rows of small stucco houses, each over its garage, with a little tiled or hipped roof behind the front.
        if start < 1915:
            return "redwood", "sloped"
        if height < 11 and area < 420:
            return ("redwood" if rng.random() < 0.6 else "whitewashed"), "sloped" if rng.random() < 0.25 else "flat"
        return ("redwood" if start < 1960 else "flats"), "flat"
    if start < 1916 and height < 17:
        # Wooden houses and flats with bay windows. Many hide a low roof behind a false front.
        return "redwood", "sloped" if height < 12 and rng.random() < 0.5 else "flat"
    if start < 1950:
        return ("plastered" if height > 11 or rng.random() < 0.35 else "redwood"), "flat"
    if area > 500 or height > 14:
        return "flats", "flat"
    return ("redwood" if rng.random() < 0.7 else "flats"), "flat"


def buildings(found: list[House], zones: dict, dry: Dry) -> list[Building]:
    for h in found:
        middle = shapely.Point(h.x, h.y)
        zone = next((name for name in ("core", "chinatown", "soma", "dunes") if zones[name].contains(middle)), "" if zones["city"].contains(middle) else "across")
        h.tags = {**h.tags, "zone": zone}
        # Nothing stood on made land before it was land.
        if won := dry.since(middle):
            h.start = max(h.start, won + 1)
        h.start = min(h.start, 2025)
        if not h.height:
            h.height = 7.0
    return rows_of.buildings(found, look, ROWS, LARGEST)
