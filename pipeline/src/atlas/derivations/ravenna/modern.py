"""Today's buildings of Ravenna with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts the
homes of each census section by the period they were built in, and puts all before 1919 in one. Those take a year between the
time the town reached their place (drawn by hand in geography.yaml) and 1918. The houses before today's stand on today's lots
from that time, as many as the town's fortunes let stand (`occupied`): Ravenna lay half empty inside its walls for a thousand
years. The raids of 1943 and 1944 end a share of the houses they reached (`fires`).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.genoa.modern import TANKS, fires
from atlas.derivations.naples.modern import CENSUS, share
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# A Roman town in place of the village on piles, the town of the fleet, the end of the exarchs, houses of brick again, plastered
# fronts, the kingdom of Italy, and blocks of flats.
ROMAN, FLEET, EXARCHS, BRICK, PLASTER, ITALY, FLATS = -191, -27, 751, 1180, 1620, 1862, 1946
# Today's lots that are larger had several houses before, and a house lasted about so many years if no bomb took it.
LOT, LASTS = 230, (90, 280)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 40
# Floors of each kind of ordinary house: the fewest and the most. Ravenna built low, on soft ground.
FLOORS = {"hut": (1, 1), "house": (1, 2), "domus": (1, 1), "insula": (2, 3), "cotto": (1, 2), "milanese": (2, 3), "umbertine": (2, 3), "flats": (3, 6)}
SLOPED = {"church": 1, "villa": 0.85, "hut": 1, "house": 0.97, "domus": 0.97, "insula": 0.95, "cotto": 0.98, "milanese": 0.97, "umbertine": 0.92, "flats": 0.55, "hall": 0.12}


def kind_of(year: int, rng: np.random.Generator) -> str:
    """The house style of an ordinary house of a year."""
    if year < ROMAN:
        return "hut"
    if year < FLEET:
        return "house"
    if year < EXARCHS:
        throw = rng.random()
        return "domus" if throw < 0.3 else "insula" if throw < 0.42 and year < 560 else "house"
    for until, kind in ((BRICK, "house"), (PLASTER, "cotto"), (ITALY, "milanese"), (FLATS - 8, "umbertine")):
        if year < until:
            return kind
    return "flats"


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0."""
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(8 + area**0.5 * 0.35, 20)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif use in HALLS or tags.get("man_made") in TANKS or (area > 1800 and use not in ("apartments", "residential") and year > ITALY):
        kind, height = "hall", rng.uniform(6, 11)
    elif area > 1200 and year < ITALY:
        # Convents and hospitals around their courts.
        kind, height = "cotto" if year < PLASTER else "milanese", rng.uniform(8, 11)
    elif use in HOUSES or (area < 260 and year > 1900 and mean < 8):
        kind, height = "villa", rng.uniform(5, 8)
    else:
        kind = kind_of(year, rng)
        low, high = FLOORS[kind]
        height = (3.7 if kind in ("milanese", "umbertine") else 3.1) * rng.integers(low, high + 1) + 1.0
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.3), 4, 40))
    if levels and levels < 40:
        height = levels * (3.6 if year < 1935 else 3.1) + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    return kind, float(height)


def before(shape: shapely.Polygon, start: int, end: int, hit: list[int], occupied: tuple[np.ndarray, np.ndarray], rng: np.random.Generator) -> Iterator[Building]:
    """The houses on a lot from when the town reached it until today's building. In the lean centuries many lots are gardens."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 0.6, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    years, shares = occupied
    for piece in pieces:
        rank = rng.random()
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            until = min([until, *(year for year in hit if first < year)])
            if np.interp((first + until) / 2, years, shares) > rank:
                kind = kind_of(first, rng)
                low, high = FLOORS[kind]
                height = (3.1 if first < PLASTER else 3.6) * rng.uniform(low, high + 0.4)
                yield roofed(Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000))), 0.38)
            first = until + (int(rng.integers(3, 14)) if until in hit else 0)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, census: Census, seed: int = 1321) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=10)
    old, bombs = prep(place.area(geography["old"])), fires(geography["fires"])
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(rows, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        in_old = old.contains(middle)
        if in_old and reached is None:
            reached = 1500
        if known:
            year = known
        elif drawn >= CENSUS:
            year = drawn
        elif reached is None:
            year = int(own.integers(1800, CENSUS))
        elif in_old:
            # Most houses inside the walls are of the 17th to the 19th century, on older lots.
            first = max(reached, 1400)
            year = int(own.triangular(first, max(first + 1, 1800), max(first + 2, CENSUS)))
        else:
            first = max(reached, 1700)
            year = int(own.integers(first, max(first + 1, CENSUS)))
        if tags.get("man_made") in TANKS and not known:
            # The oil port and the chemical works began in the 1950s.
            year = max(year, int(own.integers(1952, 1980)))
        hit = []
        for fire in bombs:
            if fire.area.contains(middle) and own.random() < fire.share:
                if not known and year < fire.year:
                    year = fire.year + int(own.integers(3, 20))
                if year > fire.year:
                    hit.append(fire.year)
        if reached is not None:
            reached = min(reached, year)
        kind, height = looks(tags, shape.area, year, mean=mean, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, reached, year, hit, occupied, own)
    return out
