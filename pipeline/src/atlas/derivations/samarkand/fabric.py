"""The houses of Samarkand before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Houses of rammed earth and mud brick with flat roofs of earth, around a yard, stand on Afrasiab until 1220, in the
suburbs below it, and in the city inside Timur's wall, between today's lanes where the city has them. Gardens and
orchards take more and more of the lots away from the bazaars, so that the town thins out towards its walls. The
Russian town has houses of brick under iron roofs in gardens along its avenues. Villages and farms lie among the
orchards of the oasis.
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
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# Alexander, the Arabs, the Mongols, Timur, the Shaybanids, the empty years of the 18th century and the Russians:
# houses changed with each.
TURNS = (-329, 712, 1220, 1370, 1500, 1720, 1868)
LOT = 300
WALLED = {"Afrasiab", "Kok Saray", "Old city"}
# The bazaars, from the Registan by Timur's street to the Siab bazaar, and on Afrasiab from the citadel to the south
# gate: houses stood closest along them, and gardens took more of the lots away from them.
SPINES = (((39.6550, 66.9760), (39.6612, 66.9800)), ((39.6745, 66.9850), (39.6640, 66.9880)))
# Metres between the points of the field that decides where gardens lie, so that they come in patches, and over how many
# metres from the bazaar more and more lots are gardens, up to the share in the second number.
PATCH, OPEN = 240.0, (1300.0, 0.55)
# Groups of farm houses among the orchards: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-500, 0, 1220, 1225), 120, (2, 5)), ((700, 1100, 1220, 1260), 140, (2, 6)), ((1300, 1600, 1720, 1960), 180, (2, 7)),
           ((1760, 1880, 1950, 2000), 160, (2, 7)))


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, seed: int = 1370) -> tuple[list[Building], list[Building]]:
    """Every town and quarter of the geography, and the lots that were gardens instead. `closed` is ground without houses in every age."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    found = quarters(entries, lot=LOT)
    for quarter in found:
        # Inside walls the edge is the wall's. Outside them the quarters fray into the orchards.
        quarter.area = rough(quarter.area, 10 if quarter.name in WALLED else 60, 160 if quarter.name in WALLED else 320)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "old"])
    closed = shapely.union_all([closed, lanes(features, old), lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "russian"]), half=6)])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    # Each quarter is laid out by a worker of its own, with a seed of its own, the largest first.
    SHARED.update(found=found, closed=closed, gardens=geography["gardens"], build=build, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = on_land([house for i in range(len(found)) for house in done[i]], dry)
    garden = Gardens(geography).of(houses)
    return [h for h, g in zip(houses, garden, strict=True) if not g], [h for h, g in zip(houses, garden, strict=True) if g]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        return laid_out([SHARED["found"][i]], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=TURNS,
                        rng=np.random.default_rng(seed), lot=380, block=2400)


class Gardens:
    """Which lots were gardens and orchards instead of houses.

    Where they lay is a guess. A smooth random field, the same in every age, decides: few near the bazaars, more and
    more away from them, so that each town thins out towards its walls. In the Russian town every lot has a garden
    around its house, so none is left out there.
    """

    def __init__(self, geography: dict, seed: int = 1404):
        self.spines = shapely.union_all([shapely.LineString([place.spot(p) for p in spine]) for spine in SPINES])
        self.old = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] in ("old", "sogdian")])
        shapely.prepare([self.spines, self.old])
        self.grid = np.random.default_rng(seed).random((int(2 * place.HALF / PATCH) + 2,) * 2)

    def field(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        fx, fy = (x + place.HALF) / PATCH, (y + place.HALF) / PATCH
        i, j = np.clip(fx.astype(int), 0, len(self.grid) - 2), np.clip(fy.astype(int), 0, len(self.grid) - 2)
        u, v = fx - i, fy - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = self.grid
        smooth = (g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v
        # A little chance of each lot's own, the same in every age, so that the edge of a garden is ragged.
        jitter = (np.sin(np.round(x) * 12.9898 + np.round(y) * 78.233) * 43758.5453) % 1 - 0.5
        return smooth + 0.16 * jitter

    def of(self, houses: list[Building]) -> np.ndarray:
        if not houses:
            return np.zeros(0, bool)
        x, y = np.array([b.shape.centroid.coords[0] for b in houses]).T
        points = shapely.points(x, y)
        reach, most = OPEN
        share = np.clip((shapely.distance(self.spines, points) - 120) / reach, 0, 1) * most * shapely.contains(self.old, points)
        late = np.array([b.start >= 1900 for b in houses])
        return (self.field(x, y) < share) & ~late


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "sogdian" or start < 712:
        # Houses of rammed earth and mud brick of two floors, flat roofed, many around a yard, as dug on Afrasiab.
        return Building(courtyard(shape, 4.5) if throw < 0.45 else shape, "rammed" if rng.random() < 0.55 else "mudbrick", rng.uniform(4.5, 8.5), start, end, seed=seed)
    if style == "palace":
        # Halls and courts of the palace and the household, of fired brick, many faced with tiles.
        return Building(courtyard(shape, 7) if throw < 0.6 else shape, "baghdadi", rng.uniform(6, 10), start, end, seed=seed, paved=False)
    if style == "russian":
        # A house of one floor, of fired brick under an iron roof, in its garden.
        small = shapely.affinity.scale(shape, 0.62, 0.62)
        return roofed(Building(small, "pastel" if rng.random() < 0.75 else "khedival", rng.uniform(4.2, 6.5), start, end, seed=seed, paved=False), 0.35)
    if style == "village":
        return Building(courtyard(shape, 4) if throw < 0.35 else shape, "mudbrick", rng.uniform(3, 4.8), start, end, seed=seed, paved=False)
    # The houses of the city: mud brick on a frame of timber around a yard, with flat roofs of earth. The rich had rooms of
    # fired brick with painted ceilings.
    kind = "mudbrick" if rng.random() < (0.85 if start < 1400 else 0.75) else "baghdadi"
    return Building(courtyard(shape, 4.5) if throw < 0.55 else shape, kind, rng.uniform(3.8, 7), start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    """The villages of the oasis, each longer one way than the other and with a ragged edge."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        stretch, turn = rng.uniform(0.55, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.6, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        ring = rough(ring.buffer(40).buffer(-40), 30, 110)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        # Each village a little fuller or emptier than the others.
        shares = np.array([share for _, share in entry["levels"]], float) * rng.uniform(0.8, 1.15)
        entries.append(Quarter(entry["name"], ring, years, shares, 220))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(712, 1220, 1720), rng=rng, lot=430, block=1500), dry)


def farms(valley: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 13) -> list[Building]:
    """Small groups of mud houses among the orchards."""
    return hamlets(valley, near, dry, seed, HAMLETS)

