"""The IJ, the Amstel, the canals and the lakes of Amsterdam through time.

Today's outlines are OpenStreetMap's. content/amsterdam/geography.yaml holds the land won from the IJ and the lakes
that were drained (`fills`, each water until its year), the canals that were dug and filled (`dug`), and the harbours
that were dug in land won earlier (`islands`, land for a time). Tokyo's derivation draws the water of each age from the
same kind of lists (tokyo/waters.py). Here a canal can also be found by the name of its middle line in OpenStreetMap
(`canals`), and a filled one by the name of the street on it (`streets`). A harbour that was land for a time is today's
water near its middle line, or in an area (`within`), without the canal it opens onto (`keep`).

Ditches narrower than about ten metres are left out of the water: the map would draw them at the sea's height. They
cut the polders into strips instead (strips.py).
"""

from __future__ import annotations

import gc
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations import common
from atlas.derivations.city import place, shores
from atlas.derivations.london import _along_names
from atlas.derivations.tokyo import waters as tokyo
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (1270, 1340, 1385, 1428, 1482, 1516, 1586, 1595, 1613, 1630, 1645, 1658, 1665, 1700, 1834, 1852, 1862, 1872, 1877,
        1885, 1895, 1915, 1930, 1937, 1960, 1975, 1998, 2004, 2012, 2020)
# Water narrower than twice this many metres is a ditch.
DITCH = 5.0


