"""The houses of Hebron before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The lots of the old town lie between today's lanes, which keep the plan of the Mamluks. Houses were of the hills' limestone in
every age: small ones wall to wall on Tell er-Rumeideh, and from the Middle Ages vaulted rooms around courts, with flat
roofs and low domes. Every quarter is laid out by rule inside an outline drawn by hand, as full in each century as it is
thought to have been.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# The fires of the Bronze Age town, the Babylonian and the Roman destructions, the Persian conquest, the crusades, the
# Khwarazmians, the Ottoman conquest, Ibrahim Pasha's sack and the new city: houses changed with each.
TURNS = (-2400, -2200, -1500, -586, -107, 68, 614, 1099, 1244, 1517, 1834, 1880)
LOT = 240
# Their edges are a wall's or a cemetery's, so they keep them.
EXACT = ("tell", "graves", "tombs")
# In these quarters old houses still stand where today's outlines show none.
WALLED = {"Haret al-Haram", "Haret al-Qazzazin", "Haret al-Aqqaba", "Haret Muheisin and Haret Qeitun", "Haret al-Masharqa"}


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, green: list[BaseGeometry], seed: int = 1313) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age, and `green` is today's parks."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    found = quarters(entries, lot=LOT)
    for quarter in found:
        # The town has no wall, and its quarters fray into the gardens and the terraces.
        if styles[quarter.name] not in EXACT:
            quarter.area = rough(quarter.area, 7 if styles[quarter.name] == "old" else 30, 140)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "old"])
    closed = shapely.union_all([closed, lanes(features, old), lanes(features, shapely.union_all([q.area for q in found if styles[q.name] in ("modern", "village")]), half=5)])
    # Today's outlines miss some old houses. Where none is mapped, an older one stays.
    open_now = shapely.union_all([*green, lanes(features, old, {"tertiary", "secondary", "primary", "trunk"}, 6)])
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        if quarter.name in WALLED and end >= quarter.years[-1] and quarter.shares[-1] > 0 and not open_now.intersects(shape):
            end = place.NOW
        return house(style, shape, start, end, rng)

    # Each quarter is laid out by a worker of its own, with a seed of its own, the largest first.
    SHARED.update(found=found, closed=closed, gardens=geography["gardens"], build=build, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    return on_land([house for i in range(len(found)) for house in done[i]], dry)


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=TURNS,
                        rng=np.random.default_rng(seed), lot=380, block=2000 if quarter.lot >= 100 else 400, gap=1.5 if quarter.lot < 100 else None)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "graves":
        # Rows of flat tombstones of pale limestone on the slope, too many to draw each: each lot is one low block.
        return Building(shape.buffer(-0.6, join_style="mitre"), "adobe", rng.uniform(0.5, 0.9), start, end, seed=seed, paved=False)
    if style == "tombs":
        # Muslim graves with a low stone box over each, and a few domed tombs.
        return Building(courtyard(shape, 2.5) if throw < 0.6 else shape, "adobe", rng.uniform(1, 2.2) if throw < 0.92 else rng.uniform(3, 5), start, end, seed=seed, paved=False)
    if style == "modern":
        # Stone houses with tiled roofs and the first blocks of flats outside the walls.
        return Building(shape, "villa" if throw < 0.6 else "khedival", rng.uniform(6.5, 11), start, end, seed=seed)
    if style == "village":
        # Village houses of rough stone, one or two storeys, with domed or flat roofs.
        return Building(courtyard(shape, 3.6) if throw < 0.3 else shape, "mudbrick", rng.uniform(3.2, 6.5), start, end, seed=seed)
    if style == "tell":
        if start < -2900:
            # Huts beside the caves of the first people.
            return Building(shape.buffer(-1.2), "mudbrick", rng.uniform(2.2, 3), start, end, seed=seed, paved=False)
        # Rooms around a yard, of rubble stone with flat roofs of beams and clay.
        return Building(courtyard(shape, 3) if throw < 0.35 and shape.area > 120 else shape, "adobe" if rng.random() < 0.25 else "mudbrick", rng.uniform(2.8, 5.2), start, end, seed=seed)
    if start < 1099:
        return Building(courtyard(shape, 4.5) if throw < 0.5 else shape, "adobe" if rng.random() < 0.3 else "mudbrick", rng.uniform(3.5, 7), start, end, seed=seed)
    # Houses of the Mamluks and the Ottomans: vaulted rooms of stone around a court, upper floors, flat roofs and low domes.
    kind = rng.choice(["bayed", "mudbrick", "adobe"], p=[0.5, 0.35, 0.15])
    return Building(courtyard(shape, 4.5) if throw < 0.5 else shape, str(kind), rng.uniform(5.5, 11), start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1596) -> list[Building]:
    """The villages around the town, each longer one way than the other and with a ragged edge."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        stretch, turn = rng.uniform(0.55, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.65, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        ring = rough(ring.buffer(30).buffer(-30), 25, 110)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 190))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(-586, 68, 614, 1099, 1517, 1880), rng=rng, lot=430, block=1500), dry)
