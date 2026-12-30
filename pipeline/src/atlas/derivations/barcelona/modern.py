"""Today's buildings of Barcelona, with estimates of the years in which they were built.

Outlines and floors are OpenStreetMap's. Few of them have a year. In the city of Barcelona the rest take one from the city's count of the
buildings of each decade in each census section (importers/open_data_bcn.py). Around it satellites say what came after 1975
(city/built.py), and the outlines of the towns through time give the older ones a year. What is Barcelona's own is how a house looks:
plain plastered houses, many with a flat terrace instead of a tiled roof, the ornate houses of the Eixample, and the tall blocks of 1950
to 1980.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations import city
from atlas.derivations.barcelona.fabric import plaster
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import FLAT, Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.madrid.modern import FLOOR, OLD_FLOOR, SMALLEST, TOP, House
from atlas.fetch import raw_path
from atlas.importers import open_data_bcn
from atlas.importers.open_data_bcn import Section

# When the walls fell and the Eixample began, and when concrete frames took over after the war.
WALLS, CONCRETE = 1856, 1940
# The year of the first satellite pictures, before which they say nothing.
SEEN = 1975


def look(house: House, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height in metres, and the pitch of its roof or 0 for a flat one."""
    year, use, floors, area = house.start, house.tags.get("building", "yes"), house.floors, house.shape.area
    height = floors * (OLD_FLOOR if year < CONCRETE else FLOOR) + TOP
    if use in today.CHURCHES:
        return "church", max(height, 10.0), 0.8
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "train_station", "parking") or house.use == "3_industrial":
        # Brick mills and sheds of the 19th century, flat halls since.
        return ("brick" if year < 1930 and floors > 1 else "hall"), min(height, 9.0) if floors <= 2 else height, 0.35 if year < 1930 else 0.0
    home = use in today.HOUSES or (house.use == "1_residential" and floors <= 3 and area < 400 and year > 1900)
    if year < WALLS:
        # Old houses plastered in ochre, most of them made higher in the 18th and 19th centuries and closed by a terrace.
        return plaster(rng), height, 0.42 if rng.random() < (0.6 if floors <= 3 else 0.35) else 0.0
    if year < CONCRETE:
        if home and floors <= 2:
            return "villa", height, 0.45 if rng.random() < 0.4 else 0.0
        if floors <= 3:
            return plaster(rng), height, 0.35 if rng.random() < 0.25 else 0.0
        return ("umbertine" if rng.random() < 0.6 else "khedival" if rng.random() < 0.7 else plaster(rng)), height, 0.0
    if home:
        return ("villa" if rng.random() < 0.6 else "semi"), height, 0.45 if rng.random() < 0.6 else 0.0
    if height > 60 and year > 1965:
        return ("glass" if year >= 1985 or rng.random() < 0.4 else "slab"), height, 0.0
    if year < 1980:
        throw = rng.random()
        return ("flats" if throw < 0.5 else "polykatoikia" if throw < 0.7 else "redbrick" if throw < 0.85 else "slab"), height, 0.0
    if house.use in ("4_1_office", "4_2_retail") and rng.random() < 0.6:
        return "glass", height, 0.0
    return ("flats" if rng.random() < 0.6 else "redbrick" if rng.random() < 0.4 else "slab"), height, 0.0


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    out = []
    for house in found:
        rng = today.dice(house.name + "look")
        kind, height, pitch = look(house, rng)
        seed = int(rng.integers(1, 32000))
        building = Building(house.shape, kind, height, house.start, place.NOW, seed=seed)
        if pitch:
            building = roofed(building, pitch)
            building.height = max(building.height - building.rise * 0.6, 2.6)
        out.append(building)
        for shape, floors in house.lower:
            low = (OLD_FLOOR if house.start < CONCRETE else FLOOR) * floors + 0.6
            out.append(Building(shape, "hall" if kind not in ("plastered", "villa", "semi") else kind, low, house.start, place.NOW, seed=seed))
    return out


