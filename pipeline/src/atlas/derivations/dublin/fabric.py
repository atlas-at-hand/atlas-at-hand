"""The houses of Dublin before today's.

From the Norse town on they stand in rows along today's streets, from the year the town reached a place (london/fabric.py),
as most of the streets of the old city and of the Georgian quarters still run where they did. Before the Norse returned in
917, Áth Cliath by the ford, the monastery of Dubhlinn and the camp of 841 are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.landmarks import replaced
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.dublin.waters import Ages
from atlas.derivations.london import fabric
from atlas.derivations.paris.fabric import new_streets
from atlas.importers.osm import Feature

# The Norse were driven out in 902 and came back in 917.
TURNS = (902,)
# Houses along the streets that were cut through the old town: metres along the street and behind it, how far their fronts
# may stand from its edge, and the year from which such a street found no old houses in its way any more.
FRONT, AT, LAST_CUT = (8.5, 15.0), 3.0, 1880
# In these years the ruins of 1916 were cleared. Lower Sackville Street was built up again between 1918 and 1923.
CLEARED = (1917, 1920)
# The rows of today's streets take the town's outlines up to this year. Later quarters still stand as they were built.
ROWS = 1914


def early(geography: dict, closed: BaseGeometry, seed: int = 841) -> list[Building]:
    """Áth Cliath, the monastery of Dubhlinn and the longphort."""
    return laid_out(quarters(geography["early"], lot=220), closed, [], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=220, block=2400, lasts=(30, 80))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Houses of posts and wattle with a low roof of thatch, most of them a single room.
    kind, height = ("hut", rng.uniform(2.6, 3.8)) if rng.random() < 0.85 else ("timbered", rng.uniform(3.5, 5))
    return roofed(Building(fabric.part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 1.0)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, shore: Ages) -> list[Building]:
    """Rows along today's streets, each house after the ground it stands on was won from the water."""
    rows = {**geography, "growth": [g for g in geography["growth"] if place.year(g["year"]) <= ROWS]}
    return dry(fabric.lined(fabric.blocks_today(features, rows, closed), rows, green, seed=1170), shore)


def fronts(features: list[Feature], geography: dict, closed: BaseGeometry, seed: int = 1757) -> list[Building]:
    """The houses that went up on both sides of the streets cut through the old town, from the year of each street on."""
    rng = np.random.default_rng(seed)
    cut = [(year, line.buffer(entry.get("front", width / 2)))
           for entry, (year, width, line) in zip(geography["opened"], new_streets(geography["opened"], features), strict=True) if year < LAST_CUT]
    burned, fire = prep(place.area(geography["burned"]["area"])), place.year(geography["burned"]["from"])
    every = shapely.union_all([strip for _, strip in cut])
    near = prep(every.buffer(AT))
    out = []
    for block in fabric.blocks_today(features, geography, shapely.union_all([closed, every])):
        if not near.intersects(block):
            continue
        for shape in fabric.rows(block, *FRONT, rng):
            years = [year for year, strip in cut if shape.distance(strip) < AT]
            if years:
                start = max(years) + int(rng.integers(1, 9))
                end = fire if burned.contains(shape.centroid) else place.NOW
                out.append(roofed(Building(shape, "georgian", rng.uniform(11.5, 14.5), start, end, seed=int(rng.integers(1, 32000))), 0.6))
    return out


def shells(old: list[Building], standing: list[Building], burned: dict, seed: int = 1916) -> list[Building]:
    """The walls of the houses that the fires of 1916 burned out, until they were cleared or a new house took their place."""
    rng = np.random.default_rng(seed)
    area, fire = prep(place.area(burned["area"])), place.year(burned["from"])
    out = []
    for b in old:
        if b.end != fire or not area.contains(b.shape.centroid):
            continue
        (x, y), turn, end = b.shape.centroid.coords[0], rng.uniform(0, np.pi), int(rng.integers(*CLEARED))
        away = np.array([np.cos(turn), np.sin(turn)]) * 60
        # One breach through each house, and a height of its own for each piece of wall that is left.
        breach = shapely.LineString([(x, y) - away, (x, y) + away]).buffer(rng.uniform(0.8, 2.4))
        for wall in place.polygons(b.shape.difference(b.shape.buffer(-0.8)).difference(breach)):
            if wall.area > 2:
                out.append(Building(wall, "ruin", b.height * rng.uniform(0.25, 0.95), b.end, end, seed=b.seed, paved=False))
    return replaced(out, standing, shortest=1)


def dry(houses: list[Building], shore: Ages) -> list[Building]:
    """Houses by rule only after their ground was land."""
    for house in houses:
        if (won := shore.land_since(house.shape.centroid)) is not None:
            house.start = max(house.start, won + 2)
    return [h for h in houses if h.end - h.start >= 4]
