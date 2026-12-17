"""The houses of Baghdad before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Almost nothing of the caliphs' city stands, and no plan of its streets survives. Its houses are laid out by rule inside
outlines drawn by hand, as many in each century as a quarter is thought to have had. In the old town on the east bank,
today's lanes are older than its houses, so lots lie between them.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad.river import circle
from atlas.derivations.cairo.fabric import hamlets, lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# The Mongol sack, the Ottoman conquest and the new quarters of the 1920s: houses changed with each.
TURNS = (1258, 1534, 1920)
LOT = 300
# Groups of huts among the fields and palms: from and until when, how many groups, and how many houses in each.
HAMLETS = (((750, 1000, 1150, 1300), 220, (3, 9)), ((1300, 1600, 1700, 1900), 160, (3, 8)), ((1700, 1900, 1950, 1990), 220, (3, 10)))


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, green: list[BaseGeometry], seed: int = 762) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age, and `green` is today's parks."""
    entries = [_area(entry) for entry in geography["towns"]]
    styles = {entry["name"]: entry["style"] for entry in entries}
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if inner := entry.get("ring"):
            quarter.area = quarter.area.difference(circle(inner[0], inner[1]))
        elif styles[quarter.name] not in ("modern",):
            quarter.area = rough(quarter.area, 22, 190)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "ottoman"])
    closed = shapely.union_all([closed, lanes(features, old), lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "modern"]), half=5)])
    # Today's outlines miss some small houses of the old town. Where none is mapped, an older one stays.
    open_now = shapely.union_all([*green, lanes(features, old, {"tertiary", "secondary", "primary", "trunk"}, 8)])
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        if style == "ottoman" and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        # The old towns are older than the Ottomans, and their first houses were those of the caliphs' time.
        return house("abbasid" if style == "ottoman" and start < 1500 else style, shape, start, end, rng)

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
        return laid_out([SHARED["found"][i]], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=TURNS,
                        rng=np.random.default_rng(seed), lot=420, block=2600)


def _area(entry: dict) -> dict:
    """A quarter in a ring, such as the houses between the walls of the round city, as a circle to cut its middle from."""
    if "ring" not in entry:
        return entry
    (at, outer), inner = entry["ring"][:2], entry["ring"][2]
    edge = circle(at, outer).exterior
    points = [list(reversed(place.to_globe(x, y))) for x, y in edge.coords[:-1]]
    return {**entry, "area": [[float(lat), float(lon)] for lat, lon in points], "ring": [at, inner]}


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tombs":
        # A tomb in a walled yard.
        return Building(courtyard(shape, 3.5) if throw < 0.5 else shape, "mudbrick", rng.uniform(2.6, 4.5), start, end, seed=seed, paved=False)
    if style == "modern":
        # Houses of yellow brick in gardens, the first quarters outside the old town.
        return Building(shape, "baghdadi", rng.uniform(6.5, 9.5), start, end, seed=seed)
    if style == "mud" or (style == "abbasid" and throw < 0.3):
        return Building(courtyard(shape, 3.6) if throw < 0.25 else shape, "mudbrick", rng.uniform(3, 5.5), start, end, seed=seed)
    if style in ("abbasid", "round"):
        # Houses of brick around a court, one or two storeys, with flat roofs to sleep on in summer.
        return Building(courtyard(shape, 4.5) if throw < 0.6 else shape, "mudbrick", rng.uniform(4.5, 9), start, end, seed=seed)
    # The houses of Ottoman Baghdad: two storeys of yellow brick around a court, with wooden bays over the lane.
    return Building(courtyard(shape, 4.5) if throw < 0.55 else shape, "bayed" if rng.random() < 0.75 else "mudbrick", rng.uniform(5.5, 9.5), start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring, 22, 120), years, np.array([share for _, share in entry["levels"]], float), 190))
    build = lambda _, shape, start, end, rng: house("mud", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(1258, 1920), rng=rng, lot=430, block=1500), dry)


def farms(valley: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 12) -> list[Building]:
    """Small groups of mud houses among the fields and palms."""
    return hamlets(valley, near, dry, seed, HAMLETS)
