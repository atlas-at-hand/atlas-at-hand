"""The houses around Chan Chan and Trujillo before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Fishermen and farmers lived in villages of rooms of cane and adobe around small yards, near the beach and among the fields.
At Chan Chan the craftspeople of Chimor lived in crowded quarters between the palaces: small rooms of cane and clay built
wall to wall, so that archaeologists speak of small irregular agglutinated rooms, with lanes between the clusters. The
lesser lords had walled houses of adobe of their own. Spanish Trujillo is a grid of blocks, split into lots around patios:
houses of adobe and quincha, cane plastered with mud, under flat roofs, since it hardly ever rains. The earthquakes of 1619
and 1759 threw down many, and they were built again on the same lots. Haciendas and farms stand among the fields.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import box_around, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.cusco.fabric import lanes
from atlas.derivations.lima.fabric import compound, countryside
from atlas.derivations.mexico_city.fabric import town
from atlas.importers.osm import Feature

__all__ = ["barrios", "countryside", "towns", "villages"]

# The Spanish city, the earthquakes of 1619 and 1759, and the end of the old houses: houses changed with each.
FOUNDED = 1535
TURNS = (FOUNDED, 1619, 1759, 1880)
LOT = 420


def cluster(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """A household of craftspeople: three to six small rooms wall to wall around a yard, low, of cane and clay on a foot of
    cobbles, with a kitchen under thatch."""
    box = box_around(lot)
    a, b, _, d = box
    long, wide = float(np.hypot(*(b - a))), float(np.hypot(*(d - a)))
    u, v = (b - a) / max(long, 1e-9), (d - a) / max(wide, 1e-9)
    if min(long, wide) < 6:
        return []
    out: list[Building] = []
    seed = int(rng.integers(1, 32000))
    across, along = max(2, round(long / 5.5)), max(2, round(wide / 5))
    yard = (int(rng.integers(0, across)), int(rng.integers(0, along)))
    for i in range(across):
        for j in range(along):
            if (i, j) == yard or rng.random() < 0.22:
                continue
            w, h = long / across, wide / along
            corner = a + u * (i * w + 0.25) + v * (j * h + 0.25)
            w, h = w * rng.uniform(0.82, 0.96), h * rng.uniform(0.82, 0.96)
            room = clean(shapely.Polygon([corner, corner + u * w, corner + u * w + v * h, corner + v * h]).intersection(lot), 0.2)
            if room is not None and room.area > 8:
                out.append(Building(room, "hut" if rng.random() < 0.3 else "quincha", rng.uniform(1.9, 2.7), start, end, seed=seed + len(out)))
    return out


def lordly(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """The house of a lesser lord: rooms around one or two courts behind a high wall of adobe."""
    seed = int(rng.integers(1, 32000))
    lot = lot.buffer(-1.5)
    if lot.geom_type != "Polygon" or lot.area < 250:
        return []
    out = [Building(courtyard(lot, 1.3), "quincha", rng.uniform(3.6, 5), start, end, seed=seed)]
    inner = lot.buffer(-3.2)
    if inner.geom_type == "Polygon" and inner.area > 160:
        out.append(Building(courtyard(inner, rng.uniform(3.8, 5)), "quincha", rng.uniform(2.6, 3.2), start, end, seed=seed + 1))
    return [b for b in out if b.shape.geom_type == "Polygon"]


def barrios(geography: dict, closed: BaseGeometry, seed: int = 850) -> list[Building]:
    """The quarters of Chan Chan between the palaces, and those of other towns without streets that we know."""
    styles = {entry["name"]: entry["style"] for entry in geography["barrios"]}
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        make = lordly if styles[quarter.name] == "lords" else cluster
        made.extend(make(shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(quarters(geography["barrios"], lot=150), closed, [], build, turns=(FOUNDED,), rng=np.random.default_rng(seed), lot=150, block=1400, gap=3.5)
    return [b for b in made if b.end - b.start >= 4]


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """A house of the Spanish city: rooms around one or two patios, or a single room on a narrow lot."""
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < FOUNDED:
        return compound(shape, start, end, rng)
    if style == "core":
        # Mostly one high floor around a patio, some with a second one or a closed wooden balcony on the street.
        tall = rng.uniform(4.2, 5.2) if start < 1619 or throw < 0.7 else rng.uniform(6.5, 8.5)
        kind = "bayed" if start > 1600 and tall > 6 else "adobe" if rng.random() < 0.45 else "mudbrick"
        return [Building(courtyard(shape, rng.uniform(6, 8)) if throw < 0.85 else shape, kind, tall, start, end, seed=seed)]
    if throw < 0.3:
        return [Building(_smaller(shape, rng), "mudbrick", rng.uniform(3.2, 4.2), start, end, seed=seed, paved=start > 1700)]
    return [Building(courtyard(shape, 5) if throw < 0.7 else shape, "adobe" if throw < 0.5 else "mudbrick", rng.uniform(3.4, 4.8), start, end, seed=seed)]


def _smaller(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """A house that leaves a yard on its lot."""
    part = rng.uniform(0.55, 0.8)
    return clean(shapely.affinity.scale(shape, part, part), 0.4) or shape


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, gardens: list[dict], seed: int = 1535) -> list[Building]:
    """The quarters of the Spanish city on lots between today's streets. `closed` is ground without houses in every age, and
    nothing stands in a garden while it is one."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        made.extend(house(styles[quarter.name], shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(found, closed, gardens, build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=4200)
    return [b for b in made if b.end - b.start >= 4]


def villages(geography: dict, closed: BaseGeometry, seed: int = 1100) -> list[Building]:
    """The villages of fishermen and farmers, and the towns of the Indians and by the sea that grew from them."""
    rng = np.random.default_rng(seed)
    entries, dense = [], {}
    for entry in geography["villages"]:
        ring = town(place.spot(entry["at"]), entry["size"], entry.get("turn", 0), rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", 500), entry.get("slack", 8)))
        dense[entry["name"]] = entry.get("dense", False)
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        made.extend(cluster(shape, start, end, rng) if dense[quarter.name] and start < FOUNDED else house("village", shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=LOT, block=1500)
    return [b for b in made if b.end - b.start >= 4]
