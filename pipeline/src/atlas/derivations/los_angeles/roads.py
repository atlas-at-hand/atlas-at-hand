"""The freeways of Los Angeles with the years they opened, and the ground they cleared.

OpenStreetMap names each freeway's carriageways. The years are those in which most of each freeway inside the city's
square opened, from the articles on them, and for the longer ones by part. They can be a few years off for a single
stretch. The houses on a freeway's ground end a little before it opened.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.importers.osm import Feature

# Half the width of the ground a freeway took, with its banks and walls, and of a ramp.
HALF, RAMP = 20.0, 7.0
# Years after which nobody built in the way of a freeway, before it opened.
CLEARED = 3


def year(tags: dict[str, str], at: shapely.Point) -> int | None:
    """The year a carriageway opened, by its number and name, and for some by where it lies. None for lanes on top of
    or beside another freeway, which came later."""
    ref, name = tags.get("ref", ""), tags.get("name", "")
    if "EXPR" in ref or "ALT" in ref or "Transitway" in name or "ExpressLanes" in name:
        return None
    refs = set(ref.replace(" ", "").split(";"))
    if "Arroyo Seco" in name or "CA110" in refs and at.y > 1200:
        return 1940
    if "I110" in refs or "CA110" in refs or "Harbor" in name:
        return 1953 if at.y > -3500 else 1958 if at.y > -8000 else 1962
    if "US101" in refs and "Hollywood" in name or "CA170" in refs:
        return 1940 if at.y > 7600 and at.x < -9000 else 1951
    if "US101" in refs:
        return 1947
    if "I10" in refs and ("Santa Monica" in name or at.y < -500):
        return 1962 if at.x > -3000 else 1965
    if "I10" in refs or "San Bernardino" in name:
        return 1948
    if "I5" in refs:
        return 1953 if "Santa Ana" in name else 1960
    if "I710" in refs or "CA710" in refs or "Long Beach" in name:
        return 1958
    if "CA60" in refs or "Pomona" in name:
        return 1966
    if "CA2" in refs or "Glendale" in name:
        return 1962 if at.y < 9000 else 1972
    if "CA134" in refs or "Ventura" in name:
        return 1971
    if "I210" in refs or "Foothill" in name:
        return 1974
    if "I405" in refs:
        return 1962
    if "I105" in refs:
        return 1993
    if "I605" in refs:
        return 1966
    return 1960


def freeways(features: list[Feature], year: Callable[[dict[str, str], shapely.Point], int | None] = year) -> tuple[list[dict], list[tuple[BaseGeometry, int, int]]]:
    """The freeways for the index, and the ground each cleared with the years in which the houses there ended. Another city
    gives its own rule for the `year` a carriageway opened."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[int, list] = {}
    ramps: list = []
    for f in features:
        kind = f.tags.get("highway")
        if kind not in ("motorway", "motorway_link") or f.shape.geom_type != "LineString" or f.tags.get("tunnel"):
            continue
        shape = place.plane(f.shape).intersection(window)
        if shape.is_empty:
            continue
        if kind == "motorway_link":
            ramps.append(shape)
            continue
        opened = year(f.tags, shape.interpolate(0.5, normalized=True))
        if opened is not None:
            groups.setdefault(opened, []).append(shape)
    ways, cleared = [], []
    lines = []
    for opened, pieces in sorted(groups.items()):
        merged = shapely.line_merge(shapely.union_all(pieces))
        for piece in shapely.get_parts(merged):
            if piece.length < 20:
                continue
            lines.append((piece, opened))
            ways.append({"from": opened, "to": place.NOW, "width": 12.0, "surface": "asphalt", "points": np.round(np.array(piece.simplify(1.5).coords), 1).tolist()})
        cleared.append((merged.buffer(HALF, quad_segs=2), opened - CLEARED - 2, opened - 1))
    # A ramp is as old as the freeway nearest to it.
    if lines:
        tree = shapely.STRtree([line for line, _ in lines])
        for ramp in ramps:
            for piece in shapely.get_parts(ramp):
                if piece.length < 15:
                    continue
                opened = lines[int(tree.nearest(piece))][1]
                ways.append({"from": opened, "to": place.NOW, "width": 6.0, "surface": "asphalt", "points": np.round(np.array(piece.simplify(1.5).coords), 1).tolist()})
                cleared.append((piece.buffer(RAMP, quad_segs=2), opened - CLEARED - 2, opened - 1))
    return ways, cleared
