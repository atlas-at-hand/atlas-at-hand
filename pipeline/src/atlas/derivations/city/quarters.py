"""Houses of which nobody knows each: lots laid out by rule, as many of them built on in each year as a quarter is thought to have had.

content/<city>/geography.yaml says for each quarter what share of its lots was built on in a year. Every lot has a rank
of its own, and a house stands on it while the share is above that rank, so a quarter empties and fills again lot by
lot. The same seed always gives the same city.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard, lots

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
    # Within how many years after the levels say so a lot is built on or left.
    slack: int = 8

    def spans(self, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
        """The years in which more than `rank` of the quarter was built on."""
        every = np.arange(self.years[0], self.years[-1] + 1)
        on = np.interp(every, self.years, self.shares) > rank
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
        return [(int(every[a]) + int(rng.integers(0, self.slack)), int(every[min(b, len(every) - 1)]) + int(rng.integers(0, self.slack))) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def quarters(entries: list[dict], lot: float = LOT) -> list[Quarter]:
    """The quarters with their own land. What two of them hold belongs to the first."""
    out, before = [], shapely.Polygon()
    for entry in entries:
        shape = place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(Quarter(entry["name"], shape.difference(before), years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", lot),
                           entry.get("slack", 8)))
        before = before.union(shape)
    return out


def streets(geography: dict, until: int) -> BaseGeometry:
    """The ground of the hand-drawn streets that were there before a year."""
    return shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1, cap_style="flat") for s in geography["streets"] if place.year(s["from"]) < until])


def laid_out(found: list[Quarter], closed: BaseGeometry, gardens: list[dict], build: Callable[..., Building], *, turns: tuple[int, ...],
             rng: np.random.Generator, lot: float = LOT, block: float = 3900, lasts: tuple[int, int] = LASTS,
             rank: Callable[[Quarter, shapely.Polygon, float], float] | None = None,
             ranks: Callable[[Quarter, list[shapely.Polygon], np.random.Generator], np.ndarray] | None = None,
             gap: float | None = None, shortest: int = 12) -> list[Building]:
    """Houses on the lots of the quarters. Nothing stands on `closed` land, or in a garden while there was one.

    `build` makes a house from its quarter, its lot and its years. The age that a house belongs to ends with it, so no
    house lasts far beyond one of `turns`. A lot's rank is drawn by chance, unless `ranks` gives those of a quarter's lots
    at once, between 0 and 1, so that a quarter can fill in the order that it grew. `rank` can then change a lot's rank,
    for example so that the lots along a lane fill first. `gap` is the width of the alleys between blocks, else 5 metres,
    or 12 between the large lots of palaces. A house that would stand for fewer than `shortest` years is left out.
    """
    parks = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in gardens]
    out: list[Building] = []
    for quarter in found:
        pieces = lots(quarter.area.difference(closed), block=max(block, quarter.lot * 1.5), lot=quarter.lot, gap=gap if gap is not None else 5 if quarter.lot <= lot else 12, rng=rng)
        given = None
        if ranks is not None:
            pieces = list(pieces)
            given = iter(ranks(quarter, pieces, rng).tolist())
        for shape in pieces:
            first, at = (rng.random() if given is None else next(given)), shape.representative_point()
            for start, end in quarter.spans(rank(quarter, shape, first) if rank else first, rng):
                for garden_from, garden_to, garden in parks:
                    if garden.contains(at):
                        # A garden ends what stood there, and what came before it may stay until then.
                        if start < garden_from:
                            end = min(end, garden_from)
                        elif start < garden_to:
                            start = garden_to
                while end - start >= shortest:
                    until = end if end - start < lasts[1] else start + int(rng.integers(*lasts))
                    for turn in turns:
                        if start < turn - 30 < until:
                            until = turn + int(rng.integers(-25, 60))
                    out.append(build(quarter, shape, start, min(until, end), rng))
                    start = until
    return out


def farms(sea: BaseGeometry, near: BaseGeometry, ages: tuple, seed: int = 12) -> list[Building]:
    """Country houses and farmhouses, scattered over the land around the city.

    Each of `ages` has the years in which its farms began and ended, how many there were, and the length of their sides.
    """
    rng = np.random.default_rng(seed)
    out = []
    town, water = prep(near.buffer(150)), prep(sea.buffer(60))
    for years, count, size in ages:
        for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (count, 2)):
            at = shapely.Point(x, y)
            if town.contains(at) or water.contains(at):
                continue
            start, end = int(rng.integers(years[0], years[1])), int(rng.integers(years[2], years[3]))
            shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(*size), rng.uniform(*size), rng.uniform(0, 90)))
            out.append(roofed(Building(courtyard(shape, 6), "farm", rng.uniform(4, 7), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.36))
    return out
