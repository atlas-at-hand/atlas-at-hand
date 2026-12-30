"""Trees of Ravenna: the pinewoods on the dunes, today's parks and avenues, gardens inside the walls, and poplars and willows
along the rivers and ditches. Their places are drawn by chance.

A pinewood grew with the coast, so each band of it starts some time after the sea had left its ground (`coast`). Where a wood
still stands, OpenStreetMap has its edge, and what lies outside that edge was felled in the 19th century.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import WOODS, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods, scatter
from atlas.derivations.ravenna.waters import Coast
from atlas.derivations.tokyo.waters import trees_on_land

PARKS = {"round": 0.75, "pine": 0.18, "cypress": 0.07}
ORCHARD = {"round": 0.92, "cypress": 0.08}
HEIGHTS = {"round": (7, 17), "pine": (12, 20), "cypress": (9, 16)}
# Stone pines, with oaks and ash under and between them.
PINES = {"pine": 0.78, "round": 0.22}
# The years at which a new band of dunes was wide enough for a wood, and how far it keeps from the shore, in metres.
BANDS, SHORE = (1060, 1250, 1350, 1450, 1550, 1650, 1750), 260.0
# When the parts of the old woods that are gone were felled, in the middle of a century of sales and clearing.
FELLED = 1840


def _land(coast: Coast, year: int) -> BaseGeometry:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return window.difference(coast.sea(year).buffer(SHORE))


def pinewoods(woods: Woods, trees: Planting, green: list, geography: dict, coast: Coast) -> BaseGeometry:
    """Fill `woods` with the pinewoods of all ages, and give the ground of those that stand today."""
    mapped = shapely.union_all([shape for shape, dense in green if dense <= WOODS["forest"] and shape.area > 4000])
    lands = [(year, _land(coast, year)) for year in BANDS]
    lasting = []
    for entry in geography["woods"]:
        if entry.get("today"):
            continue
        area, first, last = place.area(entry["area"]), place.year(entry["from"]), place.year(entry["last"])
        done = shapely.Polygon()
        stands_yet = mapped.intersection(area.buffer(350)) if last == place.NOW else shapely.Polygon()
        lasting.append(stands_yet)
        for year, land in lands:
            if year < first or year > last - 60:
                continue
            band = shapely.union_all([area, stands_yet]).intersection(land).difference(done)
            done = shapely.union_all([done, band])
            for shape, until in ((band.intersection(stands_yet), place.NOW), (band.difference(stands_yet), FELLED if last == place.NOW else last)):
                if shape.area > 2000:
                    woods.close(trees, shape, PINES, year, until, (13, 21))
    ground = shapely.union_all(lasting)
    since = next(place.year(e["from"]) for e in geography["woods"] if e.get("today"))
    x, y = coast.line(1850).T
    strip = shapely.Polygon([*zip(x - 1100, y, strict=True), (place.HALF, y[-1]), (place.HALF, y[0])]).buffer(0)
    by_sea = mapped.intersection(strip).difference(ground)
    if by_sea.area > 2000:
        woods.close(trees, by_sea, PINES, since, place.NOW, (9, 16))
    return shapely.union_all([ground, by_sea])


def plant(green: list, avenues: list, geography: dict, water_ages, coast: Coast, buildings: list[Building], woods: Woods) -> np.ndarray:
    trees = Planting(water_ages.today, buildings)
    rng, add = trees.rng, trees.add
    pines = pinewoods(woods, trees, green, geography, coast)
    shapely.prepare(pines)
    rest = [(shape, dense) for shape, dense in green if not pines.contains(shape.representative_point())]
    trees.parks(rest, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, mix = place.area(garden["area"]), PARKS if garden["trees"] == "park" else ORCHARD
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            kind = str(rng.choice(list(mix), p=list(mix.values())))
            low, high = HEIGHTS[kind] if garden["trees"] == "park" else (4, 8)
            add(x, y, rng.uniform(low, high), kind, first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 20)), place.NOW))
    # Rows along the ditches of the land lots.
    for x, y in rng.uniform(-place.HALF, place.HALF, (1500, 2)):
        angle = np.radians(rng.choice([24, 114]) + rng.normal(0, 8))
        start = int(rng.choice([rng.integers(-100, 200), rng.integers(1000, 1500), rng.integers(1550, 1850)]))
        end = min(start + int(rng.integers(300, 700)), 1965) if start < 1550 else int(rng.integers(1935, 1985))
        for i in range(int(rng.integers(5, 14))):
            step = i * 11 + rng.uniform(-2, 2)
            add(x + np.sin(angle) * step, y + np.cos(angle) * step, rng.uniform(8, 18), "round", start, end)
    trees.country(1500, {"round": 0.9, "pine": 0.1})
    rows = np.array(woods.rows, float)
    # A stand has its years in the last two of eight columns.
    since = trees_on_land(water_ages, np.column_stack([rows[:, :4], rows[:, 6:8], rows]))
    woods.rows = [(*row[6:12], row[4], row[5]) for row in since]
    return trees_on_land(water_ages, trees.all())
