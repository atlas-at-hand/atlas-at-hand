"""The houses of Meroë, Hamadab and the villages before today's, of which only a few were dug out, so they are estimates (city/quarters.py).

The quarters are drawn by hand in content/meroe/geography.yaml, with the share of their lots built on in each year. The first people lived in
round huts of wood and thatch, later ones in houses of mud brick under flat roofs, the richer around a court. When the city emptied, houses fell in
and left stumps. In the country people lived in both kinds: a relief of the Sun Temple shows a village of round huts among trees.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import hamlets
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.great_zimbabwe.fabric import hut
from atlas.derivations.memphis.river import on_land

# Houses were built anew as the town grew into a royal residence, when kings began to be buried here, after the war with Rome and in the last century.
TURNS = (-750, -590, -270, -20, 180)
LOT = 170
# The city's houses that ended between these years left stumps of walls, for this many years, until wind and rain had levelled them.
HEAPS, LAY = (200, 460), (150, 700)
# Groups of houses among the fields: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-940, -800, -450, -250), 90, (3, 7)), ((-400, -150, 150, 360), 150, (3, 8)), ((330, 600, 1000, 1300), 60, (3, 7)),
           ((1100, 1500, 1750, 1880), 70, (3, 7)), ((1780, 1900, 1950, 1990), 110, (3, 8)))
# The share of a hamlet's houses that are round huts, before our time.
ROUND = 0.6


def towns(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 1909) -> list[Building]:
    """Every quarter of every age, with the heaps that the last houses left."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 9, 150)
    SHARED.update(found=found, closed=closed, entries=entries, gardens=geography["gardens"], here=place.here())
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = list(pool.map(_quarter, range(len(found)), [seed + i for i in range(len(found))]))
    finally:
        SHARED.clear()
    out = []
    for houses in done:
        dry = on_land(houses, waters)
        out += [*dry, *heaps(dry)]
    return out


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, entry = SHARED["found"][i], SHARED["entries"][i]
        lot = entry.get("lot", LOT)
        build = lambda _, shape, start, end, rng: house(entry["style"], shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=lot, block=1100 if lot < 150 else 2000, gap=entry.get("gap", 3))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "round" or (style == "country" and throw < ROUND):
        middle = shape.representative_point()
        room = min(np.sqrt(shape.area) / 2 - 0.4, 3.4)
        return hut(middle.x, middle.y, max(1.6, rng.uniform(0.6, 0.95) * room), start, end, rng)
    if style == "royal":
        # Large buildings of several rooms, storehouses and the houses of the court.
        kind = "adobe" if throw < 0.45 else "mudbrick"
        return Building(courtyard(shape, 5) if throw < 0.35 else shape, kind, rng.uniform(4, 7.5), start, end, seed=seed)
    return Building(courtyard(shape, 3.8) if throw < 0.35 else shape, "mudbrick", rng.uniform(2.8, 3.8) if throw < 0.85 else rng.uniform(5.4, 6.6), start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """The stumps of the walls of a house whose people had gone for good. Nothing grows on them in this climate, unlike on the shape `ruin`."""
    out = []
    for b in houses:
        rng = np.random.default_rng(b.seed)
        if HEAPS[0] <= b.end <= HEAPS[1] and b.kind != "hut" and rng.random() < 0.6:
            out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.4), "mudbrick", rng.uniform(0.5, 1.7), b.end, b.end + int(rng.integers(*LAY)), seed=b.seed, paved=False))
    return out


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 1821) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(20).buffer(-20)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring, 14, 110), years, np.array([share for _, share in entry["levels"]], float), 230))
    # Since the Middle Ages most houses of the villages have been rectangular, of mud, with a hut here and there.
    build = lambda _, shape, start, end, rng: house("country" if start < 1000 else "village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(-270, 180, 1500), rng=rng, lot=260, block=1300), waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 25) -> list[Building]:
    """Small groups of houses and huts among the fields."""
    rng = np.random.default_rng(seed)
    out = []
    for b in on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, HAMLETS), waters):
        middle = b.shape.centroid
        out.append(hut(middle.x, middle.y, rng.uniform(1.8, 2.8), b.start, b.end, rng) if b.start < 1000 and rng.random() < ROUND else b)
    return out
