"""The houses of Samarra and the towns around it before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The caliphs' city was laid out at once: long avenues, straight streets between them, and quarters for each regiment with the houses of
its men in rows. Houses stood on one floor around courts, behind walls of rammed earth and mud brick. When the court went back to Baghdad
they were left, and their walls sank to low banks. Nobody built over most of them, so they still show from the air. The map keeps such a
bank on every lot until something new takes the ground.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.babylon.river import on_land
from atlas.derivations.cairo.fabric import hamlets, lanes
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.landmarks import replaced
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count

# The court leaves, the Mongols come, the town gets its wall, and the first quarters outside it: houses changed with each.
TURNS = (892, 1258, 1834, 1925)
LOT = 520
# Houses of the caliphs' city that ended leave a heap for some decades, and then a bank this high, in metres.
HEAP, BANK, HIGHEST = (60, 200), (0.45, 1.0), 2.8
# From this year on the town around the shrine took the bricks and the ground of what lay there.
TOWN = 944
# Styles whose houses leave banks.
LEAVES = ("abbasid", "sasanian")
# Groups of huts among the fields and palms: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-5500, -5200, -4500, -4000), 30, (3, 8)), ((-2900, -2500, -1800, -1400), 40, (3, 8)), ((-900, -600, -100, 200), 60, (3, 8)),
           ((250, 550, 750, 832), 130, (3, 9)), ((840, 900, 1100, 1300), 120, (3, 8)), ((1300, 1650, 1800, 1930), 90, (3, 8)),
           ((1780, 1920, 1955, 1995), 150, (3, 9)))


def towns(geography: dict, features: list, waters: Waters, closed: BaseGeometry, seed: int = 836) -> list[Building]:
    """Every quarter of every age, and the banks they left."""
    entries = geography["towns"]
    # The town around the shrine has all its ground, though the caliphs' quarters lay there before it.
    own = [e for e in entries if e["style"] == "town"]
    entries = [*(e for e in entries if e["style"] != "town"), *own]
    found = [*quarters(entries[: -len(own)], lot=LOT), *quarters(own, lot=LOT)]
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 12, 170)
    styles = {e["name"]: e["style"] for e in entries}
    # The lanes of the old town are older than its houses.
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "town"]))])
    SHARED.update(found=found, closed=closed, styles=styles, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    town = [b for i, quarter in enumerate(found) if styles[quarter.name] == "town" for b in on_land(done[i], waters)]
    ground = prep(shapely.union_all([q.area for q in found if styles[q.name] == "town"]))
    before, left = [], []
    for i, quarter in enumerate(found):
        if styles[quarter.name] == "town":
            continue
        kept = on_land(done[i], waters)
        before += kept
        if styles[quarter.name] in LEAVES:
            left += banks(kept)
    for b in left:
        if ground.intersects(b.shape):
            b.end = min(b.end, TOWN + b.seed % 120)
    return [*town, *replaced([*before, *(b for b in left if b.end - b.start >= 4)], town)]


def built_over(old: list[Building], new: list[Building], near: float = 35, few: int = 3) -> None:
    """Ends the banks between later houses, where the ground was levelled for streets and yards, once `few` houses stand within `near` metres."""
    if len(new) < few:
        return
    tree = cKDTree([b.shape.centroid.coords[0] for b in new])
    starts = np.array([b.start for b in new])
    for b in old:
        if b.paved or b.height > HIGHEST:
            continue
        around = tree.query_ball_point(b.shape.centroid.coords[0], near + np.sqrt(b.shape.area) / 2)
        if len(around) >= few:
            b.end = min(b.end, int(np.sort(starts[around])[few - 1]))


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT,
                        block=5200 if style == "abbasid" else 2600, gap=7 if style == "abbasid" else 4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "abbasid":
        # One floor around a court, behind a blank wall.
        return Building(courtyard(shape, 5.2) if throw < 0.86 else shape, "mudbrick", rng.uniform(3.6, 5), start, end, seed=seed)
    if style == "sasanian":
        return Building(courtyard(shape, 4.4) if throw < 0.6 else shape, "mudbrick", rng.uniform(3, 4.6), start, end, seed=seed)
    if style == "town":
        # Houses of old bricks from the ruins around a court, some with wooden bays over the lane.
        kind = "bayed" if start > 1700 and throw < 0.3 else "mudbrick"
        return Building(courtyard(shape, 4.2) if throw < 0.6 else shape, kind, rng.uniform(4, 8), start, end, seed=seed)
    return Building(courtyard(shape, 3.6) if throw < 0.25 else shape, "mudbrick", rng.uniform(2.6, 4), start, end, seed=seed)


def banks(houses: list[Building]) -> list[Building]:
    """What the houses left: a heap at first, and then the low banks of their walls around a hollow, until another house takes the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        rng = np.random.default_rng(b.seed)
        until = min([place.NOW, *(s for s in later[_lot(b)] if s >= b.end)])
        sunk = b.end + int(rng.integers(*HEAP))
        if until - b.end >= 5:
            out.append(Building(b.shape, "mudbrick", rng.uniform(1.4, HIGHEST), b.end, min(sunk, until), seed=b.seed, paved=False))
        if until - sunk >= 5:
            out.append(Building(b.shape, "mudbrick", rng.uniform(*BANK), sunk, until, seed=b.seed, paved=False))
    return out


def _lot(b: Building) -> tuple[int, int]:
    middle = b.shape.centroid
    return round(middle.x), round(middle.y)


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 333) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring, 18, 120), years, np.array([share for _, share in entry["levels"]], float), 200))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(892,), rng=rng, lot=430, block=1500), waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 12) -> list[Building]:
    """Small groups of mud houses among the fields and palms."""
    return on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, HAMLETS), waters)


def tracks(geography: dict) -> tuple[dict, list[tuple[BaseGeometry, int, int]]]:
    """The geography with low banks of earth on both sides of each racecourse, and the bare ground between them with its years."""
    walls, open_ground = list(geography["walls"]), []
    for entry in geography["tracks"]:
        spots = [place.spot(p) for p in entry["points"]]
        strip = (shapely.LinearRing(spots) if entry.get("closed", True) else shapely.LineString(spots)).buffer(entry["width"] / 2)
        open_ground.append((strip, place.year(entry["from"]), place.year(entry["left"])))
        for ring in [strip.exterior, *strip.interiors]:
            lon, lat = place.to_globe(*np.array(ring.simplify(1.5).coords).T)
            points = np.column_stack([lat, lon]).tolist()
            walls.append({"name": f"Banks of the {entry['name']}", "from": entry["from"], "to": entry["left"], "width": 4, "height": 1.6, "surface": "dust", "points": points})
            walls.append({"name": f"Traces of the {entry['name']}", "from": entry["left"], "to": entry["to"], "width": 7, "height": 0.7, "surface": "dust", "points": points})
    return {**geography, "walls": walls}, open_ground
