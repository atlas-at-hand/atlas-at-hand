"""The houses of Cairo's towns and villages before today's, of which nobody knows each, so they are estimates (city/quarters.py).

In the old city the narrow streets of today are much older than its houses, so lots lie between them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.importers.osm import Feature

# The conquest, the age of the Mamluks, and the new quarters after Paris's example: houses changed with each.
TURNS = (641, 1250, 1870)
LOT = 230
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "footway", "path", "service"}
STREETS = {"residential", "unclassified", "tertiary", "secondary", "primary", "trunk"}
WIDE = {"tertiary", "secondary", "primary", "trunk"}
# Groups of huts among the fields: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-2690, -600, 300, 900), 260, (4, 12)), ((700, 1200, 1320, 1420), 150, (3, 9)), ((1450, 1850, 1940, 1990), 240, (3, 10)))


def lanes(features: list[Feature], towns: BaseGeometry, kinds: set[str] = LANES, half: float = 2.1) -> BaseGeometry:
    """Today's streets inside the towns, as ground without houses."""
    shapely.prepare(towns)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in kinds]
    return shapely.union_all([line.buffer(half, cap_style="flat", quad_segs=2) for line in lines if towns.intersects(line)])


def towns(geography: dict, features: list[Feature], dry: Dry, closed: BaseGeometry, green: list[BaseGeometry], seed: int = 969) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age, and `green` is today's parks."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    for quarter in found:
        # The walls keep the Citadel and the first city to their own ground.
        if styles[quarter.name] != "khedival" and quarter.name != "The Citadel":
            quarter.area = rough(quarter.area, 24, 190)
    old = [q for q in found if styles[q.name] == "cairo"]
    new = [q for q in found if styles[q.name] == "khedival"]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old])), lanes(features, shapely.union_all([q.area for q in new]), STREETS, 7)])

    # Today's outlines miss many small houses of the old city. Where none is mapped, an older one stays.
    open_now = shapely.union_all([*green, lanes(features, shapely.union_all([q.area for q in old]), WIDE, 8)])
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if styles[quarter.name] == "cairo" and quarter.name != "The Citadel" and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    houses = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=430, block=2600)
    return on_land(houses, dry)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tombs":
        # A tomb in its walled yard, with rooms for the family's visits.
        shape = courtyard(shape, 4.5) if throw < 0.7 else shape
        return Building(shape, "mudbrick" if start < 1300 or throw > 0.5 else "bayed", rng.uniform(3.2, 5), start, end, seed=seed, paved=False)
    if style == "khedival":
        # Villas at first, and blocks of flats in their place from about 1900.
        low = throw < (0.6 if start < 1895 else 0.3)
        return Building(shape, "villa" if low else "khedival", rng.uniform(7, 11) if low else rng.uniform(12, 21), start, end, seed=seed)
    if style == "mud" or start < 641:
        return Building(courtyard(shape, 4) if throw < 0.35 else shape, "mudbrick", rng.uniform(3, 6.5), start, end, seed=seed)
    if style == "fustat":
        # Travellers of the 11th century wrote of houses with many floors, and diggers found courts with fountains.
        tall = 1.5 if start < 1150 and throw > 0.75 else 1.0
        return Building(courtyard(shape, 5) if throw < 0.5 else shape, "mudbrick" if rng.random() < 0.45 else "bayed", rng.uniform(5, 10) * tall, start, end, seed=seed)
    return Building(courtyard(shape, 5) if throw < 0.4 else shape, "bayed" if rng.random() < 0.82 else "mudbrick", rng.uniform(6, 13.5), start, end, seed=seed)


def on_land(houses: list[Building], dry: Dry) -> list[Building]:
    """Nobody builds in the river, so a house there waits until its ground is land."""
    out = []
    for b in houses:
        if since := dry.since(b.shape.centroid):
            b.start = max(b.start, since + b.seed % 40)
        if b.end - b.start >= 8:
            out.append(b)
    return out


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1320) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        # Not quite round.
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30)
        ring = rough(ring, 22, 120)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 170))
    build = lambda _, shape, start, end, rng: house("mud", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(641, 1870), rng=rng, lot=430, block=1500), dry)


def hamlets(valley: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 12, ages: tuple = HAMLETS) -> list[Building]:
    """Small groups of huts on higher ground among the fields, in each of `ages` (as HAMLETS)."""
    rng = np.random.default_rng(seed)
    shapely.prepare([valley, near])
    out = []
    for (first, last, gone, over), count, size in ages:
        for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (count * 2, 2)):
            at = shapely.Point(x, y)
            if not valley.contains(at) or near.contains(at):
                continue
            start, end, turn = int(rng.integers(first, last)), int(rng.integers(gone, over)), rng.uniform(0, 90)
            spots = [shapely.Point(x, y)]
            for _ in range(int(rng.integers(*size))):
                base = spots[int(rng.integers(0, len(spots)))]
                side, step = np.radians(turn + 90 * int(rng.integers(0, 4))), rng.uniform(12, 17)
                spot = shapely.Point(base.x + np.sin(side) * step, base.y + np.cos(side) * step)
                if min(spot.distance(p) for p in spots) > 11:
                    spots.append(spot)
            for spot in spots:
                shape = shapely.geometry.polygon.orient(place.rectangle(spot.x, spot.y, rng.uniform(7, 11), rng.uniform(7, 11), turn))
                begins = start + int(rng.integers(0, 60))
                out.append(Building(shape, "mudbrick", rng.uniform(2.8, 4.5), begins, max(end, begins + 40), seed=int(rng.integers(1, 32000)), paved=False))
    return on_land(out, dry)
