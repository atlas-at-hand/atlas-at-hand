"""The houses of Aleppo before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The lots of the walled town lie between today's lanes, which keep the grid of Hellenistic Beroea in the west. The houses are of
limestone under flat roofs and turn inwards around courts. The suburbs, the houses on the hill of the citadel, the villages and the
farms along the Quwayq are laid out by rule inside outlines drawn by hand, as many in each century as a quarter is thought to have had.
The gardens between the houses at the edge of the town, the villages and the farms are those of Damascus (damascus/fabric.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.aleppo.modern import stone
from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.damascus import fabric as damascus

# The Hittites, the Seleucids, the Persians, the Arab conquest, the Byzantine sack, the earthquake of 1138, the Mongols, Timur, the
# Ottomans and the earthquake of 1822: houses changed with each.
TURNS = (-1595, -300, 540, 637, 962, 1138, 1260, 1400, 1516, 1822)
LOT = 260
# Gardens outside the walls took this share of the lots that they took at Damascus.
GREEN = 0.7


class Fray(damascus.Fray):
    """Gardens between the houses towards the edge of the suburbs. Inside the walls no lot is a garden."""

    def __init__(self, geography: dict, features: list):
        super().__init__(geography, features)
        self.walled = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t.get("walled") or t["name"] == "Citadel"])
        shapely.prepare(self.walled)

    def shares(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return np.where(shapely.contains(self.walled, shapely.points(x, y)), 0, super().shares(x, y) * GREEN)


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, green: list[BaseGeometry], seed: int = 962) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age, and `green` is today's parks."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    firm = {entry["name"] for entry in entries if entry.get("walled") or entry["name"] == "Citadel"}
    found = quarters(entries, lot=LOT)
    for quarter in found:
        # Inside the walls the edge is the wall's. Outside them quarters fray into the gardens.
        if quarter.name not in firm and styles[quarter.name] != "modern":
            quarter.area = rough(quarter.area, 30, 220)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "old"])
    closed = shapely.union_all([closed, lanes(features, old), lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "modern"]), half=5)])
    # Today's outlines miss some old houses. Where none is mapped, an older one stays, but not in a park or on a wide street.
    open_now = shapely.union_all([*green, lanes(features, old, {"tertiary", "secondary", "primary", "trunk"}, 8)])
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        if style in ("old", "tombs") and end >= quarter.years[-1] and quarter.shares[-1] > 0 and not open_now.intersects(shape):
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
    houses = [house for i in range(len(found)) for house in done[i]]
    gardens = Fray(geography, features).gardens(houses)
    return on_land([house for house, garden in zip(houses, gardens, strict=True) if not garden or house.start >= damascus.LATE], dry)


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=TURNS, rng=np.random.default_rng(seed), lot=380, block=2400)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tombs":
        # Low tombs of limestone in walled yards, and a few with a dome's height.
        return Building(courtyard(shape, 2.5) if throw < 0.6 else shape, "adobe", rng.uniform(1, 2.2) if throw < 0.93 else rng.uniform(3, 4.5), start, end, seed=seed, paved=False)
    if style == "modern":
        # Houses of dressed stone and the first blocks of flats on European lines.
        return Building(shape, "villa" if throw < 0.35 else "khedival", rng.uniform(7, 13), start, end, seed=seed)
    if style == "road":
        return Building(courtyard(shape, 3.8) if throw < 0.35 else shape, "mudbrick" if rng.random() < 0.6 else "baghdadi", rng.uniform(3.2, 5.5), start, end, seed=seed)
    if start < -300:
        # Houses of the Bronze and Iron Age: mud brick on footings of stone, around a yard.
        return Building(courtyard(shape, 3.6) if throw < 0.5 else shape, "mudbrick", rng.uniform(3, 5.8), start, end, seed=seed)
    if start < 637:
        # Hellenistic, Roman and Byzantine houses around a court.
        return Building(courtyard(shape, 4.2) if throw < 0.65 else shape, "baghdadi" if rng.random() < 0.6 else "mudbrick", rng.uniform(3.8, 7.5), start, end, seed=seed)
    if start < 1150:
        return Building(courtyard(shape, 4.2) if throw < 0.6 else shape, "baghdadi" if rng.random() < 0.5 else "mudbrick", rng.uniform(4, 7.5), start, end, seed=seed)
    # Medieval and Ottoman houses: blank walls of limestone on the lane, and inside a court with a fountain and trees.
    return Building(courtyard(shape, 4.3) if throw < 0.68 else shape, stone(rng), rng.uniform(5, 9), start, end, seed=seed)
