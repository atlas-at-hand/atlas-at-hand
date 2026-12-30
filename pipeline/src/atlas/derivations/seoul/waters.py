"""The Han, the Cheonggyecheon and the other waters of Seoul through time.

Today's outlines are OpenStreetMap's. Rivers and streams of today show at every date, ponds and lakes from `others` on,
as most of them were dug for parks after 1950. `waters` in content/seoul/geography.yaml says which waters came or went
in which year: today's by their ids, and the lost ones as areas, or as courses with a width at each point (`channel`). A narrow creek or a moat that keeps to its streets
has a `line` and one `width` instead, since a `channel` is smoothed over 600 metres.
Entries with `land` are islands or banks that were dry, which the water of their years leaves out. An entry with
`within` keeps only the part inside an area.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# Water smaller than this, in square metres, is a pool or a basin, and is left to the map's green land.
SMALLEST = 2500
FLOWING = {"river", "stream", "canal"}


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def _entry(entry: dict, by_id: dict[str, Feature]) -> BaseGeometry:
    if "shape" in entry:
        # Made by a city's own code, as Guangzhou's river is.
        return entry["shape"]
    if "within" in entry:
        return _entry({k: v for k, v in entry.items() if k != "within"}, by_id).intersection(place.area(entry["within"]))
    if "area" in entry:
        # Edges drawn by hand are as uneven as real ones.
        return rough(place.area(entry["area"]).buffer(-15).buffer(15), 10, 120)
    if "channel" in entry:
        return channel(entry["channel"])
    if "line" in entry:
        return place.line(entry["line"]).buffer(entry["width"] / 2)
    if missing := [i for i in entry["osm"] if i not in by_id]:
        raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
    parts = [_shape(by_id[i]) for i in entry["osm"]]
    if "width" in entry:
        return shapely.union_all([p.buffer(entry["width"] / 2) for p in parts])
    return shapely.union_all(parts)


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    """Today's water, and all water until each year in which some of it came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway")}
    entries, named = [], set()
    for entry in geography["waters"]["entries"]:
        named |= set(entry.get("osm", [])) if "width" not in entry else set()
        entries.append((place.year(entry["from"]), place.year(entry.get("to", "now")), bool(entry.get("land")), _entry(entry, by_id)))
    flowing, still = [], []
    for f in features:
        if f.id in named or not f.shape.geom_type.endswith("Polygon") or f.tags.get("natural") != "water":
            continue
        if f.tags.get("water") in ("pool", "fountain", "wastewater", "basin"):
            continue
        (flowing if f.tags.get("water") in FLOWING else still).append(_shape(f))
    entries.append((place.here().first, place.NOW, False, shapely.union_all(flowing)))
    entries.append((place.year(geography["waters"]["others"]), place.NOW, False, shapely.union_all([s for s in still if s.area > SMALLEST])))
    edges = sorted({year for start, end, _, _ in entries for year in (start, end) if place.here().first < year < place.NOW})
    ages = []
    for until in [year - 1 for year in edges]:
        wet = shapely.union_all([s for start, end, land, s in entries if start <= until < end and not land])
        dry = shapely.union_all([s for start, end, land, s in entries if start <= until < end and land])
        ages.append((until, wet.difference(dry).intersection(window).buffer(2).buffer(-2)))
    today = shapely.union_all([*inland, *(s for start, end, land, s in entries if end == place.NOW and not land)]).intersection(window)
    return shores.Waters(today, ages)
