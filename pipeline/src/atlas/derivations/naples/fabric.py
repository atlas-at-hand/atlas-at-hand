"""The houses of Naples that nobody knows one by one, so they are estimates (city/quarters.py).

Parthenope on Pizzofalcone, the Greek and Roman port town of Puteoli and other places before the city on today's lots
are laid out by rule, as many in each century as their quarters are thought to have had. So are the low quarters by the
port that the Risanamento cleared after 1889, whose lanes its new blocks replaced, and the villages around the city.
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
from atlas.derivations.lisbon.fabric import _patch
from atlas.derivations.naples.modern import BYZANTINE, NORMAN, RISANAMENTO, ROMAN, SPANISH

# The end of the western empire.
WEST = 476
# Farms of the Greek and Roman country, of the duchy and the kingdom, and the masserie and villas of the 17th to the 20th century.
FARMS = (((-450, -100, 300, 550), 140, (12, 24)), ((900, 1200, 1400, 1650), 130, (10, 18)), ((1550, 1800, 1880, 1965), 280, (12, 26)))


def early(geography: dict, closed: BaseGeometry, seed: int = 470) -> list[Building]:
    """Parthenope, Puteoli and the Roman villas, until the houses on today's lots take over."""
    ground = shapely.union_all([streets(geography, until=1000), closed])
    return laid_out(quarters(geography["early"], lot=240), ground, geography["gardens"], _early, turns=(ROMAN, WEST, BYZANTINE), rng=np.random.default_rng(seed),
                    lot=240, block=2600, lasts=(70, 220))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    if start < -750:
        # Huts of the people of the bay before the Greeks, with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6.5), rng.uniform(6, 10), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.5, 3.4), 0.9
    elif start < ROMAN:
        # Greek houses of stone and mud brick around a court, under tiles.
        kind, height, pitch = "house", rng.uniform(3.5, 6.5), 0.4
        shape = courtyard(shape, 4) if throw < 0.3 else shape
    elif start < WEST:
        if throw < 0.3:
            kind, height, shape = "domus", rng.uniform(5, 8), courtyard(shape, 5)
        elif throw < 0.5:
            kind, height = "insula", rng.uniform(9, 14)
        else:
            kind, height = "house", rng.uniform(4, 7.5)
        pitch = 0.4
    elif start < NORMAN:
        kind, height = ("byzantine", rng.uniform(5, 9)) if throw < 0.7 else ("house", rng.uniform(3.5, 5))
        pitch = 0.45
    elif start < SPANISH:
        kind, height, pitch = "medieval", rng.uniform(6, 11), 0.4
    else:
        kind, height, pitch = "palazzo", rng.uniform(10, 18), 0.25
    building = Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, pitch) if rng.random() < 0.8 or kind in ("hut", "house") else building


def lost(geography: dict, closed: BaseGeometry, seed: int = 1889) -> list[Building]:
    """The quarters that the Risanamento cleared: small lots on crooked lanes by the port, five or six floors high by the end."""
    rng = np.random.default_rng(seed)
    found = [Quarter(q["name"], place.area(q["area"]).difference(closed), np.array([place.year(y) for y, _ in q["levels"]]), np.array([s for _, s in q["levels"]], float), 150)
             for q in geography["lost"]]
    out = laid_out(found, shapely.Polygon(), [], _lost, turns=(SPANISH,), rng=rng, lot=150, block=1400, lasts=(120, 260))
    return [h for h in out if h.end - h.start >= 4]


def _lost(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "byzantine" if start < NORMAN else "medieval" if start < SPANISH else "palazzo"
    height = rng.uniform(6, 10) if start < NORMAN else rng.uniform(8, 13) if start < SPANISH else rng.uniform(14, 21)
    building = Building(shape, kind, height, start, min(end, RISANAMENTO + int(rng.integers(0, 20))), seed=int(rng.integers(1, 32000)))
    return roofed(building, 0.4) if rng.random() < 0.3 else building


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry, seed: int = 1100, house=None) -> list[Building]:
    """The casali around the city until it swallowed them. `centres` are places of today's oldest houses there, and `house`
    makes a house of another city's villages.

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
        for part, shape in ((1.0, middle), (0.45, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * part, 380))
    return laid_out(found, closed, [], house or _village, turns=(), rng=rng, lot=380, lasts=(100, 240))


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "house" if start < BYZANTINE else "byzantine" if start < NORMAN else "medieval" if start < 1600 else "palazzo" if start < 1880 else "umbertine"
    height = rng.uniform(3, 6) if kind in ("house", "byzantine", "medieval") else rng.uniform(6, 11)
    building = Building(part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, 0.4) if rng.random() < 0.6 else building


def part(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The house on a lot, with its yard beside it."""
    pieces = list(halves(shape, shape.area * 0.6, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def dry(houses: list[Building], shores: Shores, seed: int = 1500) -> list[Building]:
    """Houses on land won from the sea start after it was land."""
    rng = np.random.default_rng(seed)
    out = []
    for house in houses:
        if won := shores.land_since(house.shape.centroid):
            house.start = max(house.start, won + int(rng.integers(1, 15)))
        if house.end - house.start >= 4:
            out.append(house)
    return out
