"""The Neva, its arms, the canals and the Gulf of Finland in every age.

Today's water is OpenStreetMap's: the sea beside its coastline, the rivers and canals, and ponds large enough to read
as water. content/st_petersburg/geography.yaml says what changed: land won from the Gulf with the year by which it was
land, waters of today with the year they were dug, and waters that are gone, drawn by hand with a width at every point.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.derivations.moscow.waters import course
from atlas.importers.osm import Feature

# Ponds smaller than this, in square metres, are left to the map's green land.
SMALLEST = 2500
RIVERS = {"river", "canal", "oxbow", "stream_pool", "moat", "ditch"}


def today(features: list[Feature], inland: list[shapely.Polygon], sea: BaseGeometry) -> BaseGeometry:
    """The sea, the rivers and canals, and the larger ponds."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.shape.geom_type.endswith("Polygon") and (f.tags.get("water") in RIVERS or f.tags.get("waterway") == "riverbank")]
    whole = shapely.union_all([sea, *rivers, *(p for p in inland if p.area > SMALLEST)]).intersection(window)
    return shores.without_specks(whole.buffer(2).buffer(-2))


def _shapes(entry: dict, known: dict[str, list[BaseGeometry]]) -> BaseGeometry:
    if missing := [name for name in entry.get("osm", []) if name not in known]:
        raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
    parts = [s for name in entry.get("osm", []) for s in known[name]]
    parts += [place.area(points) for points in entry.get("areas", [])]
    parts += [course(points) for points in entry.get("channels", [])]
    return shapely.union_all(parts)


def waters(geography: dict, features: list[Feature], whole: BaseGeometry, inland: list[shapely.Polygon],
           corners: int = 16) -> shores.Waters:
    """Today's water, and all water until each year in which something changed. Fewer `corners` on a round bank take less time."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    known: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if f.shape.geom_type.endswith("Polygon") and (f.tags.get("natural") == "water" or f.tags.get("waterway") == "riverbank"):
            shape = shapely.make_valid(place.plane(f.shape))
            for key in {f.id, f.tags.get("name", "")} - {""}:
                known.setdefault(key, []).append(shape)
    # Land of today that was water until a year: won from the Gulf, or a bank moved out into the river.
    won = [(place.year(e["year"]), shapely.union_all([place.area(a) for a in e["areas"]]).difference(whole)) for e in geography["fills"]]
    # Water of today that was land before a year.
    dug = [(place.year(e["from"]), _shapes(e, known)) for e in geography["dug"]]
    # Ponds in gardens, parks and pits, which the bog before the city did not have.
    ponds = geography["ponds"]
    # Small waters that were there before the city, such as the strait behind the fortress, are not ponds.
    natural = shapely.union_all([s for name in ponds.get("natural", []) for s in known[name]] or [shapely.Polygon()])
    small = [p for p in inland if SMALLEST < p.area < ponds["smaller"] and p.intersects(whole) and p.intersection(natural).area < p.area / 2]
    dug += [(place.year(ponds["from"]), shapely.union_all(small).buffer(2))] if small else []
    # Water that is gone, from a year until a year.
    lost = [(place.year(e["from"]), place.year(e["to"]), _shapes(e, known)) for e in geography["lost"]]
    years = sorted({y for y, _ in won} | {y for y, _ in dug} | {y for a, b, _ in lost for y in (a, b) if y != place.NOW} - {place.NOW})
    ages = []
    for until in years:
        # The water in the years just before `until`.
        year = until - 1
        shape = shapely.union_all([
            whole.difference(shapely.union_all([s for start, s in dug if start > year] or [shapely.Polygon()])),
            *(s for made, s in won if made > year),
            *(s for start, end, s in lost if start <= year < end),
        ])
        ages.append((until, shores.without_specks(shape.intersection(window).buffer(3, corners).buffer(-3, corners))))
    return shores.Waters(whole, [*ages, (place.NOW, whole)])


class Dry:
    """From when on a place is land: after the last age in which it was water."""

    def __init__(self, water: shores.Waters):
        self.ages = [(until, shape) for until, shape in water.ages if until != place.NOW]
        for _, shape in self.ages:
            shapely.prepare(shape)

    def since(self, at: shapely.Point) -> int | None:
        return max((until for until, shape in self.ages if shape.contains(at)), default=None)

    def many(self, spots: np.ndarray) -> np.ndarray:
        """The year from which each place is land, or -9999 for land in every age."""
        out = np.full(len(spots), -9999)
        points = shapely.points(spots)
        for until, shape in self.ages:
            wet = shapely.contains(shape, points)
            out[wet] = np.maximum(out[wet], until)
        return out
