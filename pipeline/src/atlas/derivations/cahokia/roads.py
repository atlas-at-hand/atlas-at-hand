"""The interstates around St. Louis with the years they opened, and the ground they cleared.

OpenStreetMap numbers their carriageways. The articles give years for whole roads or for single stretches, so the year
of a stretch can be a few years off. Older divided roads that the map calls motorways take the year of the road they
belong to.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.importers.osm import Feature

# Half the width of the ground an interstate took, with its banks, and of a ramp.
HALF, RAMP = 26.0, 8.0
# Years between clearing the ground and opening the road.
CLEARED = 4
# The river lies about here on the plane, in metres east of the middle.
RIVER = -7_800


def year(tags: dict[str, str], at: shapely.Point) -> int:
    """The year a carriageway opened, by its number and by where it lies."""
    refs = set(tags.get("ref", "").replace(" ", "").split(";"))
    if "I255" in refs:
        return 1986
    if "I70" in refs and "I55" not in refs and at.x < -4_500:
        # Missouri's own part along the river front, and from 2014 the way over the Stan Musial bridge.
        return 2014 if at.x > RIVER + 200 else 1964
    if refs & {"I55", "I70"} and at.x >= RIVER:
        # From Collinsville past the mounds to Exchange Avenue in 1962, and on to the Veterans Bridge in 1964.
        return 1962 if at.x > -4_500 else 1964
    if "I64" in refs:
        return 1967 if at.x < RIVER + 1_500 else 1975
    if refs & {"I44", "I55"}:
        return 1967
    return 1970


def interstates(features: list[Feature]) -> tuple[list[dict], list[tuple[BaseGeometry, int, int]]]:
    """The interstates for the index, and the ground each cleared with the years in which no old house stands there."""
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
        else:
            groups.setdefault(year(f.tags, shape.interpolate(0.5, normalized=True)), []).append(shape)
    ways, cleared, lines = [], [], []

    def add(piece: BaseGeometry, opened: int, width: float) -> None:
        ways.append({"from": opened, "to": place.NOW, "width": width, "surface": "asphalt", "points": np.round(np.array(piece.simplify(1.5).coords), 1).tolist()})

    for opened, pieces in sorted(groups.items()):
        merged = shapely.line_merge(shapely.union_all(pieces))
        for piece in shapely.get_parts(merged):
            if piece.length >= 20:
                lines.append((piece, opened))
                add(piece, opened, 12.0)
        cleared.append((merged.buffer(HALF, quad_segs=2), opened - CLEARED, place.NOW))
    # A ramp is as old as the interstate nearest to it.
    tree = shapely.STRtree([line for line, _ in lines])
    for ramp in ramps if lines else []:
        for piece in shapely.get_parts(ramp):
            if piece.length >= 15:
                opened = lines[int(tree.nearest(piece))][1]
                add(piece, opened, 6.0)
                cleared.append((piece.buffer(RAMP, quad_segs=2), opened - CLEARED, place.NOW))
    return ways, cleared
