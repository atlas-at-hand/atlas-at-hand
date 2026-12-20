"""The bridges of Venice: today's over the water that the map draws, from OpenStreetMap, and those drawn by hand in
content/venice/geography.yaml, such as the wooden Rialto bridges and the bridges to the mainland.

A bridge of today stands from the age in which the water under it was lagoon or canal and both its ends stood on land,
and not before 1400. That is a rule: most were of wood until the 15th to 18th centuries. `bridge_years` gives the best
known their own year. Venice's bridges are narrow and arch over the canals, high enough for a gondola.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import landmarks, place, shores
from atlas.importers.osm import Feature

WAYS = {"footway", "steps", "pedestrian", "path", "cycleway", "residential", "unclassified", "tertiary", "secondary", "primary", "service", "living_street"}
OLDEST, LONGEST = 1400, 400


def todays(geography: dict, features: list[Feature], water: shores.Waters) -> list[dict]:
    years = geography["bridge_years"]
    today = water.today.buffer(-1)
    shapely.prepare([today, *(shape for _, shape in water.ages)])
    found: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("bridge") in (None, "no", "boardwalk") or f.tags.get("highway") not in WAYS:
            continue
        shape = place.plane(f.shape)
        if max(np.abs(shape.bounds)) < place.HALF and today.intersects(shape.buffer(3)):
            found.setdefault(f.tags.get("name", "") or f.id, []).append(shape)
    out = []
    for name, pieces in sorted(found.items()):
        for whole in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if not today.intersects(whole) or not 6 < whole.length < LONGEST:
                continue
            year = years.get(name) or _dug(water, whole)
            wide = 9 if whole.length > 60 else 5
            low = {"clear": 2.2} if whole.length < 30 else {}
            out.append({"name": name, "from": year, "to": place.NOW, "width": wide, "shape": whole, "surface": "concrete" if year > 1920 else "travertine", **low})
    return out


def _dug(water: shores.Waters, bridge: shapely.LineString) -> int:
    """The first year from which the middle of a bridge lay in the water and its ends on land in every age."""
    middle = bridge.interpolate(0.5, normalized=True)
    ends = shapely.points(np.array([bridge.coords[0], bridge.coords[-1]])[:, :2])
    since = OLDEST
    for until, shape in water.ages:
        if not shape.contains(middle) or shapely.contains(shape, ends).any():
            since = max(since, until)
    return since


def lines(geography: dict, features: list[Feature], heights, water: shores.Waters) -> list[dict]:
    by_id = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type == "LineString"}
    drawn = []
    for entry in geography["bridges"]:
        if "osm" in entry:
            entry = {**entry, "shape": max(shapely.get_parts(shapely.line_merge(shapely.union_all([by_id[i] for i in entry["osm"]]))), key=lambda s: s.length)}
        elif "points" in entry:
            entry = {**entry, "shape": place.line(entry["points"])}
        drawn.append(entry)
    entries = [*drawn, *todays(geography, features, water)]
    return landmarks.lines({"walls": [], "aqueducts": [], "bridges": entries, "bridge_years": {}}, features, heights, water.today)
