"""The houses of Tenochtitlan, the colonial city and the towns of the lake before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The Spanish laid their grid over the Mexica city's, and much of it is today's, so lots lie between today's streets.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.mexico_city.lake import Dry
from atlas.importers.osm import Feature

# The conquest, and the new quarters of the Porfiriato: houses changed with each.
CONQUEST = 1521
TURNS = (CONQUEST, 1880)
LOT = 260
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "secondary", "primary", "footway", "service"}


def lanes(features: list[Feature], towns: BaseGeometry) -> BaseGeometry:
    """Today's streets inside the towns, as ground without houses."""
    shapely.prepare(towns)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in LANES]
    return shapely.union_all([line.buffer(4 if line.length > 400 else 2.5, cap_style="flat", quad_segs=2) for line in lines if towns.intersects(line)])


def towns(geography: dict, features: list[Feature], dry: Dry, closed: BaseGeometry, seed: int = 1325) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    rng = np.random.default_rng(seed)
    houses = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=430, block=2600)
    return on_land([*houses, *ruins(houses, rng)], dry)


def ruins(houses: list[Building], rng: np.random.Generator) -> list[Building]:
    """The siege of 1521 left most of the city in ruins, which stood until the new city was built over them."""
    out = []
    for b in houses:
        if b.start < CONQUEST <= b.end + 3 and b.end < CONQUEST + 3 and rng.random() < 0.8:
            out.append(Building(b.shape, "ruin", b.height * rng.uniform(0.4, 0.8), CONQUEST, CONQUEST + int(rng.integers(3, 14)), seed=b.seed))
    return out


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if start < CONQUEST:
        # Rooms of adobe around a yard, with flat roofs. The houses of lords in the middle of the city were larger, of stone and stucco.
        lord = style == "traza" and throw > 0.6
        return Building(courtyard(shape, 4) if throw < 0.5 or lord else shape, "adobe", rng.uniform(3.4, 6.5) if lord else rng.uniform(2.6, 4.2), start, min(end, CONQUEST), seed=seed)
    if style == "traza":
        # The Spaniards' houses of stone and red tezontle, with a yard, of two floors at most until the 18th century.
        tall = rng.uniform(7, 11) if start < 1700 else rng.uniform(9, 14)
        return Building(courtyard(shape, 5) if throw < 0.6 else shape, "tezontle" if rng.random() < 0.7 else "adobe", tall, start, end, seed=seed)
    if start > 1880 and throw < 0.4:
        return Building(shape, "khedival" if rng.random() < 0.5 else "painted", rng.uniform(7, 12), start, end, seed=seed)
    return Building(courtyard(shape, 4) if throw < 0.3 else shape, "adobe", rng.uniform(3, 5.5), start, end, seed=seed)


def on_land(houses: list[Building], dry: Dry) -> list[Building]:
    """Nobody builds in the lake, so a house there waits until its ground is land."""
    out = []
    for b in houses:
        if since := dry.since(b.shape.centroid):
            b.start = max(b.start, since + b.seed % 25)
        if b.end - b.start >= 8:
            out.append(b)
    return out


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1428) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        # Not quite round.
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 200))

    def build(_, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if start < 0:
            # Huts of wattle and daub with roofs of thatch.
            return Building(shape, "hut", rng.uniform(2.6, 3.6), start, end, seed=int(rng.integers(1, 32000)), paved=False)
        return house("village", shape, start, end, rng)

    return on_land(laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=430, block=1500), dry)
