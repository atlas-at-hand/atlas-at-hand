"""The Thames and the other waters of London through time.

Today's outlines are OpenStreetMap's. The river was wider before people built quays and embankments into it: `river` in
content/london/geography.yaml says by how much and until when. Docks, lakes and canals have the years in which they held water.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. Those of 1284 and 1843 hold the moat of the Tower to its years. The
# last one shows every dock before the first was filled.
AGES = (100, 900, 1180, 1284, 1480, 1750, 1819, 1843, 1869, 1920, 1966)
# What the geography does not name shows on the pictures from this year on.
OTHERS = 1900
# Basins are docks when they are large, in square metres. Smaller ones are fountains and tanks.
DOCK = 9000
# Where the tide reaches, water lies at about this height, the bank of today several metres above it.
TIDE = 0.5


# Until this year nobody had built at most of the banks, so they bend as a tidal river's do.
WILD = 900


def _wild(shape: BaseGeometry) -> BaseGeometry:
    """Banks drawn with a few points, with bends of some metres at the size of a tidal creek's."""
    def bend(points: np.ndarray) -> np.ndarray:
        x, y = points[:, 0], points[:, 1]
        return points + np.column_stack([
            11 * np.sin(y / 41 + 2 * np.sin(x / 97)) + 5 * np.sin(y / 17 + x / 29),
            11 * np.sin(x / 47 + 2 * np.sin(y / 89)) + 5 * np.sin(x / 19 - y / 31)])
    return shapely.transform(shapely.segmentize(shape, 8), bend).buffer(0)


def _is_water(feature: Feature) -> bool:
    return feature.tags.get("natural") == "water" and feature.shape.geom_type.endswith("Polygon")


def rivers(features: list[Feature]) -> BaseGeometry:
    """The Thames and the tidal Lea."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    parts = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if _is_water(f) and f.tags.get("water") == "river"]
    return shapely.union_all([p for p in parts if p.area > 15_000]).buffer(4).buffer(-4)


def docks(features: list[Feature]) -> list[BaseGeometry]:
    """Today's docks, which the map calls basins."""
    parts = [(f, shapely.make_valid(place.plane(f.shape))) for f in features if _is_water(f) and f.tags.get("water") == "basin"]
    return [p for f, shape in parts if shape.area > DOCK or "Dock" in f.tags.get("name", "") for p in place.polygons(shape)]


def waters(features: list[Feature], geography: dict, river: BaseGeometry, inland: list[BaseGeometry], ages: tuple[int, ...] = AGES, others: int = OTHERS) -> shores.Waters:
    """The water of each of `ages`. Washington has its own ages."""
    known: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if _is_water(f):
            shape = shapely.make_valid(place.plane(f.shape))
            for key in {f.id, f.tags.get("name", "")} - {""}:
                known.setdefault(key, []).append(shape)
    dug, named = [], [river]
    for entry in geography["dug"]:
        if missing := [name for name in entry.get("osm", []) if name not in known]:
            raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
        shapes = [s for name in entry.get("osm", []) for s in known[name]]
        named += shapes
        shapes += [place.area(entry["area"])] if "area" in entry else []
        dug.append((place.year(entry["from"]), place.year(entry.get("to", "now")), shapely.union_all(shapes)))
    rest = shapely.union_all(inland).difference(shapely.union_all(named).buffer(2))
    dug.append((others, place.NOW, rest))
    wider = []
    for entry in geography["river"]:
        ground = place.area(entry["area"])
        until = place.year(entry["until"])
        wider.append((until, _wild(river.buffer(entry["reach"]).intersection(ground) if "reach" in entry else ground) if until <= WILD else river.buffer(entry["reach"]).intersection(ground) if "reach" in entry else ground))
    pictures = []
    for until in ages:
        whole = shapely.union_all([river, *(s for last, s in wider if last >= until), *(s for start, end, s in dug if start < until <= end)])
        pictures.append((until, whole.buffer(6).buffer(-12).buffer(6).union(river)))
    return shores.Waters(shapely.union_all(inland), pictures)


def lowland(river: BaseGeometry) -> list[tuple[BaseGeometry, float]]:
    """The river as a floor for the ground, which the source draws with the banks smoothed into the water."""
    return [(shapely.simplify(p, 2), TIDE) for p in place.polygons(river) if p.area > 15_000]


def dry_since(water: shores.Waters, spots: np.ndarray) -> np.ndarray:
    """The last year in which each place was water, or a year long ago."""
    out = np.full(len(spots), -9999)
    points = shapely.points(spots)
    for until, shape in water.ages:
        shapely.prepare(shape)
        out[shapely.contains(shape, points)] = until
    return out
