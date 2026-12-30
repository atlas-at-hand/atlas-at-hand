"""Today's buildings of York: outlines from OpenStreetMap, with the years they were built.

The map seldom gives a year. Inside the walls a building takes one by rule from its part of the city, and
the blocks of shops that the map draws as one outline are cut into plots. Outside, the houses
share out the ages that the Council Tax lists give for the homes of their small area (Valuation Office Agency), about
1,500 people to an area. Which house takes which age is an estimate: the oldest go to the street blocks that the town
reached first, on the outlines drawn by hand, and among those of one time to terraces before pairs and villas. Halls,
shops, works and schools take their year from the growth of the built-up ground that satellites saw since 1975. Houses of
one age that touch are drawn as one, as in London.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, Outline, dice, number, started
from atlas.derivations.london.fabric import rows as along
from atlas.derivations.london.modern import House, _drawn_as, _joined, _outline
from atlas.importers import voa_build_period
from atlas.importers.osm import Feature

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (22, 36), 1100
SMALL = today.SMALL | {"construction", "wall", "ruins", "static_caravan", "houseboat", "roof", "city_wall", "tower"}
# The map draws the roofs over the platforms outside the station's hall as buildings of this use without a name.
PLATFORM_ROOF = "train_station"
# Satellites saw a hectare built up after this year: a hall or shop is that new.
SEEN = 1985
TALL = 17
NAVE = 12.0
# Uses that came with the last century or so, wherever they stand.
LATE = {"theatre", "cinema", "hotel", "office", "commercial", "school", "hospital", "university", "college", "public", "civic", "government", "dormitory", "apartments"}
# Years, as (share, first, last), in each part of the walled city.
RULES = {
    "northeast": ((0.16, 1480, 1690), (0.32, 1700, 1835), (0.3, 1835, 1914), (0.08, 1920, 1965), (0.14, 1965, 2015)),
    "micklegate": ((0.05, 1480, 1690), (0.25, 1700, 1835), (0.4, 1835, 1914), (0.08, 1920, 1965), (0.22, 1965, 2015)),
    "walmgate": ((0.04, 1550, 1690), (0.12, 1700, 1835), (0.2, 1835, 1914), (0.22, 1920, 1965), (0.42, 1965, 2018)),
}
# How many years earlier or later than its street block a kind of house is likely to be, to put the houses of an area in order.
LIKELY = {"terrace": -25, "semidetached_house": 25, "detached": 35, "bungalow": 40, "villa": 0, "farm": -120}


# The map draws whole blocks of shops as one outline: from how many square metres it is cut into plots, how wide and deep
# those are in metres, and how many rows of them stand one behind another.
BLOCK, PLOT, ROWS = 420, (7.5, 12.0), 3


def plotted(rows: list[Outline], walled: BaseGeometry) -> list[Outline]:
    """The outlines of today with the blocks of the walled city cut into house plots along their streets and yards."""
    out, inside = [], prep(walled)
    for row in rows:
        use = row.tags["building"]
        if row.shape.area < BLOCK or use not in ("yes", "retail", "commercial", "house", "residential") or "name" in row.tags or not inside.contains(row.middle):
            out.append(row)
            continue
        rng, tags, pieces = dice(row.name + "plots"), {**row.tags, "building": "yes"}, [row.shape]
        for _ in range(ROWS):
            for shape in [plot for piece in pieces for plot in along(piece, *PLOT, rng)]:
                out.append(Outline(f"{row.name}.{len(out)}", tags, shape, shape.centroid))
            pieces = [p for piece in pieces for p in place.polygons(piece.buffer(-(PLOT[1] + 1.5), join_style="mitre")) if p.area > 60]
    return out


def by_zone(zone: str, rng: np.random.Generator) -> int:
    throw, total = rng.random(), 0.0
    for share, first, last in RULES[zone]:
        total += share
        if throw < total:
            return int(rng.integers(first, last))
    return int(rng.integers(1975, 2015))


def shared_out(homes: np.ndarray, size: np.ndarray, order: np.ndarray, within: np.ndarray, oldest: np.ndarray) -> np.ndarray:
    """Years for the houses of one area, so that their ages are as many as the homes of each period. `order` says which
    house is likely to be older, `within` where in its period a house lies, and `oldest` its year if it is from before 1900."""
    ends = np.array([last for _, last in voa_build_period.PERIODS])
    firsts = np.array([first or 0 for first, _ in voa_build_period.PERIODS])
    out = np.zeros(len(size), int)
    if homes.sum() == 0:
        homes = homes + 1
    ranked = np.argsort(order, kind="stable")
    along = (np.cumsum(size[ranked]) - size[ranked] / 2) / size.sum()
    period = np.minimum(np.searchsorted(np.cumsum(homes) / homes.sum(), along), len(ends) - 1)
    for i, p in zip(ranked.tolist(), period.tolist(), strict=True):
        out[i] = int(firsts[p] + within[i] * (ends[p] + 1 - firsts[p])) if firsts[p] else int(oldest[i])
    return out


def _homes(rows: list, area_of: np.ndarray, areas: list, homes: dict, towns: np.ndarray, blocks: np.ndarray, levels: np.ndarray) -> dict[int, int]:
    """The year of each home from the counts of its area."""
    size = np.array([r.shape.area for r in rows]) * np.maximum(levels, 1) / 95
    size = np.where(size < 1.8, 1.0, size)
    noise = np.array([dice(f"block {b}").random() for b in blocks.tolist()])
    own = np.array([dice(r.name + "home").random(2) for r in rows])
    likely = np.array([LIKELY.get(r.tags["building"], 0) for r in rows])
    order = towns + likely + noise * 30 + own[:, 0] * 6
    oldest = np.clip(np.maximum(towns, 1780) + noise * 25, 1780, 1899)
    out: dict[int, int] = {}
    for a in np.unique(area_of[area_of >= 0]).tolist():
        mine = np.flatnonzero(area_of == a)
        # The houses of one block went up within a few years.
        within = np.clip(noise[mine] * 0.85 + own[mine, 1] * 0.15, 0, 0.999)
        years = shared_out(homes[areas[a][0]], size[mine], order[mine], within, oldest[mine])
        out.update(zip(mine.tolist(), years.tolist(), strict=True))
    return out


def houses(features: list[Feature], taken: set[str], geography: dict, zones: dict, blocks: list[shapely.Polygon], data_dir: Path) -> list[House]:
    outlines = plotted(today.outlines(features, taken), shapely.union_all([zones[name] for name in RULES]))
    outlines = [o for o in outlines if o.tags["building"] != PLATFORM_ROOF or "name" in o.tags]
    rows = [o for o in outlines if o.tags["building"] not in SMALL and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    spots = shapely.points(x, y)
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    levels = np.array([number(r.tags.get("building:levels")) or 0 for r in rows])
    prepared = {name: prep(shape) for name, shape in zones.items()}
    parts = [next((name for name in RULES if prepared[name].contains(at)), None) for at in spots]

    # The year the town reached the middle of each street block, on the outlines drawn by hand, or else as the satellites saw it.
    growth = Growth(geography["growth"], np.random.default_rng(1899), before=25)
    house, block = shapely.STRtree(blocks).query(spots, predicate="within")
    in_block = np.full(len(rows), -1)
    in_block[house] = block
    reached = {b: growth.year(blocks[b].representative_point()) for b in np.unique(block).tolist()}
    towns = np.array([(reached[b] if b >= 0 else growth.year(at)) or max(1960, drawn) for b, at, drawn in zip(in_block.tolist(), spots, seen.tolist(), strict=True)], float)

    lock = city.lock(voa_build_period.SOURCE_ID)
    homes = voa_build_period.homes(lock, data_dir)
    areas = [(code, place.plane(shape)) for code, shape in voa_build_period.areas(lock, data_dir, (voa_build_period.YORK,)) if code in homes]
    house, area = shapely.STRtree([shape for _, shape in areas]).query(spots, predicate="within")
    area_of = np.full(len(rows), -1)
    area_of[house] = area
    halls = np.array([r.tags["building"] in HALLS | LATE | CHURCHES or r.shape.area > 420 for r in rows])
    given = [started(r.tags, dice(r.name)) for r in rows]
    counted = np.array([part is None and not hall and year is None for part, hall, year in zip(parts, halls.tolist(), given, strict=True)])
    dated = _homes(rows, np.where(counted, area_of, -1), areas, homes, towns, in_block, np.where(levels > 0, levels, 2))
    out = []
    for i, row in enumerate(rows):
        own, use = dice(row.name), row.tags["building"]
        year = given[i]
        if year is None and i in dated:
            year = dated[i]
        elif year is None:
            # Large sheds beyond the old town are of the later 20th century.
            late = int(seen[i]) if seen[i] > SEEN else int(own.triangular(1950, 1985, 2015) if row.shape.area > 900 else own.triangular(1890, 1965, 2015))
            year = by_zone(parts[i], own) if parts[i] and not (use in HALLS or row.shape.area > 1500) else late
        # Heights: the map's own, its floors, or the mean of the hectare.
        tagged = number(row.tags.get("height"))
        home = use in HOUSES or row.shape.area < 160
        usual = float(np.clip(mean[i] or 7, 5, 14)) * own.uniform(0.85, 1.2)
        height = tagged if tagged and 2 < tagged < 100 else levels[i] * 3.0 + 1.8 if 0 < levels[i] < 30 else min(usual, 8.4) if home and parts[i] is None else max(usual, 8.5) if parts[i] and use not in HALLS else usual
        height = min(height, NAVE) if use in CHURCHES else height
        out.append(House(row.name, row.tags, row.shape, float(x[i]), float(y[i]), year, float(height), False))
    return out


def look(house: House, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height."""
    area, year, use, height = house.shape.area, house.start, house.tags["building"], house.height
    home = area < 190 or use in HOUSES
    if use in CHURCHES:
        return "church", "sloped", height
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "farm_auxiliary", "barn") or (area > 900 and year > 1900 and height < 13):
        return "hall", "sloped" if use in ("farm_auxiliary", "barn") and area < 900 else "flat", min(height, 11)
    if height < 3.4:
        return "hall", "flat", height
    if year < 1690:
        return "timbered", "sloped", height
    if year < 1840:
        return "georgian", "sloped", height
    if year < 1919:
        return "victorian", "sloped", height
    if home and height < 10.5:
        # Pairs and terraces of brick under tiles.
        return ("semi" if rng.random() < (0.7 if year < 1965 else 0.45) else "council"), "sloped", height
    if height > TALL and year > 1955:
        return "slab", "flat", height
    return "council", "sloped" if height < 14 and rng.random() < 0.65 else "flat", height


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today, with the rows of houses beyond the middle drawn as one."""
    looks = [look(h, dice(h.name + "look")) for h in found]
    out = []
    for group in _joined(found, looks, MIDDLE):
        first = found[group[0]]
        kind, roof, _ = looks[group[0]]
        height = float(np.median([looks[i][2] for i in group]))
        out += _drawn_as(_outline([found[i].shape for i in group], far=np.hypot(first.x, first.y) > MIDDLE), kind, roof, height, first)
    return out
