"""The Tensift, the Issil and the streams from the Atlas, and the great basins of the gardens.

OpenStreetMap maps the rivers as lines, so those with a name in content/marrakesh/geography.yaml become strips of the
widths given there. The basins of the Menara and the Agdal are the map's outlines, holding water in the years written
there. Today's other ponds and reservoirs came late.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.damascus.river import SMALLEST
from atlas.importers.osm import Feature


def outline(features: list[Feature], osm_id: str) -> shapely.Polygon:
    """The largest polygon of an OpenStreetMap feature, in degrees."""
    shapes = [f.shape for f in features if f.id == osm_id and f.shape.geom_type.endswith("Polygon")]
    if not shapes:
        raise KeyError(f"OpenStreetMap has no outline {osm_id} around Marrakesh")
    return max(shapely.get_parts(shapes[0]), key=lambda p: p.area)


def rivers(features: list[Feature], river: dict) -> BaseGeometry:
    """The rivers and streams with a name, as strips of their widths."""
    widths = {name: entry["width"] for entry in river["rivers"] for name in entry["names"]}
    strips = []
    for f in features:
        if f.tags.get("waterway") not in ("river", "stream", "canal") or not f.shape.geom_type.endswith("LineString"):
            continue
        width = widths.get(f.tags.get("name", ""))
        if width:
            strips.append(place.plane(f.shape).buffer(width / 2, cap_style="round"))
    beds = [shapely.make_valid(place.plane(f.shape)) for f in features
            if f.tags.get("water") in ("river", "stream") and f.shape.geom_type.endswith("Polygon")]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([*strips, *beds]).intersection(window)


def basins(features: list[Feature], river: dict) -> list[tuple[BaseGeometry, int, int]]:
    """The basins of the gardens with the years they held water."""
    return [(place.plane(outline(features, b["osm"])), place.year(b["from"]), place.year(b["to"])) for b in river["basins"]]


def today(features: list[Feature], inland: list[shapely.Polygon], river: dict) -> tuple[BaseGeometry, list, BaseGeometry]:
    """The running water, the basins with their years, and every water of today large enough to read as water."""
    running = rivers(features, river)
    pools = basins(features, river)
    held = shapely.union_all([shape for shape, _, _ in pools])
    ponds = [p for p in inland if p.area > SMALLEST and not running.contains(p.representative_point()) and not held.intersects(p)]
    now = [shape for shape, _, end in pools if end >= place.NOW]
    return running, pools, shapely.union_all([running, *now, *ponds])


def waters(river: dict, running: BaseGeometry, pools: list, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which a basin was dug or the ponds came."""
    first, ponds_from = place.here().first, place.year(river["ponds_from"])
    ponds = whole.difference(shapely.union_all([running, *(shape for shape, _, _ in pools)]))
    turns = sorted({y for _, start, end in pools for y in (start, end) if first < y < place.NOW} | {ponds_from})
    ages = []
    for at, then in zip([first, *turns], turns, strict=False):
        parts = [running, *(shape for shape, start, end in pools if start <= at < end)]
        if at >= ponds_from:
            parts.append(ponds)
        ages.append((then - 1, shapely.union_all(parts)))
    return Waters(whole, ages)
