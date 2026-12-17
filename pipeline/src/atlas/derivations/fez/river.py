"""The Wadi Fes and its channels, and the land they water.

OpenStreetMap maps the river and its branches as lines, so they become strips of the widths in
content/fez/geography.yaml. Through the medina most of the river runs under streets and houses today. There it is open
until a year given there. The channels that the river was split into inside the walls are drawn by hand, as the map
has none of them, and are open until the same year. The years of each age's water are damascus/river.py's.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.damascus.river import SMALLEST
from atlas.importers.osm import Feature


def _lines(features: list[Feature], river: dict) -> tuple[list, list]:
    """The open and the covered strips of the river and its branches."""
    names, widths = set(river["main"]["names"]), river["widths"]
    left_out = set(river.get("left_out", []))
    open_, covered = [], []
    for f in features:
        kind = f.tags.get("waterway")
        if kind not in widths or not f.shape.geom_type.endswith("LineString") or f.id in left_out:
            continue
        named = bool(names & {f.tags.get("name"), f.tags.get("name:fr")})
        # Unnamed streams of the hills are dry most of the year, and too narrow to read as water.
        if not named and not f.tags.get("name") and kind == "stream":
            continue
        half = (river["main"]["width"] if named else widths[kind]) / 2
        strip = place.plane(f.shape).buffer(half, cap_style="round")
        hidden = f.tags.get("tunnel") in ("culvert", "yes", "building_passage") or f.tags.get("covered") == "yes" or f.tags.get("layer", "0").startswith("-")
        (covered if hidden else open_).append(strip)
    return open_, covered


def today(features: list[Feature], inland: list[shapely.Polygon], river: dict) -> tuple[BaseGeometry, BaseGeometry, BaseGeometry]:
    """The open running water of today, what runs under the streets, and all water of today large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    open_, covered = _lines(features, river)
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.tags.get("water") in ("river", "stream", "canal") and f.shape.geom_type.endswith("Polygon")]
    running = shapely.union_all([*open_, *rivers]).intersection(window)
    piped = shapely.union_all(covered).intersection(window).difference(running)
    ponds = [p for p in inland if p.area > SMALLEST and not running.contains(p.representative_point())]
    return running, piped, shapely.union_all([running, *ponds])


def valley(geography: dict) -> BaseGeometry:
    """The gardens and orchards that the river and its springs water."""
    return shapely.union_all([rough(place.area(area).buffer(120).buffer(-240).buffer(120), 60, 400) for area in geography["valley"]])
