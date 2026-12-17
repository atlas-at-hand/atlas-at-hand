"""The houses of Lisbon that nobody knows one by one, so they are estimates (city/quarters.py).

The Iron Age village, Roman Olisipo and the town of the early Middle Ages are laid out by rule on the hill and down to the
bay, as many in each century as their quarters are thought to have had. So is the Baixa before the earthquake of 1755,
whose crooked streets Pombal's plan replaced, and so are the villages around the city and the quarters that were
cleared in the 20th century.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.city.shores import Shores

# Brutus's base, the end of Roman rule, the Muslim conquest, the Christian one and the earthquake.
ROMAN, GOTHS, MOORS, CHRISTIAN, QUAKE = -138, 450, 714, 1147, 1755
# Country houses of the Roman age, farms of the Moorish and Christian centuries, and the quintas of the nobles.
FARMS = (((-50, 200, 400, 600), 110, (14, 28)), ((800, 1100, 1300, 1500), 120, (10, 18)), ((1500, 1750, 1880, 1965), 260, (12, 26)))


def early(geography: dict, closed: BaseGeometry, seed: int = 138) -> list[Building]:
    """The town on the hill and by the bay, until the houses on today's lots take over."""
    ground = shapely.union_all([streets(geography, until=900), closed])
    return laid_out(quarters(geography["early"], lot=240), ground, geography["gardens"], _early, turns=(ROMAN, GOTHS, MOORS), rng=np.random.default_rng(seed),
                    lot=240, block=2600, lasts=(70, 220))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    if start < ROMAN:
        # Huts of stone and clay under thatch, with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6.5), rng.uniform(6, 10), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.5, 3.4), 0.9
    elif start < GOTHS:
        if throw < 0.3:
            kind, height, shape = "domus", rng.uniform(5, 8), courtyard(shape, 5)
        elif throw < 0.45:
            kind, height = "insula", rng.uniform(8, 12)
        else:
            kind, height = "house", rng.uniform(4, 7.5)
        pitch = 0.4
    elif start < MOORS:
        kind, height = ("house", rng.uniform(3.5, 6)) if throw < 0.7 else ("hut", rng.uniform(3, 4))
        pitch = 0.5
    else:
        # Whitewashed houses around a small court, with few windows to the lane, of many sizes.
        kind, height, pitch = "adobe", rng.uniform(3.4, 6.5), 0.4
        shape = courtyard(shape, 4) if throw < 0.35 else _part(shape, rng) if throw < 0.8 else shape
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def baixa(geography: dict, closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    """The Baixa before the earthquake: narrow lots between the old streets, all ended by the earthquake and the fire."""
    ground = shapely.union_all([streets(geography, until=QUAKE + 1), closed])
    found = laid_out(quarters(geography["before_quake"], lot=150), ground, [], _baixa, turns=(), rng=np.random.default_rng(seed), lot=150, block=1500, lasts=(90, 240))
    for house in found:
        house.end = min(house.end, QUAKE)
    return [h for h in found if h.end - h.start >= 4]


def _baixa(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "medieval" if start < 1500 else "plastered"
    height = rng.uniform(6, 10) if start < 1500 else rng.uniform(9, 15)
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.4)


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry, seed: int = 1100) -> list[Building]:
    """The villages around the city until it swallowed them. `centres` are places of today's oldest houses there.

    A village is denser along its street and looser at its edge, which is uneven, and each has a size of its own.
    """
    rng, tree = np.random.default_rng(seed), cKDTree(centres)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        near = tree.query_ball_point([x, y], 400)
        if len(near) > 5:
            # Where the old houses stand closest together.
            spots = centres[near]
            crowd = [len(tree.query_ball_point(s, 110)) for s in spots]
            x, y = spots[int(np.argmax(crowd))]
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * part, rng) for part in (0.55, 1.1))
        for share, shape in ((1.0, middle), (0.45, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, 380))
    return laid_out(found, closed, [], _village, turns=(), rng=rng, lot=380, lasts=(100, 240))


def _patch(x: float, y: float, r: float, rng: np.random.Generator) -> shapely.Polygon:
    """The ground of a village: longer along its street than across it, with an uneven edge."""
    angles = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    reach = r * (1 + sum(rng.uniform(-0.18, 0.18) * np.cos(k * angles + rng.uniform(0, 6)) for k in (2, 3, 4, 5, 7)))
    turn, long = rng.uniform(0, np.pi), rng.uniform(1.2, 1.8)
    ring = np.column_stack([reach * np.cos(angles) * long, reach * np.sin(angles) / long])
    cos, sin = np.cos(turn), np.sin(turn)
    return shapely.make_valid(shapely.Polygon(ring @ np.array([[cos, sin], [-sin, cos]]) + (x, y)))


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "adobe" if start < CHRISTIAN else "medieval" if start < 1550 else "plastered" if start < 1850 else "umbertine"
    height = rng.uniform(3, 5) if kind in ("adobe", "medieval") else rng.uniform(4, 8)
    return roofed(Building(_part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.4)


def _part(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The house on a lot, with its yard beside it."""
    pieces = list(halves(shape, shape.area * 0.6, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def lost(geography: dict, closed: BaseGeometry, seed: int = 1950) -> list[Building]:
    """Quarters that were cleared for squares, avenues and new blocks, with their small lots and narrow streets."""
    rng = np.random.default_rng(seed)
    found = [Quarter(q["name"], place.area(q["area"]).difference(closed), np.array([place.year(y) for y, _ in q["levels"]]), np.array([s for _, s in q["levels"]], float), 160)
             for q in geography["lost"]]
    return laid_out(found, shapely.Polygon(), [], _lost, turns=(QUAKE,), rng=rng, lot=160, block=1400, lasts=(120, 260))


def _lost(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "medieval" if start < 1500 else "plastered" if start < QUAKE else "neoclassical"
    return roofed(Building(shape, kind, rng.uniform(6, 13), start, end, seed=int(rng.integers(1, 32000))), 0.4)


def dry(houses: list[Building], shores: Shores, seed: int = 1500) -> list[Building]:
    """Houses on land won from the river start after it was land."""
    rng = np.random.default_rng(seed)
    out = []
    for house in houses:
        if won := shores.land_since(house.shape.centroid):
            house.start = max(house.start, won + int(rng.integers(1, 15)))
        if house.end - house.start >= 4:
            out.append(house)
    return out
