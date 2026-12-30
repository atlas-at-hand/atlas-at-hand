"""The streams, paths and roads around Aksum.

Today's streets are OpenStreetMap's and take their years from `ways` in content/aksum/geography.yaml, or from their distance to the
old town, as its houses do. The ways of earlier times are drawn by hand there, or are footpaths laid out by rule.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.great_zimbabwe.ways import PATHS, ROADS
from atlas.importers.osm import Feature

# Streams that run only in the rains, in metres.
STREAM, RIVER = 2.2, 5.0
# Ways get a point every so many metres near the town, so that they follow its slopes and do not sink into them.
CLOSE = 12.0
# The year of a street by the metres from the old town, where its kind has no year of its own.
SPREAD = ((0, 1910), (500, 1925), (900, 1955), (1500, 1980), (2500, 2000), (4000, 2010))
OLD = (-380.0, -160.0)


def _lines(shape: BaseGeometry, least: float) -> list[shapely.LineString]:
    return [p for p in shapely.get_parts(shape) if p.geom_type == "LineString" and p.length >= least]


def draped(line: shapely.LineString) -> list[list[float]]:
    line = line.simplify(1.5)
    if line.distance(shapely.Point(0, 0)) < place.INNER:
        line = line.segmentize(CLOSE)
    return np.round(np.array(line.coords), 1).tolist()


def window() -> BaseGeometry:
    return shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)


def streams(features: list[Feature], pools: BaseGeometry) -> list[dict]:
    out = []
    for f in features:
        kind = f.tags.get("waterway")
        if f.shape.geom_type != "LineString" or kind not in ("stream", "river", "drain"):
            continue
        out += [{"from": place.here().first, "to": place.NOW, "width": RIVER if kind == "river" else STREAM, "surface": "water", "points": draped(p)}
                for p in _lines(place.plane(f.shape).intersection(window()).difference(pools), 25)]
    return out


def today(features: list[Feature], geography: dict, pools: BaseGeometry) -> list[dict]:
    """The map's roads and paths, joined where they have the same years, width and surface."""
    years = geography["ways"]
    groups: dict[tuple, list] = {}
    for f in features:
        kind = f.tags.get("highway")
        if f.shape.geom_type != "LineString" or f.tags.get("tunnel") or kind not in ROADS and kind not in PATHS:
            continue
        shape = place.plane(f.shape).intersection(window()).difference(pools)
        for piece in _lines(shape, 8):
            at = piece.interpolate(0.5, normalized=True)
            away = np.hypot(at.x - OLD[0], at.y - OLD[1])
            start = years["kinds"].get(kind) if away > 4000 or kind in ("trunk", "primary") else None
            # Ten steps are enough, and streets of one step are joined.
            start = years["named"].get(f.id) or start or int(np.interp(away, *zip(*SPREAD, strict=True)) // 10 * 10)
            paved = f.tags.get("surface") in ("asphalt", "paved", "concrete") or kind in ("trunk", "primary")
            groups.setdefault((start, ROADS.get(kind, 1.5), "asphalt" if paved else "earth"), []).append(piece)
    out = []
    for (start, width, surface), pieces in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            points = draped(piece)
            # A road that is paved today was of earth until it was sealed.
            sealed = max(start, years["sealed"]) if surface == "asphalt" else place.NOW
            if start < sealed:
                out.append({"from": start, "to": sealed, "width": width * 0.8 if surface == "asphalt" else width, "surface": "earth", "points": points})
            if surface == "asphalt":
                out.append({"from": sealed, "to": place.NOW, "width": width, "surface": surface, "points": points})
    return out
