"""The houses of Tyre before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The island was built up so densely that its houses had many floors. Its last houses end when the city is given up in 1291, and the small town of the 18th
century grows between the lanes of today's old town. The siege of 332 BCE, the earthquakes and the end of 1291 leave heaps until a new house takes the lot.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.alexandria.waters import Wet, on_land
from atlas.derivations.antioch.fabric import farm, heaps
from atlas.derivations.cairo.fabric import lanes
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# The year after Alexander's siege, the earthquake of 551, the crusaders, the Mamluks, and the earthquakes of 1759 and 1837: houses changed with each.
ALEXANDER, QUAKE, CRUSADERS, MAMLUKS = -330, 551, 1124, 1291
TURNS = (ALEXANDER, QUAKE, CRUSADERS, MAMLUKS, 1759, 1837)
# The years after which the ruins of the houses lay about, and for how long.
FALLS = {ALEXANDER: (2, 16), QUAKE: (4, 60), 1202: (1, 8), MAMLUKS: (60, 330), 1759: (1, 8), 1837: (1, 8)}
LOT = 210
# Groups of farm houses in the plain: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-1400, -900, -332, -329), 60, (1, 4)), ((-250, 100, 500, 640), 130, (1, 5)), ((700, 1100, 1240, 1300), 70, (1, 5)), ((1650, 1850, 1950, 1990), 90, (1, 5)))


def towns(geography: dict, features: list, wet: Wet, closed: BaseGeometry, seed: int = 332) -> list[Building]:
    """Every quarter of every age, and the heaps they left. `closed` is ground without houses in every age."""
    entries = geography["towns"]
    layers = {layer: [e for e in entries if e["layer"] == layer] for layer in ("ancient", "later")}
    found = [*quarters(layers["ancient"], lot=LOT), *quarters(layers["later"], lot=LOT)]
    by_name = {e["name"]: e for e in entries}
    paths = lanes(features, shapely.union_all([place.area(e["area"]) for e in layers["later"]]), half=1.6)
    ground = []
    for quarter in found:
        later = by_name[quarter.name]["layer"] == "later"
        # The land grew and shrank by the year of each quarter, not over a generation.
        quarter.slack = by_name[quarter.name].get("slack", 4)
        quarter.area = rough(quarter.area, 7, 120)
        ground.append(closed.union(paths) if later else closed)
    SHARED.update(found=found, closed=ground, styles={e["name"]: e["style"] for e in entries}, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    # What stood on ground that sank ends with it, and nothing stands on the isthmus before there is one.
    houses = on_land([house for i in range(len(found)) for house in done[i]], wet)
    return [*houses, *on_land(heaps(houses, FALLS), wet)]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda _, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"][i], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=max(LOT, quarter.lot),
                        block=1500, gap=2.4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "shore" or start < -1500:
        # Low houses of mud brick on stone, under flat roofs of earth.
        return Building(courtyard(shape, 4.5) if throw < 0.4 else shape, "mudbrick" if rng.random() < 0.7 else "adobe", rng.uniform(3, 6), start, end, seed=seed)
    if start >= MAMLUKS:
        # The Ottoman town: houses of sandstone around small courts, under flat roofs, and later some under red tiles from Marseille.
        kind = "ashlar" if throw < 0.6 else "whitewashed" if throw < 0.85 else "bayed"
        built = Building(courtyard(shape, 3.8) if rng.random() < 0.35 else shape, kind, rng.uniform(3.4, 7.6), start, end, seed=seed)
        return roofed(built, 0.4) if start > 1860 and rng.random() < 0.45 else built
    if start < ALEXANDER - 2:
        # Towers of houses, for the island was small.
        kind = "whitewashed" if throw < 0.35 else "mudbrick" if throw < 0.75 else "adobe"
        return Building(courtyard(shape, 3.6) if rng.random() < 0.15 else shape, kind, rng.uniform(6, 13) if style == "city" else rng.uniform(3.5, 7), start, end, seed=seed)
    if start < QUAKE:
        if style == "city" and throw < 0.5:
            return roofed(Building(shape, "insula", rng.uniform(9, 16), start, end, seed=seed), 0.3)
        return roofed(Building(courtyard(shape, 4.6) if throw < 0.8 else shape, "domus", rng.uniform(4.5, 9), start, end, seed=seed), 0.32)
    if start < CRUSADERS - 25:
        # Some still as high as the houses of the Romans, for the walls left no more room.
        tall = rng.uniform(9, 17) if start > 900 and throw < 0.35 else rng.uniform(4.5, 9)
        return Building(courtyard(shape, 4) if rng.random() < 0.35 else shape, "mudbrick" if rng.random() < 0.5 else "ashlar", tall, start, end, seed=seed)
    return Building(courtyard(shape, 4) if rng.random() < 0.3 else shape, "ashlar" if throw < 0.65 else "medieval", rng.uniform(6, 14), start, end, seed=seed)


def villages(geography: dict, wet: Wet, closed: BaseGeometry, seed: int = 1187) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        stretch, turn = rng.uniform(0.6, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.6, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring.buffer(30).buffer(-30), 20, 110), years, np.array([share for _, share in entry["levels"]], float), 210))
    build = lambda _, shape, start, end, rng: farm(shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(ALEXANDER, QUAKE, MAMLUKS, 1837), rng=rng, lot=430, block=1700), wet)


def tents(geography: dict, taken: BaseGeometry, rows) -> list[Building]:
    """The tents of the refugees of 1948, in even rows, until houses of blocks took their place. How many stood in each camp is an estimate."""
    out = []
    for camp in geography["camps"]:
        first, last = place.year(camp["from"]), place.year(camp["tents_until"])
        out += rows(place.area(camp["area"]).difference(taken).buffer(-4), (5.0, 4.0), (5.0, 7.0), camp.get("bearing"), lambda shape, rng, first=first, last=last: Building(
            shape, "tent", 2.6, first, last + int(rng.integers(0, 6)), seed=int(rng.integers(1, 32000)), paved=False), camp.get("share", 0.5))
    return out
