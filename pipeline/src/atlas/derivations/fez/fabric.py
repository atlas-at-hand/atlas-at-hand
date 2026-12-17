"""The houses of Fez before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The lanes of the medina are much older than its houses, so its lots lie between today's lanes. Its houses turn inwards
around courts: the dar with a paved court, the riad with a garden. The towns, quarters, kasbahs and villages are laid
out by rule inside outlines drawn by hand, as many in each century as a quarter is thought to have had.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import hamlets, lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.damascus import fabric as damascus

# The Almoravids join the two towns, the Almohads take the city, the Marinids make it their capital, the revolt of 1465,
# the Saadians and the Alaouites take it, and the protectorate begins: houses changed with each.
TURNS = (1070, 1145, 1250, 1465, 1554, 1666, 1912)
LOT = 240
# Houses from this year on are those of the growing modern city, which the gardens do not thin.
LATE = 1912
# Groups of farm houses among the olive groves and gardens: from and until when, how many groups, and how many houses in each.
HAMLETS = (((800, 1100, 1300, 1500), 70, (2, 6)), ((1300, 1600, 1950, 2000), 110, (2, 7)))


class Fray(damascus.Fray):
    """Gardens between the houses towards the walls, so that the medina thins out into its orchards (damascus/fabric.py).

    Inside the walls of Fes el-Bali large gardens lay along the hillsides under the walls, so the share rises over a wider
    band than in Damascus.
    """

    def __init__(self, geography: dict, features: list, seed: int = 789):
        entries = geography["towns"]
        styles = {entry["name"]: entry["style"] for entry in entries}
        self.old = shapely.union_all([place.area(e["area"]) for e in entries if styles[e["name"]] == "old"])
        self.edge = self.old.boundary
        self.road = shapely.union_all([place.area(e["area"]) for e in entries if styles[e["name"]] == "road"])
        self.walled = shapely.union_all([place.area(e["area"]) for e in entries if e.get("walled")])
        lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in damascus.ROADS]
        near = self.old.buffer(damascus.EDGE)
        shapely.prepare(near)
        self.roads = shapely.union_all([line for line in lines if near.intersects(line)]).buffer(damascus.ROADSIDE)
        for shape in (self.old, self.edge, self.road, self.walled, self.roads):
            shapely.prepare(shape)
        self.grid = np.random.default_rng(seed).random((int(2 * place.HALF / damascus.PATCH) + 2,) * 2)


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, green: list[BaseGeometry], seed: int = 809) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age, and `green` is today's parks."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    walled = {entry["name"] for entry in entries if entry.get("walled")}
    found = quarters(entries, lot=LOT)
    for quarter in found:
        # Inside the walls the edge is the wall's. Outside them quarters fray into the gardens.
        if quarter.name in walled:
            quarter.area = rough(quarter.area, 8, 140)
        elif styles[quarter.name] == "road":
            quarter.area = rough(quarter.area, 25, 200)
        elif styles[quarter.name] not in ("modern",):
            quarter.area = rough(quarter.area, 60, 300)
    old = shapely.union_all([q.area for q in found if styles[q.name] in ("old", "mellah", "kasbah")])
    closed = shapely.union_all([closed, lanes(features, old, half=1.6), lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "modern"]), half=5)])
    # Today's outlines miss many old houses. Where none is mapped, an older one stays.
    open_now = shapely.union_all([*green, lanes(features, old, {"tertiary", "secondary", "primary", "trunk"}, 8)])
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        if style in ("old", "mellah") and end >= quarter.years[-1] and quarter.shares[-1] > 0 and not open_now.intersects(shape):
            end = place.NOW
        return house(style, shape, start, end, rng)

    SHARED.update(found=found, closed=closed, gardens=geography["gardens"], build=build, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(found)) for house in done[i]]
    gardens = Fray(geography, features).gardens(houses)
    return on_land([house for house, garden in zip(houses, gardens, strict=True) if not garden or house.start >= LATE], dry)


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        return laid_out([SHARED["found"][i]], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=TURNS,
                        rng=np.random.default_rng(seed), lot=340, block=2200)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tombs":
        # A whitewashed tomb, or a low wall around graves.
        return Building(courtyard(shape, 2.5) if throw < 0.4 else shape.buffer(-shape.area**0.5 * 0.25), "adobe", rng.uniform(2.2, 3.6), start, end, seed=seed, paved=False)
    if style == "modern":
        # Villas in gardens and blocks of flats of the protectorate, white with balconies.
        return Building(shape, "villa" if throw < 0.4 else "khedival", rng.uniform(7, 14), start, end, seed=seed)
    if style == "mud":
        # The houses of the villages: rammed earth and stone around a yard, one storey.
        return Building(courtyard(shape, 3.6) if throw < 0.5 else shape, "mudbrick", rng.uniform(3, 4.8), start, end, seed=seed)
    if style == "kasbah":
        # Barracks and houses of the soldiers and tribes the sultans settled in the kasbahs, low and of rammed earth.
        return Building(courtyard(shape, 3.8) if throw < 0.5 else shape, "mudbrick", rng.uniform(4, 7), start, end, seed=seed)
    if style == "mellah":
        # The houses of the Mellah look out onto the street through windows and wooden balconies.
        return Building(courtyard(shape, 4.5) if throw < 0.5 else shape, "bayed" if rng.random() < 0.75 else "adobe", rng.uniform(7.5, 12.5), start, end, seed=seed)
    if start < 1070:
        # The houses of the Idrisid towns, of rammed earth and mud brick around a court, one or two storeys.
        return Building(courtyard(shape, 4) if throw < 0.6 else shape, "mudbrick" if rng.random() < 0.6 else "adobe", rng.uniform(4, 7.5), start, end, seed=seed)
    # Courtyard houses of two and three storeys, plastered and whitewashed, blind to the lane, with a court or a garden
    # inside and flat roofs where people dry washing and sleep in summer.
    tall = rng.uniform(6.5, 10.5) if start < 1250 else rng.uniform(8, 13)
    return Building(courtyard(shape, 4.4) if throw < 0.72 else shape, "adobe" if rng.random() < 0.7 else "mudbrick", tall, start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1250) -> list[Building]:
    """The villages around Fez, each longer one way than the other and with a ragged edge (damascus/fabric.py)."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        stretch, turn = rng.uniform(0.55, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.6, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        ring = rough(ring.buffer(30).buffer(-30), 25, 100)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 220))
    build = lambda _, shape, start, end, rng: house("mud", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(1145, 1554, 1912), rng=rng, lot=430, block=1500), dry)


def farms(valley: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 31) -> list[Building]:
    """Small groups of houses among the gardens of the valley."""
    return hamlets(valley, near, dry, seed, HAMLETS)
