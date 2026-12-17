"""The Manzanares, its streams and the lakes of Madrid in every age.

Today's water is OpenStreetMap's. Until the river was set between walls, the Manzanares was a small river in braided
channels across a wide bed of sand in the middle of the city; its channels are an estimate. content/madrid/geography.yaml has the streams with the
years they lay open, drawn along the streets that cover them, and the lakes that were dug, with the year they were filled.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 2500
# The walls of the river's channel through the city were built from 1914 to about 1925.
CHANNELLED = 1925
# Below this many metres from the middle the old bed was wider; further out the river kept its course.
REACH = 9000


def today(features: list[Feature], inland: list[shapely.Polygon]) -> BaseGeometry:
    """The Manzanares and the larger ponds and lakes."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([p for p in inland if p.area > SMALLEST]).intersection(window)


def centre(features: list[Feature]) -> BaseGeometry:
    """The Manzanares's line, outside tunnels."""
    return shapely.line_merge(shapely.union_all([place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
                                                 and f.tags.get("name") == "Río Manzanares" and not f.tags.get("tunnel")]))


def river(features: list[Feature], now: BaseGeometry) -> BaseGeometry:
    """The Manzanares alone: the water along its line."""
    near = centre(features).buffer(25)
    return shapely.union_all([p for p in shapely.get_parts(now) if p.intersects(near) and p.intersection(near).area > 0.5 * min(p.area, 5000)])


def course(entry: dict) -> BaseGeometry:
    """A stream of the geography, winding a little."""
    shape = place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="round", quad_segs=4)
    return rough(shape.buffer(1.5), 2.5, 60)


def wandering(manzanares: BaseGeometry, line: BaseGeometry, seed: int = 1914) -> BaseGeometry:
    """The Manzanares before its walls: through the city a small river in a wide bed of sand, in a main channel that winds
    across the bed and a second one that leaves and joins it around bars of sand. Today's weirs hold it wider."""
    rng = np.random.default_rng(seed)
    middle = shapely.Point(0, 0).buffer(REACH)
    channels = []
    for part in shapely.get_parts(line.intersection(middle)):
        if part.geom_type != "LineString" or part.length < 200:
            continue
        along = np.arange(0.0, part.length, 12.0)
        points = np.array([part.interpolate(d).coords[0] for d in along])
        ahead = np.array([part.interpolate(min(d + 12.0, part.length)).coords[0] for d in along]) - points
        normal = np.column_stack([-ahead[:, 1], ahead[:, 0]]) / np.maximum(np.hypot(*ahead.T), 1e-6)[:, None]
        for width, swing, keep in ((9.0, 22.0, None), (5.0, 26.0, 0.25)):
            waves = [(rng.uniform(250, 520), rng.uniform(0, 2 * np.pi)), (rng.uniform(110, 190), rng.uniform(0, 2 * np.pi))]
            offset = swing * (np.sin(2 * np.pi * along / waves[0][0] + waves[0][1]) * 0.75 + np.sin(2 * np.pi * along / waves[1][0] + waves[1][1]) * 0.25)
            # The second channel only where it splits off, and back into the main one at its ends.
            on = np.ones(len(along), bool) if keep is None else np.sin(2 * np.pi * along / rng.uniform(700, 1100) + rng.uniform(0, 2 * np.pi)) > keep
            if keep is not None:
                offset = -offset
            moved = points + normal * offset[:, None]
            edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
            for a, b in zip(edges[::2], edges[1::2], strict=True):
                piece = moved[max(a - 3, 0):b + 3]
                if keep is not None:
                    # Taper the split channel into the main line at both ends.
                    fade = np.minimum(np.arange(len(piece)), np.arange(len(piece))[::-1]) / 6.0
                    base = points[max(a - 3, 0):b + 3]
                    piece = base + (piece - base) * np.minimum(fade, 1.0)[:, None]
                if len(piece) >= 2:
                    channels.append(shapely.LineString(piece).buffer(width / 2, quad_segs=4))
    inside = shapely.union_all(channels) if channels else shapely.Polygon()
    return shapely.union_all([manzanares.difference(middle), inside])


def lakes(geography: dict, features: list[Feature]) -> list[tuple[int, BaseGeometry]]:
    wanted = {d["osm"]: d for d in geography["dug"]}
    found = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted.keys() - found.keys():
        raise ValueError(f"OpenStreetMap has no lake {', '.join(sorted(missing))}")
    return [(place.year(d["from"]), found[key].buffer(2)) for key, d in wanted.items()]


def waters(geography: dict, features: list[Feature], now: BaseGeometry) -> Waters:
    """Today's water, and all water until each year in which a stream was covered, a lake dug or the river walled."""
    manzanares = river(features, now)
    channels = [(place.year(c["from"]), place.year(c["to"]), course(c)) for c in geography["rivers"]]
    dug = lakes(geography, features)
    edges = sorted({year for start, end, _ in channels for year in (start, end) if place.here().first < year < place.NOW}
                   | {CHANNELLED} | {year for year, _ in dug})
    old = wandering(manzanares, centre(features))
    ages = []
    for until in edges:
        shapes = [shape for start, end, shape in channels if start < until <= end]
        water = now if until > CHANNELLED else shapely.union_all([now.difference(manzanares), old])
        water = water.difference(shapely.union_all([shape for year, shape in dug if year >= until]))
        ages.append((until, shapely.union_all([water, *shapes])))
    return Waters(now, ages)
