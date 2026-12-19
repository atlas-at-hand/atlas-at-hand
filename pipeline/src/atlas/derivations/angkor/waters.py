"""The water of Angkor through time: the barays, the moats, the ponds and the Siem Reap river.

Today's outlines are OpenStreetMap's: its water areas, and its rivers and canals drawn as lines with the width they are
tagged with, or `NARROW` where they have none. Water narrower than about 20 metres does not show on the map, so lines
are drawn at least `LEAST` wide. `waters` in content/angkor/geography.yaml says when the great works held water: today's
by their ids, and lost ones such as the East Baray and the Indratataka as outlines drawn by hand (`area`). An entry with
`land` is ground that was dry until its `to`, such as the bed of the West Baray before it was dug, which the water of
its years leaves out. Small ponds of today count from `ponds`, since most of the trapeang around the temples and the
house mounds are old, and other water from `others`. The ponds of the medieval houses (fabric.py) come and go with them.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# Water smaller than this, in square metres, is a pool or a tank, and is left to the map's green land.
SMALLEST = 600
LINES = {"river", "canal", "stream"}
# Metres across a river or canal that OpenStreetMap gives no width, and the least width that is drawn.
NARROW, LEAST = 10.0, 16.0
# Ponds of today that are as old as the medieval city, by their tags.
OLD_PONDS = {"pond", "moat", "lake", "reflecting_pool"}


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def _width(feature: Feature) -> float:
    try:
        tagged = float(feature.tags.get("width", "").split()[0].replace(",", "."))
    except (ValueError, IndexError):
        tagged = 0.0
    return max(tagged if 2 < tagged < 200 else NARROW, LEAST)


def _entry(entry: dict, by_id: dict[str, Feature]) -> BaseGeometry:
    if "area" in entry:
        # Edges drawn by hand are as uneven as real ones, but the barays were dug straight.
        return rough(place.area(entry["area"]), entry.get("rough", 4), 160)
    if missing := [i for i in entry["osm"] if i not in by_id]:
        raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
    parts = [_shape(by_id[i]) for i in entry["osm"]]
    if "inset" in entry:
        # The area of an archaeological site holds its banks too.
        return shapely.union_all(parts).buffer(-entry["inset"], join_style="mitre")
    return shapely.union_all([p if p.geom_type.endswith("Polygon") else p.buffer(entry.get("width", _width(by_id[i])) / 2) for i, p in zip(entry["osm"], parts, strict=True)])


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry], ponds: list[tuple[BaseGeometry, int, int]]) -> shores.Waters:
    """Today's water, and all water until each year in which some of it came or went. `ponds` are the medieval houses' own."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # A closed way comes both as a line and as an area: the area is the water.
    by_id = {f.id: f for f in sorted((f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway") or f.tags.get("historic")),
                                     key=lambda f: f.shape.geom_type.endswith("Polygon"))}
    config = geography["waters"]
    entries, named = [], set()
    for entry in config["entries"]:
        named |= set(entry.get("osm", []))
        entries.append((place.year(entry["from"]), place.year(entry.get("to", "now")), bool(entry.get("land")), _entry(entry, by_id)))
    old, new, running = [], [], []
    for f in features:
        if f.id in named:
            continue
        if f.shape.geom_type == "LineString" and f.tags.get("waterway") in LINES and not f.tags.get("tunnel"):
            running.append(_shape(f).buffer(_width(f) / 2, quad_segs=2))
            continue
        if not f.shape.geom_type.endswith("Polygon") or f.tags.get("natural") != "water":
            continue
        if f.tags.get("water") in ("pool", "fountain", "wastewater"):
            continue
        shape = _shape(f)
        if shape.area < SMALLEST:
            continue
        if f.tags.get("water") in ("river", "stream", "canal"):
            running.append(shape)
        elif f.tags.get("water") in OLD_PONDS or "Ancient" in f.tags.get("name", "") or "Ancient" in f.tags.get("name:en", ""):
            old.append(shape)
        else:
            new.append(shape)
    entries.append((place.year(config["river"]), place.NOW, False, shapely.union_all(running)))
    entries.append((place.year(config["ponds"]), place.NOW, False, shapely.union_all(old)))
    entries.append((place.year(config["others"]), place.NOW, False, shapely.union_all(new)))
    # Close the slivers between the pieces of each water once; the ponds of the houses are plain rectangles.
    entries = [(start, end, land, shape.buffer(2).buffer(-2)) for start, end, land, shape in entries]
    entries += [(start, end, False, shape) for shape, start, end in ponds]
    edges = sorted({year for start, end, _, _ in entries for year in (start, end) if place.here().first < year < place.NOW})
    ages = []
    for until in [year - 1 for year in edges]:
        wet = shapely.union_all([s for start, end, land, s in entries if start <= until < end and not land])
        dry = shapely.union_all([s for start, end, land, s in entries if start <= until < end and land])
        ages.append((until, wet.difference(dry).intersection(window)))
    today = shapely.union_all([*(s for s in inland if s.area >= SMALLEST), *(s for start, end, land, s in entries if end == place.NOW and not land)])
    today = today.difference(shapely.union_all([s for start, end, land, s in entries if end == place.NOW and land])).intersection(window)
    return shores.Waters(today, ages)

