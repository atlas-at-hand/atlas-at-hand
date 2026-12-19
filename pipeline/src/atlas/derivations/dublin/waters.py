"""The bay, the Liffey, the docks and the canals of Dublin through time.

Today's sea is OpenStreetMap's coastline, which comes up the Liffey to the East Link. The river above it is
OpenStreetMap's water of the Liffey, joined to the sea while it lies low. content/dublin/geography.yaml holds the land won
from the river and the bay (`fills`, each water until its year) and the docks, canals and ponds that were dug (`dug`, each
water from its year). Both are drawn by hand from general knowledge of old maps, and their edges are estimates.
"""

from __future__ import annotations

from dataclasses import dataclass

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place, shores
from atlas.importers.osm import Feature

# River water lower than this many metres in the model of the surface counts as tidal, and joins the sea.
TIDAL = 4.0
# Ponds and reservoirs that the geography does not name hold water from this year on. Rivers always do.
OTHERS = 1850
# Smaller waters are fountains and garden ponds, in square metres.
SMALLEST = 1500


def _is_water(feature: Feature) -> bool:
    return feature.tags.get("natural") == "water" and feature.shape.geom_type.endswith("Polygon")


def _window(shape: BaseGeometry) -> BaseGeometry:
    return shapely.make_valid(shape).intersection(shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF))


def tidal(features: list[Feature], heights: ground.Ground) -> BaseGeometry:
    """The sea, with the river areas that touch it, one after another, as long as they lie low."""
    sea = shores.sea(features, [], heights)
    left = [_window(place.plane(f.shape)) for f in features if _is_water(f) and f.tags.get("water") in ("river", "tidal", "harbour")]
    joined, grew = [sea], True
    while grew:
        whole = shapely.union_all(joined)
        grew, rest = False, []
        for river in left:
            if river.is_empty:
                continue
            x, y = river.representative_point().coords[0]
            if river.distance(whole) < 8 and heights.at(x, y)[0] < TIDAL:
                joined.append(river.buffer(1))
                grew = True
            else:
                rest.append(river)
        left = rest
    return shores.without_specks(shapely.union_all(joined).buffer(3).buffer(-3))


@dataclass
class Ages:
    """Today's water, the land won from it with the year by which each piece was land, and the water dug from a year on."""

    today: BaseGeometry
    fills: list[tuple[int, BaseGeometry]]
    dug: list[tuple[int, BaseGeometry]]

    def before(self, year: int) -> BaseGeometry:
        """The water until a year."""
        later = [shape for since, shape in self.dug if since >= year]
        won = [shape for made, shape in self.fills if made >= year]
        water = self.today.difference(shapely.union_all(later).buffer(1)) if later else self.today
        if not won and not later:
            return water
        # Round the corners of the hand-drawn areas a little: only near them, as the whole bay takes long.
        near = shapely.union_all([*won, *later]).buffer(40)
        clip = near.buffer(20)
        round_ = shapely.union_all([water.intersection(clip), *won]).buffer(5).buffer(-12).buffer(7).intersection(near)
        return shores.without_specks(shapely.union_all([water.difference(near), round_]))

    @property
    def years(self) -> list[int]:
        return sorted({made for made, _ in self.fills} | {since for since, _ in self.dug})

    def land_since(self, at: shapely.Geometry) -> int | None:
        """The year by which a place was land, if it was once water."""
        return max((made for made, shape in self.fills if shape.contains(at)), default=None)

    def dug_in(self, at: shapely.Geometry, reach: float = 0.0) -> int | None:
        """The year the water at a place, or as near as `reach`, was dug, if it was."""
        return min((since for since, shape in self.dug if shape.distance(at) <= reach), default=None)


def _inside(shape: BaseGeometry, box: list) -> bool:
    (south, west), (north, east) = box
    (x0, x1), (y0, y1) = place.to_plane([west, east], [south, north])
    x, y = shape.representative_point().coords[0]
    return x0 <= x <= x1 and y0 <= y <= y1


def _found(entry: dict, areas: list[tuple[Feature, BaseGeometry]]) -> list[BaseGeometry]:
    """The waters of today that an entry names: by OpenStreetMap's id, by name, or by kind inside a box."""
    found = [shape for f, shape in areas if f.id in entry.get("osm", []) or any(n in f.tags.get("name", "") for n in entry.get("names", []))
             or ("water" in entry and f.tags.get("water") == entry["water"] and _inside(shape, entry["box"]))]
    if "area" in entry:
        found.append(place.area(entry["area"]))
    if not found:
        raise ValueError(f"no water for {entry['name']}")
    return found


def ages(water: BaseGeometry, geography: dict, features: list[Feature]) -> Ages:
    """The fills and the waters dug, from the geography. Unnamed ponds and reservoirs come in OTHERS."""
    areas = [(f, _window(place.plane(f.shape))) for f in features if _is_water(f)]
    dug = []
    for entry in geography["dug"]:
        dug.append((place.year(entry["from"]), shapely.union_all(_found(entry, areas)).buffer(2).intersection(water)))
    named = shapely.union_all([d for _, d in dug]) if dug else shapely.Polygon()
    rivers = shapely.union_all([s for f, s in areas if f.tags.get("water") in ("river", "tidal", "harbour", "stream")])
    rest = water.difference(shapely.union_all([named, rivers.buffer(2)]))
    rest = shapely.union_all([p for p in place.polygons(rest) if p.area > SMALLEST and p.distance(rivers) > 3])
    if not rest.is_empty:
        dug.append((OTHERS, rest))
    # Fills reach over the waters dug later, which were land, or the bay, before them.
    open_ = water.difference(named)
    fills = []
    for entry in geography["fills"]:
        shape = place.area(entry["area"]) if "area" in entry else shapely.Polygon()
        if "osm" in entry:
            lines = [place.plane(f.shape) for f in features if f.id in entry["osm"]]
            if not lines:
                raise ValueError(f"OpenStreetMap has none of {entry['osm']}")
            shape = shapely.union_all([shape, *(s.buffer(entry.get("buffer", 20)) for s in lines)])
        fills.append((place.year(entry["year"]), shape.difference(open_)))
    # Land won earlier stays land when a later piece is drawn over it.
    fills = [(made, shape.difference(shapely.union_all([s for m, s in fills if m < made]))) for made, shape in fills]
    for _, shape in fills:
        shapely.prepare(shape)
    return Ages(water, fills, dug)


def whole(features: list[Feature], sea: BaseGeometry, inland: list[BaseGeometry]) -> BaseGeometry:
    """Today's water of every kind: the sea and tidal river, the rivers above them, the canals, docks and ponds."""
    return shores.without_specks(shapely.union_all([sea, *(p for p in inland if p.area > SMALLEST or p.distance(sea) < 3)]).buffer(1).buffer(-1))
