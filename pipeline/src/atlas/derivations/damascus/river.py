"""The Barada at Damascus, the canals that carry its water into the Ghouta, and the water that came later.

OpenStreetMap maps the Barada and most canals as lines, so they become strips of the widths in
content/damascus/geography.yaml. Where a canal runs in a pipe today, it is open until a year given there. The courses
of the large canals are also drawn by hand where the map has only pieces of them. Since the year they were covered they
are open only where the map draws them open.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Water that is smaller than this, in square metres, is a pool or a tank.
SMALLEST = 4000
# Drains and the water of pools are left out.
POOLS = {"pool", "fountain", "wastewater", "basin", "reservoir"}


def _lines(features: list[Feature], river: dict) -> tuple[list, list]:
    """The open and the covered strips of the Barada and the other running water of today."""
    names, widths = set(river["barada"]["names"]), river["widths"]
    open_, covered = [], []
    for f in features:
        kind = f.tags.get("waterway")
        if kind not in widths or not f.shape.geom_type.endswith("LineString"):
            continue
        named = bool(names & {f.tags.get("name"), f.tags.get("name:en")})
        half = (river["barada"]["width"] if named else widths[kind]) / 2
        strip = place.plane(f.shape).buffer(half, cap_style="round")
        hidden = f.tags.get("tunnel") in ("culvert", "yes") or f.tags.get("covered") == "yes" or f.tags.get("layer", "0").startswith("-")
        (covered if hidden else open_).append(strip)
    return open_, covered


def today(features: list[Feature], inland: list[shapely.Polygon], river: dict) -> tuple[BaseGeometry, BaseGeometry, BaseGeometry]:
    """The open running water of today, what runs in pipes, and all water of today that is large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    open_, covered = _lines(features, river)
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.tags.get("water") in ("river", "stream", "canal") and f.shape.geom_type.endswith("Polygon")]
    running = shapely.union_all([*open_, *rivers]).intersection(window)
    piped = shapely.union_all(covered).intersection(window).difference(running)
    ponds = [p for p in inland if p.area > SMALLEST and not running.contains(p.representative_point())]
    return running, piped, shapely.union_all([running, *ponds])


def canals(geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    out = []
    for entry in geography["river"]["canals"]:
        shape = channel([[*p, entry["width"]] for p in entry["points"]])
        out.append((rough(shape, min(2.0, entry["width"] / 6), 160), place.year(entry["from"]), place.year(entry["to"])))
    return out


def waters(geography: dict, running: BaseGeometry, piped: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which a canal came, a pipe was laid or the ponds were dug."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    entry = geography["river"]
    covered = place.year(entry["covered"])
    lines = [(piped, place.here().first, covered)]
    for shape, start, end in canals(geography):
        # A canal that still runs is open where today's map draws it open, and in a pipe elsewhere since `covered`.
        if end >= place.NOW and start < covered:
            lines += [(shape, start, covered), (shape.intersection(running.buffer(6)), covered, end)]
        else:
            lines.append((shape, start, end))
    ponds = whole.difference(running)
    turns = sorted({y for _, start, end in lines for y in (start, end) if place.here().first < y < place.NOW} | {place.year(entry["ponds_from"])})
    ages = []
    for at, then in zip([place.here().first, *turns], [*turns, place.NOW], strict=True):
        if then >= place.NOW:
            break
        parts = [running, *(shape for shape, start, end in lines if start <= at < end)]
        if at >= place.year(entry["ponds_from"]):
            parts.append(ponds)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(whole.union(shapely.union_all([shape for shape, start, end in lines if end >= place.NOW and start < place.NOW]).intersection(window)), ages)


def valley(geography: dict) -> BaseGeometry:
    """The land that the river and the canals water."""
    return rough(place.area(geography["valley"]).buffer(300).buffer(-600).buffer(300), 110, 700)
