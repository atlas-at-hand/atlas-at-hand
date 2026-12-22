"""The rivers and ponds of the valley of Oaxaca in every age.

The Atoyac and the Salado meet south of the city. OpenStreetMap has them as lines, and they keep today's beds in every
age, because no source gives an older one that could be drawn. In the dry months hardly any water runs in them. The
Jalatlaco, OpenStreetMap's Río San Felipe, ran along the eastern edge of the Spanish town, and flows under a street
today. No year was found for that, so `COVERED` is an estimate. Ponds and reservoirs hold water from 1960, another one.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 2500
PONDS, COVERED = 1960, 1955
WIDTHS = {"Río Atoyac": 26.0, "Río Salado": 14.0, "Río San Felipe": 9.0}
# The Atoyac above the city, which has no name on OpenStreetMap.
UNNAMED = {"w286018867": 20.0}


def _river(features: list[Feature], *, covered: bool) -> BaseGeometry:
    """The beds of the rivers, with the parts that run in a tunnel today or without them."""
    return shapely.union_all([
        place.plane(f.shape).buffer((WIDTHS.get(f.tags.get("name")) or UNNAMED[f.id]) / 2, cap_style="round", quad_segs=2) for f in features
        if f.shape.geom_type == "LineString" and "waterway" in f.tags and (f.tags.get("name") in WIDTHS or f.id in UNNAMED)
        and (covered or not (f.tags.get("tunnel") and f.tags.get("name") == "Río San Felipe"))])


def _window() -> BaseGeometry:
    return shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)


def today(features: list[Feature]) -> BaseGeometry:
    """The open rivers and the larger ponds and reservoirs."""
    ponds = [place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon") and f.tags.get("natural") == "water"
             and f.tags.get("water") not in ("pool", "fountain", "wastewater", "river")]
    ponds = [p for part in ponds for p in place.polygons(shapely.make_valid(part)) if p.area > SMALLEST]
    return shapely.union_all([_river(features, covered=False), *ponds]).intersection(_window())


def waters(features: list[Feature], now: BaseGeometry) -> Waters:
    """Today's water, and before it the rivers alone, with the Jalatlaco open."""
    return Waters(now, [(COVERED, _river(features, covered=True).intersection(_window())), (PONDS, _river(features, covered=False).intersection(_window()))])
