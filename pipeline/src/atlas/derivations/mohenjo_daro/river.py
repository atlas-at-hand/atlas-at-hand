"""The Indus and its branches at Mohenjo-daro in every age, and the ground of the mounds.

The river moves over its plain from flood to flood, and its courses before the maps of the 19th century are not known.
Those of content/mohenjo_daro/geography.yaml are drawn by hand, each for its years, and say so. Today's river is
OpenStreetMap's, and so are the canals and the lakes, which the irrigation of our time made.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place, shores
from atlas.importers.osm import Feature

# Smaller water of today is tanks and fish ponds, which would show as specks.
SMALLEST = 2500
FLOWING = ("river", "canal", "stream")
# The large canals are only lines on the map, and get this width in metres unless they carry one. Names are of OpenStreetMap.
CANAL, NARROW = 26.0, 8.0
# How far the mounds' own heights fade into the ground around them, in metres.
FADE = 40.0


def today(features: list[Feature], inland: list, widths: dict[str, float]) -> tuple[BaseGeometry, BaseGeometry]:
    """The rivers, and all water of today that is large enough to read as water. Canals drawn as lines count as wide as `widths` says for their name."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    rivers = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features
              if f.tags.get("natural") == "water" and f.tags.get("water") in FLOWING and f.shape.geom_type.endswith("Polygon")]
    canals = [place.plane(f.shape).buffer(widths[name] / 2, cap_style="flat").intersection(window) for f in features
              if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("canal", "river") and (name := f.tags.get("name:en") or f.tags.get("name")) in widths]
    flowing = shapely.union_all(rivers).buffer(2).buffer(-2)
    whole = shapely.union_all([flowing, *canals, *(p for p in inland if p.area > SMALLEST)])
    return flowing, shores.without_specks(whole.intersection(window).buffer(1).buffer(-1))


def relief(surface: ground.Ground, bare: ground.Ground, site: BaseGeometry) -> ground.Ground:
    """The bare ground, with the mounds as high as the satellites measured them: nobody lives there, so no roof hides the ground,
    and the rule that takes roofs off the plain would shave them."""
    grids = []
    for raw, grid, half in ((surface.all, bare.all, place.HALF), (surface.inner, bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        cell = 2 * half / grid.shape[0]
        inside = shapely.contains_xy(site, x.ravel(), y.ravel()).reshape(x.shape).astype(float)
        share = np.clip(ndimage.gaussian_filter(inside, FADE / 2 / cell), 0, 1)
        level = ndimage.gaussian_filter(raw, 8.0 / cell)
        grids.append(grid * (1 - share) + np.maximum(level, grid) * share)
    return ground.Ground(*grids)
