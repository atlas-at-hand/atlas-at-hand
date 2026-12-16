"""The houses of Byzantion and of the Byzantine city. Nobody knows each of them, so they are estimates.

Lots are laid out by rule between the known streets. content/constantinople/geography.yaml says for each quarter what
share of its lots was built on in a year. Every lot has a rank of its own, and a house stands on it while the share is
above that rank, so a quarter empties and fills again lot by lot. The same seed always gives the same city.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard, lots

# The emperors' city had other houses than the Greek one before it, and the crowded blocks of its first centuries did not return.
CAPITAL, SHRUNKEN = 330, 700
# A house did not last forever: after about this many years another one stands on the lot.
LASTS = (220, 520)
LOT = 360


@dataclass
class Quarter:
    name: str
    area: BaseGeometry
    years: np.ndarray
    shares: np.ndarray
    # Square metres of a lot, larger in a palace.
    lot: float

    def spans(self, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
        """The years in which more than `rank` of the quarter was built on."""
        every = np.arange(self.years[0], self.years[-1] + 1)
        on = np.interp(every, self.years, self.shares) > rank
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
        return [(int(every[a]) + int(rng.integers(0, 8)), int(every[min(b, len(every) - 1)]) + int(rng.integers(0, 8))) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def quarters(entries: list[dict]) -> list[Quarter]:
    """The quarters with their own land. What two of them hold belongs to the first."""
    out, before = [], shapely.Polygon()
    for entry in entries:
        shape = place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(Quarter(entry["name"], shape.difference(before), years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", LOT)))
        before = before.union(shape)
    return out


def byzantine(geography: dict, sea: BaseGeometry, walls: BaseGeometry, seed: int = 330) -> list[Building]:
    """`sea` is the water before any land was won from it."""
    rng = np.random.default_rng(seed)
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1, cap_style="flat") for s in geography["streets"] if place.year(s["from"]) < 1400])
    closed = shapely.union_all([streets, walls, sea.buffer(8)])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    out: list[Building] = []
    for quarter in quarters(geography["byzantine"]):
        for shape in lots(quarter.area.difference(closed), block=max(3900, quarter.lot * 1.5), lot=quarter.lot, gap=5 if quarter.lot == LOT else 12, rng=rng):
            rank, at = rng.random(), shape.representative_point()
            for start, end in quarter.spans(rank, rng):
                for garden_from, garden_to, garden in gardens:
                    if garden.contains(at):
                        # A garden ends what stood there, and what came before it may stay until then.
                        if start < garden_from:
                            end = min(end, garden_from)
                        elif start < garden_to:
                            start = garden_to
                while end - start >= 12:
                    until = end if end - start < LASTS[1] else start + int(rng.integers(*LASTS))
                    # The age that a house belongs to ends with it.
                    for turn in (CAPITAL, SHRUNKEN):
                        if start < turn - 30 < until:
                            until = turn + int(rng.integers(-25, 60))
                    out.append(house(shape, start, min(until, end), rng) if quarter.lot == LOT else hall(shape, start, min(until, end), rng))
                    start = until
    return out


def house(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    if start < CAPITAL - 30:
        kind, height, shape = "house", rng.uniform(4, 7.5), courtyard(shape, 5.0) if throw < 0.5 else shape
    elif start < SHRUNKEN - 60:
        # Blocks of flats, houses of the rich around a court, and simpler ones.
        if throw < 0.3:
            kind, height = "insula", rng.uniform(10, 17)
        elif throw < 0.45:
            kind, height, shape = "domus", rng.uniform(6, 10), courtyard(shape, 6.5)
        else:
            kind, height = "byzantine", rng.uniform(6, 12)
    else:
        kind, height, shape = "byzantine", rng.uniform(4.5, 9.5), courtyard(shape, 5.5) if throw < 0.2 else shape
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.36)


def hall(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A hall of the palace, or a wing of rooms around a court."""
    shape = courtyard(shape, 9) if rng.random() < 0.6 else shape
    return roofed(Building(shape, "byzantine", rng.uniform(8, 15), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.36)


def farms(sea: BaseGeometry, near: BaseGeometry, seed: int = 12) -> list[Building]:
    """Country houses of the Roman age and farmhouses since the Middle Ages, scattered over the land around the city."""
    rng = np.random.default_rng(seed)
    out = []
    town, water = prep(near.buffer(150)), prep(sea.buffer(60))
    for years, count, size in (((-100, 350, 560, 900), 190, (16, 32)), ((900, 1200, 1204, 1453), 110, (12, 22)), ((1500, 1800, 1930, 1965), 260, (10, 20))):
        for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (count, 2)):
            at = shapely.Point(x, y)
            if town.contains(at) or water.contains(at):
                continue
            start, end = int(rng.integers(years[0], years[1])), int(rng.integers(years[2], years[3]))
            shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(*size), rng.uniform(*size), rng.uniform(0, 90)))
            out.append(roofed(Building(courtyard(shape, 6), "farm", rng.uniform(4, 7), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.36))
    return out
