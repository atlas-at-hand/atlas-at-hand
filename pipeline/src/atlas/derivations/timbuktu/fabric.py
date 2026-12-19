"""The houses of Timbuktu before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The town's houses are of banco, sun-dried mud brick under mud plaster, one or two storeys around a court, with flat roofs
of earth on beams of palm wood, standing wall to wall along sandy lanes. Today's lanes in the old town follow the old
ones, so the houses are laid out between them. Around them, and the more so the earlier the year, stood huts of matting
and of wattle and clay under thatch: Leo Africanus about 1510 calls most houses huts, and Heinrich Barth in 1853 counts
about 980 clay houses and a couple of hundred huts of matting. The first settlement was a camp of Tuareg tents by a
well. Banco lasts as long as it is plastered again after each rainy season; a house fell when its family left.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing.fabric import _village, lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import even
from atlas.importers.osm import Feature

# Mali takes the town, the Tuareg, Sonni Ali, the Moroccans, and the French: houses changed with each.
TURNS = (1325, 1433, 1468, 1591, 1894)
# A house of banco lasted while its family kept it plastered, a hut of matting a generation. Longer spans keep the files small.
LASTS = (90, 220)
# Square metres of a lot in the town, and in a village.
LOT, VILLAGE = 230, 330
# The share of a quarter's houses that were huts in each year, near the market; at the edge of the town nearly all.
HUTS = [(1000, 1.0), (1250, 0.85), (1325, 0.7), (1450, 0.6), (1510, 0.55), (1600, 0.45), (1700, 0.35), (1853, 0.2), (1950, 0.1), (2000, 0.05)]
# The market, around which the town is densest, and how far out its edge lies.
CORE, EDGE = [16.7740, -3.0075], 700.0
# Square metres of the patches in which a quarter fills or empties.
PATCH = 240.0
ROADS = {"trunk", "primary", "secondary", "tertiary", "unclassified", "track"}
STREAMS = {"river", "canal", "stream"}


def hut_share(year: int) -> float:
    years, shares = zip(*HUTS, strict=True)
    return float(np.interp(year, years, shares))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, edge: float = 0.0) -> Building:
    """A tent, a hut, a courtyard house of banco, or a house of a village. `edge` runs from 0 at the market to 1 at the town's edge."""
    seed = int(rng.integers(1, 32000))
    middle = shape.representative_point()
    if style == "camp":
        # A tent of leather or matting on poles, low and wide, with a fence of matting around its yard.
        # Each tent stands anywhere in its lot, so that the camp has no rows.
        dx, dy = rng.uniform(-9, 9, 2)
        tent = place.rectangle(middle.x + dx, middle.y + dy, rng.uniform(5, 7.5), rng.uniform(4, 6), rng.uniform(0, 180))
        return roofed(Building(shapely.geometry.polygon.orient(tent), "hut", rng.uniform(1.4, 1.9), start, end, seed=seed, paved=False), 0.35)
    if style == "town" and rng.random() >= min(1.0, hut_share(start) * (0.55 + 0.9 * edge)):
        # A courtyard house of banco, blind to the lane, of one storey or, from the 15th century, often two.
        storeys = 1 + int(start >= 1450 and rng.random() < 0.25 + 0.3 * (1 - edge))
        form = courtyard(shape, rng.uniform(3.2, 4.2)) if shape.area > 150 else shape
        return Building(form, "mudbrick", storeys * 3.1 + rng.uniform(0.4, 0.9), start, end, seed=seed)
    if style == "village" and rng.random() < 0.5:
        form = courtyard(shape, 3.4) if shape.area > 180 else shape
        return Building(form, "mudbrick", rng.uniform(2.8, 3.6), start, end, seed=seed)
    # A hut of matting, or of wattle and clay, under thatch in its yard.
    side = rng.uniform(4, 6)
    hut = place.rectangle(middle.x, middle.y, side, side * rng.uniform(0.8, 1.0), rng.uniform(0, 90))
    hut = hut.intersection(shape) if not shape.contains(hut) else hut
    if hut.geom_type != "Polygon" or hut.area < 8:
        hut = shape
    return roofed(Building(shapely.geometry.polygon.orient(hut), "hut", rng.uniform(2.2, 2.8), start, end, seed=seed, paved=False), 0.9)


def _ranks(seed: int):
    def ranks(quarter: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        """A quarter fills in patches from the side nearest the market, and its edge last."""
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        cx, cy = place.spot(CORE)
        far = np.clip(np.hypot(x - cx, y - cy) / (EDGE * 1.5), 0, 1)
        return even(0.45 * noise.share(x, y, PATCH, seed) + 1.0 * far + 0.25 * rng.random(len(x)))

    return ranks


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1100) -> list[Building]:
    """The camp and the quarters of the town, between today's lanes, which follow the old ones. The camp lay on ground
    that the quarters later took, so it does not give way to them."""
    styles = {entry["name"]: entry.get("style", "town") for entry in geography["towns"]}
    found = [*quarters([e for e in geography["towns"] if styles[e["name"]] == "camp"], lot=LOT),
             *quarters([e for e in geography["towns"] if styles[e["name"]] != "camp"], lot=LOT)]
    ground = lanes(features, shapely.union_all([q.area for q in found]), half=1.8)
    cx, cy = place.spot(CORE)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            # What stands at the end of the levels stays until a building of today takes its place.
            end = place.NOW
        at = shape.representative_point()
        edge = float(np.clip(np.hypot(at.x - cx, at.y - cy) / EDGE, 0, 1))
        return house(styles[quarter.name], shape, start, end, rng, edge)

    out = []
    for i, quarter in enumerate(found):
        camp = styles[quarter.name] == "camp"
        out += laid_out([quarter], shapely.union_all([closed, ground]) if not camp else closed, geography["gardens"], build, turns=TURNS,
                        rng=np.random.default_rng(seed + i), lot=900 if camp else LOT, block=max(1800.0, quarter.lot * 3), lasts=(40, 90) if camp else LASTS,
                        ranks=_ranks(seed + i), gap=14.0 if camp else 3.0)
    return out


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1591) -> list[Building]:
    """Villages of fishermen, boatmen and farmers at the places that keep their names, strung along the nearest track or channel."""
    rng = np.random.default_rng(seed)
    lines = [f for f in features if f.shape.geom_type == "LineString" and (f.tags.get("highway") in ROADS or f.tags.get("waterway") in STREAMS)]
    ways, streams = [place.plane(f.shape) for f in lines], [f.tags.get("waterway") in STREAMS for f in lines]
    tree = shapely.STRtree(ways)
    entries = []
    for entry in geography["villages"]:
        at = shapely.Point(place.spot(entry["at"]))
        reach = entry["radius"] * float(np.exp(rng.normal(0, 0.25)))
        nearest = int(tree.nearest(at))
        ring = _village(at, reach, ways[nearest], streams[nearest], rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), VILLAGE))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            end = place.NOW
        return house("village", shape, start, end, rng)

    return laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=VILLAGE, block=1800, lasts=LASTS, gap=4.0)