def houses(features: list, taken: set[str], data_dir: Path, growth: Growth) -> list[House]:
    """Today's houses on OpenStreetMap's outlines. `growth` says when the city reached each place."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST]
    x, y = np.array([[o.middle.x, o.middle.y] for o in found]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([today.dice(o.name).random() for o in found]))
    heights = built.heights(data_dir, x, y)
    floors = [int(today.number(o.tags.get("building:levels")) or max(1, round((high or 6) / FLOOR))) for o, high in zip(found, heights.tolist(), strict=True)]
    lock = city.lock(open_data_bcn.SOURCE_ID)
    sections = open_data_bcn.read(*(raw_path(data_dir, lock.get(name).sha256) for name in (open_data_bcn.COUNTS, open_data_bcn.SECTIONS)))
    counted = by_section(sections, [o.middle for o in found], floors, growth)
    out = []
    for i, (o, year) in enumerate(zip(found, seen.tolist(), strict=True)):
        start = today.started(o.tags, today.dice(o.name)) or counted.get(i) or aged(int(year), floors[i], growth.year(o.middle), today.dice(o.name + "year"))
        out.append(House(o.name, o.shape, min(max(start, 1100), place.NOW), floors[i], "", o.tags, []))
    return out


def by_section(sections: list[Section], spots: list[shapely.Point], floors: list[int], growth: Growth, seed: int = 1901) -> dict[int, int]:
    """A year for each house in a census section, so that its houses share out over the decades as the city counted them. Tall houses
    tend to get the later decades, and low ones the earlier, and those of nine floors or more get the last."""
    rng = np.random.default_rng(seed)
    shapes = np.array([place.plane(s.shape) for s in sections], dtype=object)
    house, section = shapely.STRtree(shapes).query(np.array(spots, dtype=object), predicate="within")
    inside: dict[int, list[int]] = {}
    for i, s in zip(house.tolist(), section.tolist(), strict=True):
        inside.setdefault(s, []).append(i)
    out = {}
    for s, members in inside.items():
        shares = np.cumsum(sections[s].counts)
        if not shares[-1]:
            continue
        lean = np.array([1.0 if floors[i] > 8 else 0.35 if floors[i] > 7 else -0.15 if floors[i] < 4 else 0.0 for i in members])
        order = np.argsort(np.argsort(rng.random(len(members)) + lean))
        for i, place_ in zip(members, order.tolist(), strict=True):
            period = int(np.searchsorted(shares, (place_ + 0.5) / len(members) * shares[-1], side="right"))
            out[i] = _within(period, growth.year(spots[i], rng), floors[i], rng)
    return out


def _within(period: int, reached: int | None, floors: int, rng: np.random.Generator) -> int:
    if period == 0:
        # The oldest houses of the old town are from the Middle Ages, but nearly all were built anew or higher in the 18th and 19th centuries.
        # Those with five floors came late in the 18th century, and higher ones in the 19th.
        first = min(max(reached if reached is not None else 1840, 1690 if floors < 5 else 1770 if floors == 5 else 1840), 1890)
        return int(first + (1901 - first) * rng.random() ** 0.8)
    if period == 1:
        # Building stopped with the civil war.
        return int(rng.integers(1901, 1938))
    first = 1931 + 10 * (period - 1)
    return int(rng.integers(first, min(first + 10, 2027)))


def aged(year: int, floors: int, reached: int | None, rng: np.random.Generator) -> int:
    """A year for a house that satellites saw in 1975 already. Where the city had come to the place long before, many houses are older than
    the pictures from space, and most of those have no more floors than their time built. The shares are estimates."""
    if year > SEEN or reached is None or reached > year - 10:
        return year
    if reached < 1800:
        old, first, last, tall = 0.9, max(reached, 1700), 1900, 6
    elif reached < 1890:
        old, first, last, tall = 0.72, max(reached, WALLS), 1932, 7
    else:
        old, first, last, tall = 0.45, reached, 1950, 5
    if rng.random() >= (old if floors <= tall else old * 0.3):
        return year
    return int(first + max(last - first, 5) * rng.random() ** 0.8)


def terraced(gone: list[Building], seed: int = 1860) -> list[Building]:
    """The houses that stood where one of today's stands, with the flat terraces of Barcelona in place of most of Madrid's tiled roofs."""
    rng = np.random.default_rng(seed)
    for building in gone:
        # The kinds with zinc roofs make way for those with terraces.
        building.kind = plaster(rng) if building.kind == "plastered" else "khedival" if building.kind == "haussmann" else building.kind
        if building.start >= WALLS and building.height > 12 and rng.random() < 0.85:
            building.roof, building.rise, building.inset = FLAT, 0.0, 0.0
    return gone
