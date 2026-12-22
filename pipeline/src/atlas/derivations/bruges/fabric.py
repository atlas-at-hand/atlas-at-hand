"""The houses of Bruges before today's.

Most lots of the old town are medieval, so the houses before today's stand on today's outlines, cut into lots where a
later building took several. Each starts in the year the town reached its place (content/bruges/geography.yaml, `growth`).
They are of wood until a year between the order for roofs of tiles in 1417 and the time after the ban on wooden fronts of
1616 and 1634, and of brick after it. That is a rule, not a record of any one house. In the lean times after the 1540s
some lots stand empty (`occupied`). The Roman settlement, the harbours that are gone, the villages and the farms are laid
out by rule.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.amsterdam.fabric import Fires, _lots
from atlas.derivations.bruges.modern import SUBURBS, House
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, quarters

LOT = 130.0
# Wooden houses gave way to brick ones between these years.
BRICK = (1330, 1700)
# How long houses of wood and of brick stood.
LASTS = {"wood": (50, 130), "brick": (150, 320)}
SHORTEST = 12


def _wooden(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Low houses in the first centuries, two storeys and a loft from the 13th.
    low, high = (3.2, 5.0) if start < 1150 else (5.0, 8.5)
    return roofed(Building(shape, "hut" if start < 1000 else "flemish_wooden", float(rng.uniform(low, high)), start, end, seed=int(rng.integers(1, 32000))), 1.3)


def _brick(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(shape, "flemish", float(rng.uniform(5.5, 9.0)), start, end, seed=int(rng.integers(1, 32000))), 1.3)


def before(found: list[House], geography: dict, closed: BaseGeometry, seed: int = 1127) -> list[Building]:
    """The houses on the ground of today's ones, from the year the town reached them until today's was built."""
    rng, closed, fires = np.random.default_rng(seed), prep(closed), Fires.read(geography["burned"])
    years, shares = np.array(geography["occupied"], float).T
    first_town = prep(place.area(geography["growth"][2]["areas"][0]))
    out = []
    for house in found:
        at = shapely.Point(house.x, house.y)
        if house.reached is None or house.reached > SUBURBS or house.start - house.reached < SHORTEST or closed.contains(at):
            continue
        burned, inner = fires.years(at), first_town.contains(at)
        for lot in _lots(house.shape, rng):
            rank, brick, start = float(rng.random()) * (0.75 if inner else 1.0), int(rng.integers(*BRICK)), house.reached
            while house.start - start >= SHORTEST:
                wood = start < brick
                end = min(house.start, start + int(rng.integers(*LASTS["wood" if wood else "brick"])))
                fire = next((y for y in burned if start < y < end), None)
                end = fire or end
                # An empty lot stays so for its span, so a lean century shows as gaps between the houses.
                if end - start >= SHORTEST and rank < np.interp((start + end) / 2, years, shares):
                    out.append((_wooden if wood else _brick)(lot, start, end, rng))
                start = end + (int(rng.integers(1, 6)) if fire else 0)
    return out


def lost(geography: dict, closed: BaseGeometry, seed: int = 1398) -> list[Building]:
    """Quarters and harbours that are gone, their lots by rule."""
    found: list[Quarter] = quarters(geography["lost"], lot=LOT)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if start < 300:
            return roofed(Building(shape, "hut", float(rng.uniform(2.6, 3.6)), start, end, seed=int(rng.integers(1, 32000))), 1.0)
        return (_wooden if start < 1480 or rng.random() < 0.3 else _brick)(shape, start, end, rng)

    return laid_out(found, closed, [], build, turns=(), rng=np.random.default_rng(seed), lot=LOT, block=2400, lasts=(60, 180))
