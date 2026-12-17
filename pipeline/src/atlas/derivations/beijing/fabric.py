"""The houses of Beijing before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Inside the walls of the Yuan and the Ming the lanes of today, the hutongs, are mostly as old as the city, so lots lie
between them. A house of the lanes is a court with rooms on its sides, under grey tiles: a siheyuan.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.importers.osm import Feature

# The Mongol conquest, the new city of the Ming, and the 1950s: houses changed with each.
TURNS = (1215, 1420, 1955)
LOT = 560
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "footway", "path", "service"}
WIDE = {"secondary", "primary", "trunk"}
# Paths and ways of courts without a name are mostly those of today's parks, offices and estates, not old lanes.
PATHS = {"footway", "path", "service", "pedestrian"}
# Farms among the fields: from and until when, how many, and the length of their sides.
FARMS = (((-1000, 1100, 1215, 1400), 140, (10, 16)), ((1300, 1800, 1930, 1990), 320, (12, 20)))
# A courtyard house lasted long: after about this many years another one stands on the lot.
LASTS = (300, 650)
# Before about this year walls were mostly of rammed earth, after it of grey brick.
BRICK = 1100


def lanes(features: list[Feature], towns: BaseGeometry, kinds: set[str] = LANES, half: float = 2.6) -> BaseGeometry:
    """Today's lanes inside the towns, as ground without houses."""
    shapely.prepare(towns)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in kinds
             and (f.tags["highway"] not in PATHS or "name" in f.tags)]
    return shapely.union_all([line.buffer(half, cap_style="flat", quad_segs=2) for line in lines if towns.intersects(line)])


def ancient(geography: dict, closed: BaseGeometry, seed: int = 938) -> list[Building]:
    """The towns before the Yuan, from Ji to Zhongdu."""
    styles = {entry["name"]: entry.get("style") for entry in geography["ancient"]}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name] or ("rammed" if start < BRICK else "hutong"), shape, start, end, rng)

    return laid_out(quarters(geography["ancient"], lot=560), closed, [], build, turns=TURNS[:1], rng=np.random.default_rng(seed), lot=560, block=4000, lasts=LASTS)


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry, seed: int = 1267) -> list[Building]:
    """The quarters since the Yuan. `closed` is ground without houses in every age, and `open_now` is today's parks and wide streets."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    stays = {entry["name"] for entry in geography["towns"] if entry.get("stays")}
    found = quarters(geography["towns"], lot=LOT)
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]))
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # Today's outlines miss some small houses of the lanes of the old city. Where none is mapped, an older one stays.
        if quarter.name in stays and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=TURNS[2:], rng=np.random.default_rng(seed), lot=LOT, block=3000, lasts=LASTS)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "rammed":
        return roofed(Building(courtyard(shape, 4.5) if throw < 0.45 else shape, "rammed", rng.uniform(3.4, 5.2), start, end, seed=seed), 0.42)
    if style == "palace":
        # Halls of offices, princes and temples around their courts.
        return roofed(Building(courtyard(shape, 8) if throw < 0.8 else shape, "siheyuan", rng.uniform(6, 9.5), start, end, seed=seed), 0.5)
    if style == "legation" and start >= 1861:
        if throw < 0.45:
            return roofed(Building(shape, "villa", rng.uniform(8, 11), start, end, seed=seed), 0.35)
        return Building(shape, "neoclassical" if throw < 0.8 else "victorian", rng.uniform(10, 16), start, end, seed=seed)
    # Most houses of the lanes had one storey around a court, a few a second at the back.
    return roofed(Building(courtyard(shape, 5) if throw < 0.72 else shape, "siheyuan", rng.uniform(3.6, 5.0) if throw < 0.93 else rng.uniform(6.5, 8), start, end, seed=seed), 0.45)


def villages(geography: dict, closed: BaseGeometry, seed: int = 1420) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        # Not quite round.
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 380))
    build = lambda _, shape, start, end, rng: house("hutong" if start > 1600 else "rammed", shape, start, end, rng)  # noqa: E731
    return laid_out(entries, closed, [], build, turns=TURNS[2:], rng=rng, lot=380, block=2000, lasts=LASTS)


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms around the city, with grey roofs around a yard."""
    out = []
    for farm in farms(water, near, FARMS, seed=1153):
        farm.kind = "rammed" if farm.start < BRICK else "siheyuan"
        out.append(farm)
    return out
