"""Trees of Amsterdam: the elms and limes along the canals, the gardens behind the houses of the old town, today's parks
and avenues, the woods of our time, and a few around the farms of the polders, which have hardly any trees."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

NORTHERN = {"round": 0.92, "pine": 0.08}
# Trees were planted along the canals from the 17th century, this far from the water's edge and apart, in metres.
QUAY, APART = 4.5, 10.0
# Only canals narrower than this, in metres, and only inside this many metres of the Dam.
CANAL, REACH = 60.0, 2600.0
# Square metres of the old town for each tree in its gardens, the last outline of the town that has them, and the years
# between which the gardens were built over.
GARDEN, GARDENS_UNTIL, BUILT_OVER = 420.0, 1665, (1650, 1880)


def _canals(water: shores.Waters) -> list[tuple[shapely.LineString, int]]:
    """The banks of the canals in the old city, each with the year from which it held water."""
    near = shapely.Point(0, 0).buffer(REACH)
    canals = water.today.intersection(near)
    narrow = canals.difference(canals.buffer(-CANAL / 2).buffer(CANAL / 2 + 2))
    out = []
    for part in (shapely.geometry.polygon.orient(p) for p in place.polygons(narrow)):
        if part.area < 800:
            continue
        at = part.representative_point()
        since = 1300
        for until, shape in water.ages:
            if not shape.contains(at):
                since = until
        for ring in (part.exterior, *part.interiors):
            out.append((shapely.LineString(ring.coords), since))
    return out


def plant(green: list, avenues: list, geography: dict, water: shores.Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1613)
    rng, add = trees.rng, trees.add
    for bank, since in _canals(water):
        planted = max(since, 1615) + int(rng.integers(5, 30))
        for at in np.arange(rng.uniform(0, APART), bank.length, APART):
            p, q = bank.interpolate(at), bank.interpolate(min(at + 1, bank.length))
            dx, dy = q.x - p.x, q.y - p.y
            length = max(np.hypot(dx, dy), 1e-6)
            # The rings of water run anticlockwise, so the land lies to their right.
            add(p.x + dy / length * QUAY, p.y - dx / length * QUAY, rng.uniform(11, 17), "round", planted, place.NOW)
    _gardens(geography, add, rng)
    trees.parks(green, NORTHERN)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 15), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    trees.country(900, NORTHERN)
    return trees.all()


def _gardens(geography: dict, add, rng: np.random.Generator) -> None:
    """Fruit trees and a few elms in the long gardens behind the houses on the dikes and canals, from a few decades after
    the town reached a place until the gardens were built over. Planting keeps each tree only while no house stands on it."""
    squares = shapely.union_all([place.area(s["area"]) for s in geography["squares"]]).buffer(8)
    before = shapely.Polygon()
    for step in sorted(geography["growth"], key=lambda g: place.year(g["year"])):
        year = place.year(step["year"])
        if year > GARDENS_UNTIL:
            break
        town = shapely.union_all([place.area(a) for a in step.get("areas", [])])
        new = town.difference(before).difference(squares)
        before = shapely.union_all([before, town])
        for x, y in scatter(new, int(new.area / GARDEN), rng):
            add(x, y, rng.uniform(5, 10), "round", year + int(rng.integers(10, 40)), int(rng.integers(*BUILT_OVER)))
