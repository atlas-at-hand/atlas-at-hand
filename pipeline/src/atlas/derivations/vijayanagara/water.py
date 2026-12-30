"""The Tungabhadra, the lakes, the stepped tanks and the canals of Vijayanagara through time.

The river is OpenStreetMap's in every age. Since 1953 the reservoir covers its valley in the south-west, and before that
the ground there is drawn evenly between the old river and the shores of today's lake, as a second ground that the map
shows until the dam (`ground_before`). The stepped tanks are landmarks of their own: the ground is dug out under them,
and a lid of grass covers one in the years before it was built or while it was buried.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# The ground is dug this far below a tank's floor, so that it never shows through its steps, and this far inside its edge,
# since the cells of the ground carry the slope of the pit some metres outwards, where the tank's paved rim covers it.
DEEPER, INSIDE, SLOPE = 1.0, 5.0, 2.0
# How much lower than the lake the old river lies at the dam, in metres, and how far it falls in a metre downstream.
DROP, FALL = 32.0, 0.0007


def lines_of(features: list[Feature]) -> dict[str, list[shapely.LineString]]:
    """The lines of the map by their numbers, on the city's plane."""
    out: dict[str, list[shapely.LineString]] = {}
    for f in features:
        if "waterway" in f.tags or "barrier" in f.tags or "historic" in f.tags:
            shape = place.plane(f.shape)
            if shape.geom_type == "Polygon":
                shape = shapely.LineString(shape.exterior.coords)
            if shape.geom_type == "LineString":
                kept = out.setdefault(f.id, [])
                if not any(shape.equals(other) for other in kept):
                    kept.append(shape)
    return out


def tanks(entries: list[dict]) -> list[dict]:
    return [e for e in entries if e["shape"]["kind"] == "kalyani"]


def pools(entries: list[dict]) -> BaseGeometry:
    """The ground of every stepped tank, where the map's own pools are left out."""
    return shapely.union_all([place.rectangle(*place.spot(e["at"]), e["shape"]["width"] + 24, e["shape"]["depth"] + 24, e["turn"]) for e in tanks(entries)])


