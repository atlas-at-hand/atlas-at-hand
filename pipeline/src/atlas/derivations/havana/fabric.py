"""The houses of Havana before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The Taíno and those before them lived in small villages of bohíos, huts of poles and palm leaves. The Spanish town of
1519 began with the same huts and with houses of boards under palm thatch; after the raid of 1555 stone, rammed earth
and tiles came slowly, first around the squares. Inside the walls the houses of the 17th and 18th centuries stand wall to
wall around patios, low at first, then with a second floor and balconies, under tiles or flat roofs (azoteas). Outside the
walls the quarters were of wood and thatch until the 19th century filled them with masonry. Lots lie between today's
streets in every age, since the old town keeps its grid. Sugar mills, tobacco farms and small holdings lie over the
country until the city reaches them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.cusco.fabric import lanes
from atlas.derivations.mexico_city.fabric import town
from atlas.importers.osm import Feature

FOUNDED = 1519
# The town of the Spanish, the raid of 1555, the first masonry, the British year and the end of the walls: houses changed with each.
TURNS = (FOUNDED, 1555, 1650, 1762, 1863)
LOT = 340
# The share of the houses that were huts or boards under palm thatch, by year: in the old town, and outside the walls.
THATCH = {"old": ((1519, 1.0), (1555, 0.95), (1600, 0.7), (1650, 0.4), (1700, 0.15), (1750, 0.0)),
          "out": ((1519, 1.0), (1700, 0.9), (1770, 0.7), (1820, 0.45), (1860, 0.12), (1890, 0.0))}


def smaller(shape: shapely.Polygon, rng: np.random.Generator, least: float = 0.5, most: float = 0.75) -> shapely.Polygon:
    """A house that leaves a yard on its lot."""
    part = rng.uniform(least, most)
    return clean(shapely.affinity.scale(shape, part, part), 0.4) or shape


def bohios(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """One to three huts of poles and palm leaves around a yard: round caneyes and long bohíos."""
    x0, y0, x1, y1 = lot.bounds
    out: list[Building] = []
    for _ in range(int(rng.integers(1, 4))):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if rng.random() < 0.5:
            hut = shapely.Point(x, y).buffer(rng.uniform(2.6, 4.5), quad_segs=2)
        else:
            hut = place.rectangle(x, y, rng.uniform(4.5, 6), rng.uniform(7, 11), rng.uniform(0, 180))
        hut = shapely.geometry.polygon.orient(hut)
        if lot.buffer(2).contains(hut) and all(hut.distance(b.shape) > 1.5 for b in out):
            out.append(roofed(Building(hut, "hut", rng.uniform(2, 2.6), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.1))
    return out


def thatched(where: str, year: int) -> float:
    years, shares = zip(*THATCH[where], strict=True)
    return float(np.interp(year, years, shares))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """A house on its lot in a year, by the part of the city: `old` inside the walls, `out` the quarters outside them,
    `villa` the houses in gardens of El Cerro and Vedado, and `village` the towns around the bay."""
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < FOUNDED:
        return bohios(shape, start, end, rng)
    if rng.random() < thatched("old" if style == "old" else "out", start):
        lot = smaller(shape, rng)
        return [roofed(Building(lot, "hut" if throw < 0.6 or start < 1560 else "wooden", rng.uniform(2.6, 3.6), start, end, seed=seed, paved=style == "old"), 0.9)]
    if style == "villa":
        # Country houses of the rich behind porches of columns, in gardens.
        return [roofed(Building(smaller(shape, rng, 0.6, 0.8), "neoclassical" if throw < 0.6 else "villa", rng.uniform(5.5, 10), start, end, seed=seed, paved=False), 0.35 if throw > 0.45 else 0.0)]
    if style == "old":
        # Around a patio: one floor at first, then two, with an entresol between them in the largest.
        tall = rng.uniform(4.4, 6.5) if start < 1700 or rng.random() < 0.35 else rng.uniform(8, 12)
        kind = "whitewashed" if throw < (0.6 if start < 1760 else 0.3) else "venetian" if throw < 0.75 else "neoclassical"
        made = Building(courtyard(shape, rng.uniform(5, 7)) if rng.random() < 0.85 else shape, kind, tall, start, end, seed=seed)
        return [roofed(made, 0.45) if rng.random() < (0.75 if start < 1780 else 0.35) else made]
    tall = rng.uniform(4.2, 5.8) if style == "village" or start < 1850 or rng.random() < 0.5 else rng.uniform(8, 11)
    kind = "whitewashed" if throw < 0.3 else "neoclassical" if throw < 0.75 else "venetian"
    made = Building(courtyard(shape, 5) if throw < 0.6 and style != "village" else shape, kind, tall, start, end, seed=seed)
    return [roofed(made, 0.45) if rng.random() < (0.7 if style == "village" else 0.35) else made]


def _made(found: list[Quarter], styles: dict[str, str], closed: BaseGeometry, gardens: list[dict], block: float, seed: int) -> list[Building]:
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        made.extend(house(styles[quarter.name], shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(found, closed, gardens, build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=block, lasts=(110, 260))
    return [b for b in made if b.end - b.start >= 4]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, gardens: list[dict], seed: int = FOUNDED) -> list[Building]:
    """The town inside the walls and the quarters outside them, on lots between today's streets. `closed` is ground
    without houses in every age, and nothing stands in a garden while it is one."""
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])
    return _made(found, {t["name"]: t["style"] for t in geography["towns"]}, closed, gardens, 5000, seed)


def villages(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1510) -> list[Building]:
    """The villages of the Taíno, and the towns around the harbour and along the roads until the city reached them."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in geography["villages"]:
        ring = town(place.spot(entry["at"]), entry["size"], entry.get("turn", 0), rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        found.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", 420)))
    spanish = shapely.union_all([q.area for q in found if q.years[-1] > FOUNDED + 60])
    closed = shapely.union_all([closed, lanes(features, spanish)])
    return _made(found, {e["name"]: "village" for e in geography["villages"]}, closed, [], 2600, seed)
