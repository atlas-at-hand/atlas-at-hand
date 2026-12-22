"""Today's buildings of Syracuse with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts
the homes of each census section by the period they were built in. The census puts everything before 1919 in one period.
On Ortygia most of those take a year after the earthquake of 1693, and on the mainland one after 1885, when the Spanish
walls were sold and the town could grow. Before today's houses stand others on the same lots, since 733 BCE on Ortygia,
whose streets keep the lines of the Greek ones. The sack of 878 and the earthquake end most of them. The Spanish fortress
took the northern end of the island from 1552 to 1885.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, courtyard, halves
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# The Greeks, the Romans, the Byzantine conquest, the Normans, the Spanish kings, and Italy.
FOUNDED, ROMAN, BYZANTINE, NORMAN, SPANISH, ITALIAN = -732, -211, 535, 1086, 1500, 1865
# What ended most houses at once: the sack of 878 and the earthquake of 11 January 1693.
SACK, QUAKE = 878, 1693
# The walls were sold in 1885, and the first blocks outside them went up in the years after.
OUTSIDE = 1886
# The census counts all homes built before this year together.
CENSUS = 1919
# Today's lots that are larger had several houses before.
LOT = 230
# A house before today's lasted about so many years, if nothing took it first.
LASTS = (130, 330)
# Tanks of the refineries, built since 1950, and greenhouses, since 1970.
TANKS = {"storage_tank", "tank", "gasometer"}
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 40
# Outside this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((3_600, 0.45, 16), (7_000, 1.2, 35), (99_000, 2.0, 50))
# Floors of each kind of ordinary house: the fewest and the most.
FLOORS = {"courtyard": (1, 2), "domus": (1, 2), "byzantine": (1, 2), "medieval": (2, 3), "tuscan": (2, 3), "palazzo": (2, 3), "neoclassical": (2, 3),
          "umbertine": (2, 4), "flats": (3, 7), "polykatoikia": (4, 9)}
# How often each kind has a sloping roof.
SLOPED = {"church": 1, "villa": 0.55, "courtyard": 0.9, "domus": 0.95, "byzantine": 0.8, "medieval": 0.65, "tuscan": 0.65, "palazzo": 0.5,
          "neoclassical": 0.5, "umbertine": 0.35, "flats": 0.1}


def outlines(features, taken: set[str]) -> list[Outline]:
    """Today's buildings of OpenStreetMap, simpler the farther they are from the middle."""
    out = []
    for row in today.outlines(features, taken):
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def kind_of(year: int, rng: np.random.Generator) -> str:
    """The house style of an ordinary house of a year."""
    if year < ROMAN:
        return "courtyard"
    if year < BYZANTINE:
        return "domus" if rng.random() < 0.35 else "courtyard"
    if year < NORMAN:
        return "byzantine"
    if year < SPANISH:
        return "medieval"
    if year < ITALIAN:
        # Honey-coloured limestone and plaster in cream and ochre.
        return "tuscan" if rng.random() < 0.65 else "palazzo"
    if year < 1890:
        return "neoclassical"
    if year < 1935:
        return "umbertine"
    return "flats" if year < 1968 else "polykatoikia"


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use == "greenhouse":
        kind, height = "hall", rng.uniform(3, 4)
    elif use in TANKS:
        kind, height = "hall", rng.uniform(10, 16)
    elif use in CHURCHES:
        kind, height = "church", min(8 + area**0.5 * 0.35, 20)
    elif use in SMALL or area < 28:
        kind, height = "hall", 3.0
    elif use in HALLS or (area > 2400 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(5, 11)
    elif use in HOUSES or (year > 1935 and (area < 90 or (area < 320 and mean < 7))):
        kind, height = "villa", rng.uniform(3.4, 7.2)
    else:
        kind = kind_of(year, rng)
        low, high = FLOORS[kind]
        height = (3.9 if year < 1935 else 3.1) * rng.integers(low, high + 1) + 1.0
        if area < 70 and year < 1935:
            height *= 0.7
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.35), 4, 45))
    if levels and levels < 40:
        height = levels * (3.9 if year < 1935 else 3.1) + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    return kind, float(height)


def share(geography: dict) -> np.ndarray:
    """How much of the lots of Ortygia was built on in every year from its founding on (`occupied`)."""
    entries = geography["occupied"]
    return np.interp(np.arange(FOUNDED, 2101), [place.year(y) for y, _ in entries], [s for _, s in entries])