def waters(geography: dict, features: list[Feature], inland: list[shapely.Polygon], tanks_: BaseGeometry) -> tuple[Waters, BaseGeometry]:
    """The water of today and of each age, and the reservoir."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    shapes = {f.id: shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if f.tags.get("natural") == "water" and f.shape.geom_type.endswith("Polygon")}
    entry = geography["river"]
    reservoir = shapes[entry["reservoir"]]
    now = shapely.union_all([p for p in inland if p.area > 300]).difference(tanks_)
    running = [shapes[f.id] for f in features if f.id in shapes and f.tags.get("water") == "river"]
    course = [line.buffer(entry["width"] / 2).intersection(reservoir.buffer(60)) for f in features if f.id in entry["osm"] for line in [place.plane(f.shape)]]
    river = shapely.union_all([*running, *course]).difference(tanks_).intersection(window)
    lakes = [(shapes[lake["osm"]] if "osm" in lake else place.area(lake["area"]), place.year(lake["from"]), place.year(lake["to"])) for lake in geography["lakes"]]
    dammed = place.year(entry["dammed"])
    turns = sorted({y for _, start, end in lakes for y in (start, end) if y < dammed} | {dammed})
    ages = []
    for until in turns:
        standing = [shape for shape, start, end in lakes if start < until <= end]
        ages.append((until - 1, shapely.union_all([river, *standing])))
    return Waters(now, ages), reservoir


def canals(geography: dict, features: list[Feature], waters_: Waters) -> list[dict]:
    """The canals as ways of water: the old ones from the year of the content, and all others of the map from the dam on."""
    named = {name: entry for entry in geography["canals"] for name in entry["osm"]}
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[tuple[int, float], list] = {}
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("tunnel") or (f.tags.get("waterway") != "canal" and f.id not in named):
            continue
        entry = named.get(f.id)
        year, width = (place.year(entry["from"]), entry["width"]) if entry else (place.year(geography["river"]["dammed"]), 9)
        groups.setdefault((year, width), []).append(place.plane(f.shape).intersection(window).difference(waters_.today.buffer(-2)))
    out = []
    for (year, width), pieces in sorted(groups.items()):
        whole = shapely.union_all(pieces)
        for piece in shapely.get_parts(shapely.line_merge(whole) if whole.geom_type == "MultiLineString" else whole):
            if piece.geom_type == "LineString" and piece.length > 12:
                points = np.array(piece.simplify(1.0).segmentize(40).coords)
                out.append({"from": year, "to": place.NOW, "width": width, "surface": "water", "points": np.round(points, 1).tolist()})
    return out


def dug(heights: ground.Ground, entries: list[dict], marks: list[dict]) -> ground.Ground:
    """The ground with a pit under every stepped tank, whose steps the map draws, in the middle of level ground."""
    level = {m["id"]: m["at"][2] for m in marks}
    pads = [(place.rectangle(*place.spot(e["at"]), e["shape"]["width"] + 2 * e["shape"]["rim"], e["shape"]["depth"] + 2 * e["shape"]["rim"], e["turn"]), level[e["id"]]) for e in tanks(entries)]
    heights = ground.levelled(heights, pads, margin=8.0)
    pits = [(place.rectangle(*place.spot(e["at"]), e["shape"]["width"] - 2 * INSIDE, e["shape"]["depth"] - 2 * INSIDE, e["turn"]), level[e["id"]] - e["shape"]["deep"] - DEEPER)
            for e in tanks(entries)]
    return ground.levelled(heights, pits, margin=SLOPE)


def lids(entries: list[dict], marks: list[dict]) -> list[dict]:
    """A strip of grass over each pit in the years without its tank."""
    level = {m["id"]: m["at"][2] for m in marks}
    out = []
    for e in tanks(entries):
        phases = sorted((place.year(p[0]), place.year(p[1])) for p in e["phases"])
        gaps, at = [], place.here().first
        for start, end in phases:
            if start > at:
                gaps.append((at, start))
            at = max(at, end)
        if at < place.NOW:
            gaps.append((at, place.NOW))
        shape, (x, y) = e["shape"], place.spot(e["at"])
        long, wide = shape["width"] + 2 * shape["rim"], shape["depth"] + 2 * shape["rim"]
        line = place.along(x, y, e["turn"] + 90, long)
        z = level[e["id"]]
        for start, end in gaps:
            points = [[round(px, 1), round(py, 1), round(z - 0.6, 1), round(z + 0.1, 1)] for px, py in line.coords]
            out.append({"kind": "wall", "name": e["name"], "from": start, "to": end, "width": wide, "height": 0.7, "surface": "turf", "points": points})
    return out


def valley(heights: ground.Ground, geography: dict, lines: dict[str, list], reservoir: BaseGeometry) -> ground.Ground:
    """The ground before the dam: the lake's level at its shores, and the old river's in the middle of its valley."""
    entry = geography["river"]
    course = shapely.union_all([line for name in entry["osm"] for line in lines[name]]).intersection(reservoir.buffer(100))
    grid = heights.all.copy()
    x, y = ground.centres(place.HALF, grid.shape[0])
    under = shapely.contains_xy(reservoir.buffer(25), x.ravel(), y.ravel()).reshape(x.shape)
    level = float(np.median(grid[shapely.contains_xy(reservoir.buffer(-100), x.ravel(), y.ravel()).reshape(x.shape)]))
    spots = shapely.points(x[under], y[under])
    shore, river = shapely.distance(reservoir.boundary, spots), shapely.distance(course.buffer(entry["width"] / 2), spots)
    # Upstream is to the south-west, away from the dam.
    dam = place.spot(entry["dam"])
    low = level - DROP + np.hypot(x[under] - dam[0], y[under] - dam[1]) * FALL
    part = river / np.maximum(river + shore, 1.0)
    grid[under] = np.minimum(low + (level + 0.5 - low) * part**0.8, level + 0.5)
    return ground.Ground(grid, heights.inner, heights.fine)
