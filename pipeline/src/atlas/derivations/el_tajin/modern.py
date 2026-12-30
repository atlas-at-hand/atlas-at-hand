"""Today's roads, streets and paths around El Tajín, with the years in which each was built, which are estimates.

The buildings of today are made as at Palenque (palenque/modern.py), from Overture's outlines and the years that satellites saw.
Oil brought the first motor roads in the 1920s and 1930s, so the main roads begin as earth then. A street begins with the houses beside it.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import place, today
from atlas.importers.osm import Feature

SOURCE_ID = "overture-el-tajin-2026"
# The first motor roads, when most main roads had asphalt, and the paths for visitors between the ruins.
MOTOR, PAVED, PATHS = 1935, 1955, 1950
# Streets of the towns: their width in metres by kind, how long after their houses most were paved, and how far from a town's middle.
STREETS = {"residential": 5.5, "unclassified": 5.0, "living_street": 4.5}
LATER, TOWN = 20, 3500.0
# Lanes closer to each other than this, in metres, are one road.
BESIDE = 35.0


def roads(features: list[Feature], geography: dict, middles: cKDTree, starts: np.ndarray, water) -> list[dict]:
    nowhere = shapely.prepared.prep(shapely.Point(1e6, 1e6).buffer(1))
    out, trails = [], shapely.Polygon()
    for road in today.ways(features, nowhere, middles, starts, rail_from=1908, old_from=MOTOR, motorways_from=2005, water=water.buffer(-3), tolerance=1.5, earliest=PAVED):
        out.append(road)
        if road["surface"] != "rail" and road["width"] > 9 and road["from"] > MOTOR:
            # One trail came before the lanes and side roads of today.
            line = shapely.LineString(road["points"])
            for piece in shapely.get_parts(line.difference(trails)):
                if piece.geom_type == "LineString" and piece.length > 60:
                    out.append({**road, "from": MOTOR, "to": road["from"], "width": 4, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()})
            trails = trails.union(line.buffer(BESIDE))
    old = place.area(geography["towns"][0]["area"])
    towns = np.array([place.spot(town["middle"]) for town in geography["towns"]])
    frame = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    seen: dict[tuple, list] = {}
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in STREETS or f.tags.get("tunnel"):
            continue
        for piece in shapely.get_parts(place.plane(f.shape).intersection(frame)):
            if piece.geom_type != "LineString" or piece.length < 12:
                continue
            at = piece.interpolate(0.5, normalized=True)
            _, near = middles.query([at.x, at.y], k=12)
            year = 1600 if old.contains(at) else max(int(np.quantile(starts[near], 0.2)) // 5 * 5, 1935)
            seen.setdefault((year, STREETS[f.tags["highway"]]), []).append(piece)
    for (year, width), pieces in sorted(seen.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            points = np.round(np.array(piece.simplify(1.5).coords), 1).tolist()
            paved = max(year + LATER, 1970)
            if np.hypot(*(towns - piece.centroid.coords[0]).T).min() < TOWN and paved < 2024:
                out += [{"from": year, "to": paved, "width": width, "surface": "earth", "points": points}, {"from": paved, "to": place.NOW, "width": width, "surface": "asphalt", "points": points}]
            else:
                out.append({"from": year, "to": place.NOW, "width": width, "surface": "earth", "points": points})
    return out


def paths(features: list[Feature], middle: tuple[float, float]) -> list[dict]:
    """The footpaths of today between the ruins."""
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in ("path", "footway", "track", "steps", "pedestrian"):
            continue
        line = place.plane(f.shape)
        if np.hypot(*(np.array(line.centroid.coords[0]) - middle)) < 1500 and line.length > 30:
            out.append({"from": PATHS, "to": place.NOW, "width": 2.5, "surface": "earth", "points": np.round(np.array(line.simplify(1.5).coords), 1).tolist()})
    return out