def before(shape: shapely.Polygon, start: int, end: int, occupied: np.ndarray, rng: np.random.Generator) -> Iterator[Building]:
    """The houses on a lot from when the city reached it until today's building. The sack and the earthquake end them, and
    in the lean centuries some lots stand empty."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 1.5, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    for piece in pieces:
        on = np.concatenate([[False], occupied[start - FOUNDED:end - FOUNDED] > rng.random(), [False]])
        edges = np.flatnonzero(np.diff(on.astype(int))) + start
        for first, last in zip(edges[::2].tolist(), edges[1::2].tolist(), strict=True):
            # The lots of a lean century empty and fill over some years, but not those of a year that ends or begins an age.
            first += int(rng.integers(0, 5)) if first > start else 0
            while last - first >= 8:
                until = last if last - first < LASTS[1] else first + int(rng.integers(*LASTS))
                for blow in (SACK, QUAKE):
                    if first < blow < until:
                        until = blow
                yield _house(piece, first, until, rng)
                # After a blow a lot stays empty for a few years.
                first = until + (int(rng.integers(3, 25)) if until in (SACK, QUAKE) else 0)


def _house(piece: shapely.Polygon, first: int, until: int, rng: np.random.Generator) -> Building:
    kind = kind_of(first, rng)
    low, high = FLOORS.get(kind, (2, 3))
    height = 3.4 * rng.uniform(low, high + 0.4) + 0.6
    ground = shapely.geometry.polygon.orient(piece)
    if first < BYZANTINE and piece.area > 110 and rng.random() < 0.6:
        ground = courtyard(ground, 4)
    house = Building(ground, kind, height, first, until, seed=int(rng.integers(1, 32000)))
    return roofed(house, 0.38) if SLOPED.get(kind, 0.3) > rng.random() else house


def buildings(rows: list[Outline], data_dir: Path, geography: dict, shores: Shores, census: Census, seed: int = 1693) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=30)
    old = prep(place.area(geography["old"]))
    fortress = place.area(geography["fortress"]["area"])
    came, gone = (place.year(geography["fortress"][key]) for key in ("from", "to"))
    shapely.prepare(fortress)
    villages = [(*place.spot(v["at"]), v["radius"] * 1.5, max(place.year(v["levels"][0][0]), 1696) + 4) for v in geography["villages"]]
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(rows, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        in_old, in_fortress = old.contains(middle), fortress.contains(middle)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if in_old and reached is None:
            reached = growth.year(middle)
        if reached is not None:
            reached = FOUNDED if in_old and reached < -600 else max(reached, FOUNDED if in_old else OUTSIDE)
        won = shores.land_since(middle)
        if won:
            reached = max(reached, won) if reached is not None else None
            drawn = max(drawn, won + int(own.integers(1, 10)))
        town = next((first for vx, vy, r, first in villages if np.hypot(middle.x - vx, middle.y - vy) < r), None)
        if known:
            year = known
        elif drawn >= CENSUS:
            year = drawn
        elif in_fortress:
            year = int(own.integers(gone + 2, CENSUS))
        elif in_old:
            # Most were built again after the earthquake, and some of the older ones held.
            year = int(own.integers(1380, 1690)) if own.random() < 0.16 else int(own.triangular(1696, 1750, CENSUS))
        elif reached is None:
            year = int(own.integers(min(town, 1890), CENSUS)) if town else int(own.integers(1800, CENSUS))
        else:
            year = int(own.integers(min(reached, CENSUS - 1), CENSUS))
        if tags["building"] in TANKS or tags["building"] == "greenhouse":
            year = max(year, int(own.integers(1950, 1980) if tags["building"] in TANKS else own.integers(1970, 2005)))
        if won and year <= won:
            # A start_date of a century can fall before the ground was won from the sea.
            year = won + int(own.integers(1, 10))
        if reached is not None:
            reached = min(reached, year)
        kind, height = looks(tags, shape.area, year, mean=mean, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.4 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        if in_fortress and reached < came:
            out += before(shape, reached, min(year, came), occupied, own)
            if year > gone + 12:
                out += before(shape, gone + int(own.integers(2, 12)), year, occupied, own)
        else:
            out += before(shape, reached, year, occupied, own)
    return out


# The line along the coast from Messina came on 19 January 1871 and went round the city by the sea until a tunnel under the
# plateau took its place in June 1998. The line to Noto opened on 5 April 1886, and that to the quay of the ferries on 13
# August 1892. A narrow one ran to Vizzini and Ragusa from 19 July 1915 to 1956.
COAST, TUNNEL, NOTO, QUAYSIDE, NARROW = (1871, place.NOW), (1998, place.NOW), (1886, place.NOW), (1892, 1998), (1915, 1956)
BELT = (1871, 1998)


def railway(feature) -> tuple[int, int] | None:
    """The years of a line on the map, from its name, or from its place where it has none."""
    kind, name = feature.tags.get("railway"), feature.tags.get("name", "")
    lon, lat = feature.shape.centroid.coords[0]
    if kind == "rail":
        if "Gela" in name:
            return NOTO
        return TUNNEL if 37.0735 < lat < 37.1050 and 15.248 < lon < 15.262 else COAST
    if kind == "disused":
        return QUAYSIDE if lat < 37.068 else None
    if kind in ("abandoned", "razed"):
        return BELT if lon > 15.2535 and lat > 37.0665 else NARROW if lon < 15.2700 else None
    return None


def railways(features, water: shapely.Geometry) -> list[dict]:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[tuple[int, int], list] = {}
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("tunnel") or f.tags.get("service"):
            continue
        if years := railway(f):
            groups.setdefault(years, []).append(place.plane(f.shape).intersection(window).difference(water))
    out = []
    for (first, last), pieces in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if piece.geom_type == "LineString" and piece.length > 25:
                out.append({"from": first, "to": last, "width": 5.0, "surface": "rail", "points": np.round(np.array(piece.simplify(1.2).coords), 1).tolist()})
    return out


def roads(features) -> list:
    """The features without the railways, which `railways` draws."""
    return [f for f in features if not f.tags.get("railway")]
