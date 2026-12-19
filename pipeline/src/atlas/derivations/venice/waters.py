"""The lagoon, its canals and the islands of Venice through time.

Today's water is the sea beside OpenStreetMap's coastline with the canals and basins inside it, without the salt
marshes (barene), which are land, and without the canals narrower than about ten metres, which the map could not draw
(Amsterdam's derivation takes them out). content/venice/geography.yaml holds the rest. Inside `core`, the islands of
the city, today's land is lagoon until the town's growth reaches it, so the first islands are small ones around their
churches that grow into one city by 1500. `fills` are land made later, each water until its year.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.amsterdam import waters as amsterdam
from atlas.derivations.paris.fabric import _patch
from atlas.derivations.city import place, shores
from atlas.derivations.tokyo import waters as tokyo
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (900, 1100, 1300, 1500, 1589, 1860, 1880, 1925, 1933, 1950, 1960, 1961, 1965)
# Kinds of wetland that are land above the water at most tides.
MARSH = {"saltmarsh", "marsh", "reedbed", "wet_meadow"}
# The land of an island lay this many metres beyond the houses of its time.
SHORE = 45.0


def marsh(features: list[Feature]) -> BaseGeometry:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    parts = [shapely.make_valid(place.plane(f.shape)) for f in features
             if f.tags.get("natural") == "wetland" and f.tags.get("wetland") in MARSH and f.shape.geom_type.endswith("Polygon")]
    return shapely.union_all(parts).intersection(window)


def today(sea: BaseGeometry, inland: list[BaseGeometry], marshes: BaseGeometry) -> tuple[BaseGeometry, BaseGeometry]:
    """Today's water without the narrow canals, and those canals."""
    pieces = [p for p in (*shapely.get_parts(sea), *inland) if not p.is_empty]
    water, narrow = amsterdam.today(pieces)
    return water.difference(marshes), narrow


def areas(entry: dict, by_id: dict[str, BaseGeometry]) -> BaseGeometry:
    """The ground of an entry: its `area`, its `circles`, or OpenStreetMap's areas of its `osm` ids."""
    shapes = []
    if "area" in entry:
        shapes.append(place.area(entry["area"]))
    shapes += [shapely.Point(place.spot(c["at"])).buffer(c["radius"], 12) for c in entry.get("circles", [])]
    ids = entry.get("osm", [])
    for name in [ids] if isinstance(ids, str) else ids:
        if name not in by_id:
            raise ValueError(f"OpenStreetMap has no area {name}")
        shapes.append(by_id[name])
    shape = shapely.union_all(shapes)
    if keep := entry.get("keep"):
        shape = shape.difference(shapely.Point(place.spot(keep["at"])).buffer(keep["radius"], 12))
    return shape


def wanted(geography: dict) -> set[str]:
    """The OpenStreetMap ids that the geography names."""
    out = set()
    for key in ("fills", "eras", "lost", "squares", "gardens"):
        for entry in geography.get(key, []):
            ids = entry.get("osm", [])
            out |= {ids} if isinstance(ids, str) else set(ids)
    return out


def polygons(features: list[Feature], ids: set[str]) -> dict[str, BaseGeometry]:
    return {f.id: shapely.make_valid(place.plane(f.shape)) for f in features if f.id in ids and f.shape.geom_type.endswith("Polygon")}


def waters(geography: dict, water: BaseGeometry, by_id: dict[str, BaseGeometry]) -> shores.Waters:
    made = [(place.year(f["year"]), areas(f, by_id)) for f in geography["fills"]]
    later = shapely.union_all([shape for _, shape in made])
    core = place.area(geography["core"]).difference(later)
    fills = [(year, shape) for year, shape in made]
    # The islands of the city: each step of its growth makes land of what lies between it and the step before.
    steps = _islands(geography["growth"])
    before = steps[0][1].buffer(SHORE)
    for year, shape in steps[1:]:
        grown = shape.buffer(SHORE)
        fills.append((year, core.intersection(grown).difference(before)))
        before = shapely.union_all([before, grown])
    fills.append((steps[-1][0], core.difference(before)))
    entries = [{"year": year, "area": _globe(piece.exterior)} for year, shape in fills for part in place.polygons(shape) for piece in _plain(part) if piece.area > 300]
    return tokyo.waters([], {"dug": [], "fills": entries, "islands": []}, water, AGES)


def _islands(growth: list[dict]) -> list[tuple[int, BaseGeometry]]:
    """The growth of the town as islands with uneven shores: each circle becomes a patch longer one way than the other,
    and each step holds the ones before it."""
    out, whole = [], shapely.Polygon()
    rng = np.random.default_rng(811)
    for entry in growth:
        shapes = [place.area(points) for points in entry.get("areas", [])]
        shapes += [_patch(*place.spot(c["at"]), c["radius"], rng) for c in entry.get("circles", [])]
        whole = shapely.union_all([whole, *shapes])
        out.append((place.year(entry["year"]), whole))
    return out


def _plain(shape: shapely.Polygon) -> list[shapely.Polygon]:
    """The same area in pieces without holes, cut across each hole, since a fill is one ring."""
    if not shape.interiors:
        return [shape]
    x = shapely.Polygon(shape.interiors[0]).representative_point().x
    x0, y0, x1, y1 = shape.bounds
    halves = [shape.intersection(shapely.box(x0 - 1, y0 - 1, x, y1 + 1)), shape.intersection(shapely.box(x, y0 - 1, x1 + 1, y1 + 1))]
    return [piece for half in halves for part in place.polygons(half) for piece in _plain(part)]


def _globe(ring: BaseGeometry) -> list[list[float]]:
    lon, lat = place.to_globe(*np.array(ring.simplify(1.0).coords).T)
    return np.column_stack([lat, lon]).tolist()
