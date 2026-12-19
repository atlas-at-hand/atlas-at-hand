"""The rivers and canals around Ayutthaya through time.

Today's outlines are OpenStreetMap's, read as Bangkok's are (bangkok/waters.py): water areas, and canals drawn as lines
with their tagged width or `NARROW`, never narrower than `LEAST`. `waters` in content/ayutthaya/geography.yaml says when
water came or went: today's by name or id, lost courses as `channel`s with a width at each point, and `land` for ground
that was dry in its years, with a `cut` through it. Canals that no entry names are as old as the city, but for the
irrigation and drainage canals of the Royal Irrigation Department, which come in the year of `irrigation`.
"""

from __future__ import annotations

import re

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.bangkok.waters import CANALS, FLOWING, SMALLEST, _entry, _shape, _tagged, _width, resolve
from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

__all__ = ["canals", "lines", "resolve", "waters"]

RIVERS = {"Chao Phraya River", "Pa Sak River", "Lop Buri River", "แม่น้ำเจ้าพระยา", "แม่น้ำป่าสัก", "แม่น้ำลพบุรี"}
# The canals of the irrigation projects of the 1950s and 1960s carry names such as "1L-P6 Irrigation Canal".
WORKS = re.compile(r"(Irrigation|Drainage) Canal|คลองส่งน้ำ|คลองระบาย")


def _named(feature: Feature) -> str:
    return feature.tags.get("name:en") or feature.tags.get("name") or ""


def _dug(feature: Feature, geography: dict) -> int:
    """The year an unnamed canal was dug: with the irrigation works, or as old as the city."""
    if WORKS.search(" ".join((feature.tags.get("name", ""), feature.tags.get("name:en", "")))):
        return place.year(geography["waters"]["irrigation"])
    return place.here().first


def canals(features: list[Feature], geography: dict) -> list[tuple[Feature, BaseGeometry, int]]:
    """Today's canals drawn as lines that the geography does not name, each with its middle line and the year it was dug."""
    named = {i for entry in geography["waters"]["entries"] for i in entry.get("osm", [])}
    out = []
    for f in features:
        if f.id in named or f.shape.geom_type != "LineString" or f.tags.get("waterway") not in CANALS or _named(f) in RIVERS:
            continue
        if f.tags.get("tunnel") or f.tags.get("layer", "0")[:1] == "-" or not (f.tags.get("name") or _tagged(f) >= 12):
            continue
        out.append((f, place.plane(f.shape), _dug(f, geography)))
    return out


def lines(features: list[Feature], geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    """The middle line of every canal with the years it was water. Entries with `trees: false` are left out."""
    by_id = {f.id: f for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") in CANALS and _named(f) not in RIVERS}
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
    flowing, still, dug = [], [], {}
    for f in features:
        if f.id in named or not f.shape.geom_type.endswith("Polygon") or f.tags.get("natural") != "water":
            continue
        if f.tags.get("water") in ("pool", "fountain", "wastewater", "basin", "reservoir"):
            continue
        if f.tags.get("water") == "canal":
            dug.setdefault(_dug(f, geography), []).append(_shape(f))
            continue
        (flowing if f.tags.get("water") in FLOWING else still).append(_shape(f))
    entries.append((place.here().first, place.NOW, False, shapely.union_all(flowing)))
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
