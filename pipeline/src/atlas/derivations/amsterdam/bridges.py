"""The bridges over the canals, the Amstel and the IJ: today's from OpenStreetMap, and those drawn by hand in
content/amsterdam/geography.yaml.

A bridge of today stands from the age in which the water under it was dug and both its ends stood on land, since the
streets on both banks were laid out with the canal, and is of brick or stone until 1900. Beyond the old town, where
the roads are of our time, none stands before 1850. That is a rule: many were wooden drawbridges at first and were
rebuilt several times. `bridge_years` gives the larger ones their own year.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import landmarks, place, shores
from atlas.importers.osm import Feature

ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "pedestrian", "cycleway"}
# Bridges in the old city were never older than this, and those of the polders are of our time: their first year, and
# metres from the Dam, or from the geography's `old_town`, where the polders begin.
OLDEST, LONGEST = 1300, 400
POLDERS, FARTHER = 1850, 3000.0


def todays(geography: dict, features: list[Feature], water: shores.Waters) -> list[dict]:
    years = geography["bridge_years"]
    middle = shapely.Point(place.spot(geography["old_town"]) if "old_town" in geography else (0, 0))
    today = water.today.buffer(-1)
    shapely.prepare([today, *(shape for _, shape in water.ages)])
    found: dict[tuple[str, bool], list] = {}
    for f in features:
        rail = f.tags.get("railway") in ("rail", "tram", "subway", "light_rail")
        if f.shape.geom_type != "LineString" or not f.tags.get("bridge") or f.tags.get("bridge") in ("no", "boardwalk") or not (rail or f.tags.get("highway") in ROADS):
            continue
        shape = place.plane(f.shape)
        if max(np.abs(shape.bounds)) < place.HALF and today.intersects(shape):
            found.setdefault((f.tags.get("name", "") or f.id, rail), []).append(shape)
    out = []
    for (name, rail), pieces in sorted(found.items()):
        for whole in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if not today.intersects(whole) or not 6 < whole.length < LONGEST:
                continue
            year = years.get(name) or (1890 if rail else _dug(water, whole, middle))
            wide = 10 if rail else 16 if whole.length > 60 else 12
            # The canal bridges arch a little over the street; the map makes others high enough for ships.
            low = {"clear": 2.4} if whole.length < 60 and not rail else {}
            out.append({"name": name, "from": year, "to": place.NOW, "width": wide, "shape": whole, "surface": "concrete" if year > 1910 else "travertine", **low})
    return out


def _dug(water: shores.Waters, bridge: shapely.LineString, town: shapely.Point) -> int:
    """The first year from which the middle of a bridge lay in the water and its ends on land in every age."""
    middle = bridge.interpolate(0.5, normalized=True)
    ends = shapely.points(np.array([bridge.coords[0], bridge.coords[-1]])[:, :2])
    since = OLDEST if middle.distance(town) < FARTHER else POLDERS
    for until, shape in water.ages:
        if not shape.contains(middle) or shapely.contains(shape, ends).any():
            since = max(since, until)
    return since


def lines(geography: dict, features: list[Feature], heights, water: shores.Waters) -> list[dict]:
    entries = [*geography["bridges"], *todays(geography, features, water)]
    return landmarks.lines({"walls": [], "aqueducts": [], "bridges": entries, "bridge_years": {}}, features, heights, water.today)