def today(inland: list[BaseGeometry]) -> tuple[BaseGeometry, BaseGeometry]:
    """Today's water without the ditches, and the ditches. The square is cut into tiles, made side by side: taking the
    ditches out of all of it at once takes many minutes, and what a tile keeps depends only on the water a few metres
    around it."""
    _TILES["inland"] = shapely.STRtree(inland)
    _TILES["shapes"] = inland
    edges = np.arange(-place.HALF, place.HALF + 1, TILE)
    boxes = [(float(x), float(y)) for x in edges[:-1] for y in edges[:-1]]
    try:
        gc.freeze()
        with ProcessPoolExecutor(min(len(boxes), common.worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            parts = list(pool.map(_tile, boxes))
    finally:
        _TILES.clear()
    water = _areas(shapely.union_all([p for p, _ in parts if not p.is_empty], grid_size=0.05))
    # Small islands in the water are specks of the opening, as in shores.without_specks, which is slow on a square this size.
    water = shapely.MultiPolygon([shapely.Polygon(p.exterior, [h for h in p.interiors if shapely.Polygon(h).area >= shores.SPECK])
                                  for p in shapely.get_parts(water)])
    return water, shapely.union_all([d for _, d in parts if not d.is_empty], grid_size=0.05)


# The side of a tile in metres, and what the workers of `today` share.
TILE = 1000.0
_TILES: dict = {}


def _tile(corner: tuple[float, float]) -> tuple[BaseGeometry, BaseGeometry]:
    x, y = corner
    inner = shapely.box(x, y, x + TILE, y + TILE)
    outer = inner.buffer(DITCH * 4, join_style="mitre")
    near = [_TILES["shapes"][i] for i in _TILES["inland"].query(outer)]
    if not near:
        return shapely.Polygon(), shapely.Polygon()
    whole = shapely.union_all([shapely.intersection(s, outer) for s in near]).buffer(1).buffer(-1)
    opened = whole.buffer(-DITCH).buffer(DITCH + 0.5).intersection(whole.buffer(0.5))
    # Each tile overlaps the next by a metre, so that simplifying does not open gaps along the edges.
    kept = opened.intersection(inner.buffer(1, join_style="mitre")).simplify(0.5)
    return _areas(kept), _areas(whole.difference(opened.buffer(1)).intersection(inner))


def _areas(shape: BaseGeometry) -> BaseGeometry:
    """Only the polygons, without the lines and points where a cut touches an edge."""
    return shapely.MultiPolygon([p for p in shapely.get_parts(shape) if p.geom_type == "Polygon" and not p.is_empty])


def waters(features: list[Feature], geography: dict, water: BaseGeometry) -> shores.Waters:
    return tokyo.waters(features, expanded(geography, features, water), water, AGES)


def expanded(geography: dict, features: list[Feature], water: BaseGeometry) -> dict:
    """The lists in the form that Tokyo's derivation reads: lines along today's canals and streets, and areas of water."""
    lines: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if f.tags.get("waterway") in ("canal", "river", "stream") and f.shape.geom_type == "LineString" and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(place.plane(f.shape))
    dug = []
    for entry in geography["dug"]:
        if "streets" in entry:
            dug += _along_names([{**{k: v for k, v in entry.items() if k != "streets"}, "names": entry["streets"]}], features)
        elif "canals" in entry:
            for piece in _named(lines, entry):
                dug.append({"name": entry["name"], "from": entry["from"], "along": _globe(piece), "reach": entry.get("reach", 30)})
        else:
            dug.append(entry)
    islands = []
    for entry in geography.get("islands", []):
        if "within" in entry:
            near = place.area(entry["within"])
        elif "canals" in entry:
            near = shapely.union_all([piece.buffer(entry.get("reach", 60)) for piece in _named(lines, entry)])
        else:
            islands.append(entry)
            continue
        if keep := entry.get("keep"):
            # The ship canal that a harbour opens onto stays water.
            near = near.difference(shapely.union_all([piece.buffer(keep["reach"]) for piece in _named(lines, keep)]))
        for part in shapely.get_parts(water.intersection(near)):
            if part.area > 400:
                islands.append({**entry, "area": _globe(part.exterior)})
    fills = [_natural(entry) for entry in geography["fills"]]
    return {**geography, "fills": fills, "dug": dug, "islands": islands}


def _named(lines: dict[str, list[BaseGeometry]], entry: dict) -> list[BaseGeometry]:
    """The middle lines of today's canals of these names, within an area if one is given."""
    found = []
    for name in entry["canals"]:
        if name not in lines:
            raise ValueError(f"OpenStreetMap has no canal {name}")
        found += lines[name]
    whole = shapely.line_merge(shapely.union_all(found))
    if "within" in entry:
        whole = whole.intersection(place.area(entry["within"]))
    return [p for p in shapely.get_parts(shapely.line_merge(whole)) if p.geom_type == "LineString" and p.length > 10]


# Waves along a natural shore: their lengths in metres and their share of its `wiggle`.
WAVES = ((900.0, 1.0), (420.0, 0.6), (190.0, 0.35))


def _natural(entry: dict) -> dict:
    """A lake or a shore drawn as a few points, with a natural edge: moved in and out by up to `wiggle` metres in smooth
    waves, and its corners rounded by `round` metres. Without these it stays as drawn."""
    wiggle, radius = entry.get("wiggle", 0.0), entry.get("round", 0.0)
    if not wiggle and not radius:
        return entry
    shape = place.area(entry["area"])
    if wiggle:
        ring = np.array(shape.exterior.segmentize(30.0).coords)[:-1]
        along = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(ring, axis=0).T))])
        ahead, behind = np.roll(ring, -1, axis=0), np.roll(ring, 1, axis=0)
        tangent = ahead - behind
        normal = np.column_stack([tangent[:, 1], -tangent[:, 0]]) / np.maximum(np.hypot(*tangent.T), 1e-6)[:, None]
        rng = np.random.default_rng(sum(map(ord, entry["name"])))
        weights = sum(w for _, w in WAVES)
        offset = sum(w * np.sin(2 * np.pi * along / length + rng.uniform(0, 2 * np.pi)) for length, w in WAVES) / weights * wiggle
        shape = shapely.make_valid(shapely.Polygon(ring + normal * offset[:, None]))
    if radius:
        shape = shape.buffer(radius).buffer(-2 * radius).buffer(radius)
    largest = max(place.polygons(shape), key=lambda p: p.area)
    return {**entry, "area": _globe(largest.exterior)}


def _globe(line: BaseGeometry) -> list[list[float]]:
    lon, lat = place.to_globe(*np.array(line.simplify(1.0).coords).T)
    return np.column_stack([lat, lon]).tolist()
