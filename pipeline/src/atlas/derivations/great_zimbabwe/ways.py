"""Paths and roads around Great Zimbabwe.

Nobody mapped a path here before 1890. Those of earlier times are estimates: from each homestead a footpath runs to the
nearest one that was already there and lived in, or to the city, so that every home is joined to the rest for as long as people lived in
it. Today's roads, streets, tracks and paths are OpenStreetMap's, and take their years from `ways` in geography.yaml.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.importers.osm import Feature

# Width in metres for each kind of road.
ROADS = {"trunk": 8.0, "primary": 7.5, "secondary": 7.0, "tertiary": 6.0, "unclassified": 4.5, "residential": 4.5, "service": 3.5, "track": 2.8}
PATHS = {"path", "footway", "steps", "pedestrian", "bridleway"}


def footpaths(places: list[dict], hubs: list[tuple[float, float]], water: BaseGeometry, seed: int = 1100) -> list[dict]:
    """A path from every homestead to the nearest older one of its time, or to one of the city's own places."""
    rng = np.random.default_rng(seed)
    out, known = [], [(x, y, -9999, place.NOW) for x, y in hubs]
    for p in sorted(places, key=lambda p: p["from"]):
        x, y = p["at"]
        ends = sorted(known, key=lambda k: np.hypot(k[0] - x, k[1] - y))
        # The path lasts as long as the homestead, and goes on to another one where the first end is given up before.
        begun = p["from"]
        for ex, ey, start, end in ends[:40] + [k for k in known[:len(hubs)]]:
            if start > begun or end < begun + 15:
                continue
            until = min(p["to"], end)
            out += _path((x, y), (ex, ey), begun, until, water, rng)
            begun = until
            if begun >= p["to"] - 5:
                break
        known.append((x, y, p["from"], p["to"]))
    return out


def _path(a: tuple[float, float], b: tuple[float, float], start: int, end: int, water: BaseGeometry, rng: np.random.Generator) -> list[dict]:
    """A footpath with a few bends. It wades through streams, so only wide water cuts it."""
    length = np.hypot(b[0] - a[0], b[1] - a[1])
    if length < 20:
        return []
    t = np.linspace(0, 1, max(3, int(length / 110) + 2))
    side = np.array([-(b[1] - a[1]), b[0] - a[0]]) / length
    off = np.cumsum(rng.normal(0, 9, len(t)))
    off -= off[0] + (off[-1] - off[0]) * t
    points = np.outer(1 - t, a) + np.outer(t, b) + np.outer(off, side)
    return [{"from": start, "to": end, "width": 1.4, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()}
            for piece in shapely.get_parts(shapely.LineString(points).difference(water)) if piece.geom_type == "LineString" and piece.length > 15]


def today(features: list[Feature], geography: dict, lake: BaseGeometry) -> list[dict]:
    """The map's roads and paths, joined where they have the same years, width and surface."""
    years = geography["ways"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[tuple, list] = {}
    for f in features:
        kind = f.tags.get("highway")
        if f.shape.geom_type != "LineString" or f.tags.get("tunnel") or kind not in ROADS and kind not in PATHS:
            continue
        name = f.tags.get("name") or f.tags.get("ref")
        start = years["named"].get(f.id) or years["named"].get(name) or years["kinds"].get(kind, years["other"])
        paved = f.tags.get("surface") in ("asphalt", "paved", "concrete") or kind in ("trunk", "primary", "secondary")
        key = (start, ROADS.get(kind, 1.5), "asphalt" if paved else "earth")
        for piece in shapely.get_parts(place.plane(f.shape).intersection(window).difference(lake)):
            if piece.geom_type == "LineString" and piece.length >= 8:
                groups.setdefault(key, []).append(piece)
    out = []
    for (start, width, surface), pieces in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            points = np.round(np.array(piece.simplify(1.5).coords), 1).tolist()
            # A road that is paved today was of earth until it was sealed.
            sealed = max(start, years["sealed"]) if surface == "asphalt" else place.NOW
            if start < sealed:
                out.append({"from": start, "to": sealed, "width": width * 0.8 if surface == "asphalt" else width, "surface": "earth", "points": points})
            if surface == "asphalt":
                out.append({"from": sealed, "to": place.NOW, "width": width, "surface": surface, "points": points})
    return out
