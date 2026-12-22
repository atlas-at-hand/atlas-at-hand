"""The rivers, canals, moats and lakes of Milan through time.

Today's outlines are OpenStreetMap's. `waters` in content/milan/geography.yaml gives the canals and lakes their first year, and
draws the ones that are gone: the inner ring, which was the moat of 1171 and then a canal until 1929, the basins of Santo
Stefano and San Marco, and the Martesana's last stretch.

- The canals are 9 to 20 metres wide, about one cell of the pictures of the water. They are drawn at least WIDE metres
  wide, so that they read as water and do not break into dashes.
- Water that no entry names is a river, which always ran, or a pond. Most ponds are pits from which gravel was dug for the
  growing city, so they are there from PONDS on. That is an estimate.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.derivations.london import _along_names
from atlas.importers.osm import Feature

WIDE = 15.0
PONDS = 1950
# How far from the line of a canal its water in the map still belongs to it.
REACH = 14.0
# Rivers that have always run, by their names in OpenStreetMap. They are drawn where their banks are mapped.
RIVERS = {"Lambro", "Fiume Lambro", "Fiume Olona", "Olona", "Fiume Lambro Meridionale"}


def lines(features: list[Feature], names: set[str]) -> list[BaseGeometry]:
    return [place.plane(f.shape) for f in features if f.tags.get("waterway") in ("canal", "river", "stream", "drain", "ditch") and not f.tags.get("tunnel")
            and f.shape.geom_type == "LineString" and f.tags.get("name") in names]


def waters(features: list[Feature], inland: list[BaseGeometry], geography: dict) -> shores.Waters:
    """Today's water, and the whole water until each year in which some was dug or filled."""
    pieces = [p for shape in inland for p in place.polygons(shape)]
    rivers = lines(features, RIVERS)
    near = shapely.union_all(rivers).buffer(REACH) if rivers else shapely.Polygon()
    shapely.prepare(near)
    parts: list[tuple[int, int, BaseGeometry]] = []
    left = pieces
    for entry in geography["waters"]:
        start, end = place.year(entry["from"]), place.year(entry.get("to", "now"))
        if canals := entry.get("canals"):
            found = lines(features, set(canals))
            if not found:
                raise ValueError(f"OpenStreetMap has no canal {canals}")
            line = shapely.union_all(found)
            if "within" in entry:
                line = line.intersection(place.area(entry["within"]))
            course = line.buffer(max(REACH, entry.get("width", 0) / 2))
            shapely.prepare(course)
            parts += [(start, end, p) for p in left if course.contains(p.representative_point())]
            left = [p for p in left if not course.contains(p.representative_point())]
            shape = line.buffer(max(WIDE, entry.get("width", 0)) / 2)
        elif "at" in entry:
            spot = shapely.Point(place.spot(entry["at"]))
            found = [p for p in left if p.distance(spot) < entry.get("near", 60)]
            if not found:
                raise ValueError(f"no water at {entry['name']}")
            left = [p for p in left if not any(p is q for q in found)]
            shape = shapely.union_all(found)
        elif "area" in entry:
            shape = place.area(entry["area"])
        else:
            found = [place.line(entry["points"])] if "points" in entry else [place.line(e["points"]) for e in _along_names([{"names": entry["streets"]}], features)]
            shape = shapely.union_all(found).buffer(max(WIDE, entry.get("width", 0)) / 2)
        parts.append((start, end, shape))
    parts += [(-9999 if near.intersects(p) else PONDS, place.NOW, p) for p in left]
    whole = lambda year: shapely.union_all([s for start, end, s in parts if start <= year < end or (year >= place.NOW <= end)]).buffer(1).buffer(-1).simplify(0.4)  # noqa: E731
    turns = sorted({y for start, end, _ in parts for y in (start, end) if place.here().first < y < place.NOW})
    return shores.Waters(whole(place.NOW), [(turn, whole(turn - 1)) for turn in turns])
