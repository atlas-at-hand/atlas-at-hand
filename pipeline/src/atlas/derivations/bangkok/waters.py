"""The Chao Phraya, its old loop and the canals of Bangkok through time.

Today's outlines are OpenStreetMap's: its water areas, and its canals drawn as lines with the width they are tagged
with, or `NARROW` where they have none. Water narrower than about 20 metres does not show on the map, so canals are
drawn at least `LEAST` wide. Today's canals show at every date unless `waters` in content/bangkok/geography.yaml says
when they were dug or filled: today's by their ids, and lost ones as courses with a width at each point (`channel`).
Entries with `land` are ground that was dry, which the water of their years leaves out, and `cut` is a channel through
it. Before about 1542 the river went round the loop that is now the canals of Bangkok Noi and Bangkok Yai, and the
reach in front of the Grand Palace was land.
"""

from __future__ import annotations

import zlib

import numpy as np
import shapely
import shapely.ops
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# Water smaller than this, in square metres, is a pool or a basin, and is left to the map's green land.
SMALLEST = 2500
FLOWING = {"river", "stream", "canal", "riverbank"}
CANALS = {"river", "canal", "stream"}
# Metres across a canal that OpenStreetMap gives no width, and the least width that is drawn.
NARROW, LEAST = 12.0, 18.0
# A canal east of the river without a year in the geography is dug in one of these years, by chance: most of them were
# dug in the 19th century. Those west of the river, in the old orchards of Thonburi, are there from the start.
EAST_CANALS = (1800, 1825, 1850, 1875)
RIVER = "แม่น้ำเจ้าพระยา"


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def _tagged(feature: Feature) -> float:
    try:
        tagged = float(feature.tags.get("width", "").split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return 0.0
    return tagged if 2 < tagged < 400 else 0.0


def _width(feature: Feature) -> float:
    return max(_tagged(feature) or NARROW, LEAST)


def _entry(entry: dict, by_id: dict[str, Feature]) -> BaseGeometry:
    if "area" in entry:
        # Edges drawn by hand are as uneven as real ones.
        shape = rough(place.area(entry["area"]).buffer(-10).buffer(10), 6, 90)
        if "cut" in entry:
            shape = shape.difference(channel(entry["cut"]))
        return shape
    if "channel" in entry:
        return channel(entry["channel"])
    if missing := [i for i in entry["osm"] if i not in by_id]:
        raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
    parts = [_shape(by_id[i]) for i in entry["osm"]]
    if "width" in entry:
        return shapely.union_all([p.buffer(entry["width"] / 2) for p in parts])
    return shapely.union_all([p if p.geom_type.endswith("Polygon") else p.buffer(_width(by_id[i]) / 2) for i, p in zip(entry["osm"], parts, strict=True)])


def west_bank(features: list[Feature]) -> BaseGeometry:
    """The ground west of the Chao Phraya, cut from the window along the river's middle line."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    river = shapely.line_merge(shapely.union_all([place.plane(f.shape) for f in features
                                                  if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river" and f.tags.get("name") == RIVER]))
    line = max(shapely.get_parts(river), key=lambda part: part.length)
    coords = np.array(line.coords)
    if coords[0][1] < coords[-1][1]:
        coords = coords[::-1]
    # From beyond the north edge to beyond the south one.
    coords = np.vstack([[coords[0][0], 2 * place.HALF], coords, [coords[-1][0], -2 * place.HALF]])
    pieces = shapely.get_parts(shapely.ops.split(window, shapely.LineString(coords)))
    west = shapely.Point(-place.HALF * 0.95, 0)
    return next(p for p in pieces if p.contains(west))


def resolve(features: list[Feature], geography: dict) -> None:
    """Entries of the waters that give `names` take the ids of every water of OpenStreetMap with one of those names."""
    found: dict[str, list[str]] = {}
    for f in features:
        if f.tags.get("natural") == "water" or f.tags.get("waterway") in CANALS:
            for key in ("name", "name:en"):
                if key in f.tags:
                    found.setdefault(f.tags[key], []).append(f.id)
    for entry in geography["waters"]["entries"]:
        if "names" in entry:
            ids = sorted({i for name in entry.pop("names") for i in found.get(name, [])})
            if not ids:
                raise ValueError(f"OpenStreetMap has no water named as {entry['name']}")
            entry["osm"] = [*entry.get("osm", []), *ids]


def canals(features: list[Feature], geography: dict) -> list[tuple[Feature, BaseGeometry, int]]:
    """Today's canals drawn as lines that the geography does not name, each with its middle line and the year it was dug."""
    named = {i for entry in geography["waters"]["entries"] for i in entry.get("osm", [])}
    west = shapely.prepared.prep(west_bank(features))
    out = []
    for f in features:
        if f.id in named or f.shape.geom_type != "LineString" or f.tags.get("waterway") not in CANALS or f.tags.get("name") == RIVER:
            continue
        if f.tags.get("tunnel") or f.tags.get("layer", "0")[:1] == "-" or not (f.tags.get("name") or _tagged(f) >= 12):
            continue
        line = place.plane(f.shape)
        dug = place.here().first if west.contains(line.centroid) else EAST_CANALS[zlib.crc32(f.id.encode()) % len(EAST_CANALS)]
        out.append((f, line, dug))
    return out


def lines(features: list[Feature], geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    """The middle line of every canal with the years it was water: those of the geography's entries, and the rest. Entries
    with `trees: false` are left out, such as the wide old loop, whose banks were far from today's."""
    by_id = {f.id: f for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") in CANALS and f.tags.get("name") != RIVER}
    out = []
    for entry in geography["waters"]["entries"]:
        if entry.get("land") or entry.get("trees") is False:
            continue
        start, end = place.year(entry["from"]), place.year(entry.get("to", "now"))
        if "channel" in entry:
            out.append((place.line([p[:2] for p in entry["channel"]]), start, end))
        out += [(place.plane(by_id[i].shape), start, end) for i in entry.get("osm", []) if i in by_id]
    return out + [(line, dug, place.NOW) for _, line, dug in canals(features, geography)]


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    """Today's water, and all water until each year in which some of it came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # A closed way comes both as a line and as an area: the area is the water.
    by_id = {f.id: f for f in sorted((f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway")), key=lambda f: f.shape.geom_type.endswith("Polygon"))}
    entries, named = [], set()
    for entry in geography["waters"]["entries"]:
        named |= set(entry.get("osm", []))
        entries.append((place.year(entry["from"]), place.year(entry.get("to", "now")), bool(entry.get("land")), _entry(entry, by_id)))
    flowing, still, dug_polygons = [], [], {}
    west = shapely.prepared.prep(west_bank(features))
    for f in features:
        if f.id in named or not f.shape.geom_type.endswith("Polygon") or f.tags.get("natural") != "water":
            continue
        if f.tags.get("water") in ("pool", "fountain", "wastewater", "basin", "reservoir"):
            continue
        if f.tags.get("water") == "canal" and not west.contains(_shape(f).centroid):
            dug_polygons.setdefault(EAST_CANALS[zlib.crc32(f.id.encode()) % len(EAST_CANALS)], []).append(_shape(f))
            continue
        (flowing if f.tags.get("water") in FLOWING else still).append(_shape(f))
    entries.append((place.here().first, place.NOW, False, shapely.union_all(flowing)))
    dug: dict[int, list] = dug_polygons
    for f, line, year in canals(features, geography):
        dug.setdefault(year, []).append(line.buffer(_width(f) / 2, quad_segs=2))
    entries += [(year, place.NOW, False, shapely.union_all(shapes)) for year, shapes in dug.items()]
    entries.append((place.year(geography["waters"]["others"]), place.NOW, False, shapely.union_all([s for s in still if s.area > SMALLEST])))
    edges = sorted({year for start, end, _, _ in entries for year in (start, end) if place.here().first < year < place.NOW})
    ages = []
    for until in [year - 1 for year in edges]:
        wet = shapely.union_all([s for start, end, land, s in entries if start <= until < end and not land])
        dry = shapely.union_all([s for start, end, land, s in entries if start <= until < end and land])
        ages.append((until, wet.difference(dry).intersection(window).buffer(2).buffer(-2)))
    today = shapely.union_all([*inland, *(s for start, end, land, s in entries if end == place.NOW and not land)]).intersection(window)
    return shores.Waters(today, ages)
