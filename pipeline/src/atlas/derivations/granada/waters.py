"""The Genil, its tributaries and the reservoirs of Granada in every age.

Today's water is OpenStreetMap's. The Genil and the rivers that join it in the Vega keep today's beds in every age; the
city walled the Genil's banks but did not move it. Ponds, basins and pits away from the rivers are taken as modern, from
1960, which is an estimate, and the reservoirs that content/granada/geography.yaml lists under `dug` hold water from the
year they were filled. The Darro has no area of water in OpenStreetMap, and at 8 metres it is narrower than a pixel
of the map's water (13 metres), so it is not drawn as water. Its bed along its line stays free of houses in every age,
and of today's streets where it runs vaulted below Plaza Nueva until the vaulting of 1854 to 1884 was done.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.madrid.waters import lakes
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 2500
# Ponds and pits away from the rivers from this year on.
PONDS = 1960
RIVERS = {"Río Genil", "Río Dílar", "Río Monachil", "Río Cubillas"}
# The Darro's width, and the year its vaulting below Plaza Nueva was done.
DARRO = 8
VAULTED = 1884


def today(inland: list[shapely.Polygon]) -> BaseGeometry:
    """The rivers and the larger ponds and reservoirs."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([p for p in inland if p.area > SMALLEST]).intersection(window)


def darro(features: list[Feature], *, vaulted: bool | None = None) -> BaseGeometry:
    """The bed of the Darro: all of it, or only where it runs vaulted today, or only where it runs open."""
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
             and f.tags.get("name") == "Río Darro" and (vaulted is None or bool(f.tags.get("tunnel")) == vaulted)]
    return shapely.union_all(lines).buffer(DARRO / 2, quad_segs=4) if lines else shapely.Polygon()


def rivers(features: list[Feature], now: BaseGeometry) -> BaseGeometry:
    """The rivers alone: the water along their lines."""
    line = shapely.union_all([place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
                              and f.tags.get("name") in RIVERS])
    near = line.buffer(30)
    return shapely.union_all([p for p in shapely.get_parts(now) if p.intersects(near) and p.intersection(near).area > 0.3 * min(p.area, 5000)])


def waters(geography: dict, features: list[Feature], now: BaseGeometry) -> Waters:
    """Today's water, the rivers alone until the ponds, and everything but the reservoirs until each was filled."""
    river = rivers(features, now)
    dug = lakes(geography, features)
    ages = []
    for until in sorted({PONDS} | {year for year, _ in dug}):
        water = river if until <= PONDS else now
        ages.append((until, water.difference(shapely.union_all([shape for year, shape in dug if year >= until]))))
    return Waters(now, ages)
