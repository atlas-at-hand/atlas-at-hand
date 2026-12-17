"""The polders as the map sees them: long strips of meadow between ditches.

The peat around Amsterdam was drained from about 1000 by ditches dug every 30 to 100 metres, and the lakes drained in the
17th and 19th centuries were cut into fields in the same way. OpenStreetMap maps today's ditches as lines and as narrow
water. Inside today's meadows and fields they become the alpha of the land picture (city/ground.py, write_land): 0 on a
ditch, and a shade of its own for each strip between them. The map draws the strips once the land was drained.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import COVER_CELLS
from atlas.importers.osm import Feature

DITCHES = {"ditch", "drain", "canal", "stream"}
# Strips smaller than this are yards, gardens or corners, in square metres.
SMALLEST = 1500


def ditches(features: list[Feature], narrow: BaseGeometry) -> BaseGeometry:
    """Today's ditches as lines: those mapped as lines, and the edges of narrow water."""
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") in DITCHES and not f.tags.get("tunnel")]
    edges = [shapely.LineString(p.exterior.coords) for p in place.polygons(narrow)]
    return shapely.union_all([*lines, *edges])


def strips(fields: list[BaseGeometry], lines: BaseGeometry, seed: int = 1000) -> np.ndarray:
    """The alpha of the land picture."""
    rng = np.random.default_rng(seed)
    land = shapely.union_all(fields).buffer(2).buffer(-2)
    shapely.prepare(land)
    cut = shapely.intersection(lines, land.buffer(30))
    pieces = shapely.get_parts(shapely.polygonize(shapely.get_parts(shapely.node(shapely.union_all([cut, land.boundary])))))
    found = [p for p in pieces if p.area > SMALLEST and land.contains(p.representative_point())]
    step = 2 * place.HALF / COVER_CELLS
    transform = Affine(step, 0, -place.HALF, 0, -step, place.HALF)
    out = np.full((COVER_CELLS, COVER_CELLS), 255, np.uint8)
    if found:
        shades = rng.integers(100, 251, len(found))
        out = rasterize(list(zip(found, shades.tolist(), strict=True)), (COVER_CELLS, COVER_CELLS), transform=transform, fill=255, dtype="uint8")
    if not cut.is_empty:
        wet = rasterize([(cut, 1)], (COVER_CELLS, COVER_CELLS), transform=transform, fill=0, dtype="uint8").astype(bool)
        out[wet & (out < 255)] = 0
    return out
