"""The sea, the Lake of Tunis and the salt lakes in every age.

Today's sea is OpenStreetMap's coastline, and the lakes are its water areas. The earlier water is today's with the land
won from it since (`fills` in content/tunis/geography.yaml, water until their year) and without the harbours dug later
(`dug`, land until their year). Both are drawn by hand and are estimates. The sea is taken to lie at today's level in
every age: around Carthage it rose by less than a metre since Roman times, which a ground model of 30 m cells cannot show.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place, shores
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Lakes and salt flats smaller than this, in square metres, are ponds and basins that do not read as water.
SMALLEST = 20_000


def today(features: list[Feature], inland: list, surface: ground.Ground) -> tuple[BaseGeometry, BaseGeometry]:
    """The sea, and all water of today: the sea, the Lake of Tunis, the sebkhas and the larger ponds."""
    sea = shores.sea(features, inland, surface)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lakes = [p for p in inland if p.area > SMALLEST]
    return sea, shores.without_specks(shapely.union_all([sea, *lakes]).intersection(window).buffer(2).buffer(-2))


def ages(geography: dict, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which land was won from it or a harbour was dug."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    fills = [(place.year(e["year"]), _shape(e, whole).difference(whole)) for e in geography["fills"]]
    dug = [(place.year(e["year"]), place.area(e["area"]).intersection(whole)) for e in geography["dug"]]
    turns = sorted({year for year, _ in [*fills, *dug]})
    out = []
    for turn in turns:
        # The water in the years before `turn`: what was filled at it or later was still water, and what was dug then
        # or later was still land.
        wet = shapely.union_all([whole, *(shape for year, shape in fills if year >= turn)])
        dry = shapely.union_all([shape.buffer(3) for year, shape in dug if year >= turn] or [shapely.Polygon()])
        shape = shores.without_specks(wet.difference(dry).buffer(5).buffer(-12).buffer(7)).intersection(window)
        out.append((turn - 1, shape))
    return Waters(whole, out)


def harbours(geography: dict, whole: BaseGeometry) -> list[tuple[BaseGeometry, int, int]]:
    """The ground of the dug harbours from their year on, where houses give way to the water."""
    return [(place.area(e["area"]).intersection(whole).buffer(4), place.year(e["year"]), place.NOW) for e in geography["dug"]]


def _shape(entry: dict, whole: BaseGeometry) -> BaseGeometry:
    """An area of won land, or a dike along a line, `width` metres wide. Where the shore before is not known, the land
    won is the strip `widen` metres wide along today's water, inside the area, so that the old shore follows today's."""
    if "line" in entry:
        return place.line(entry["line"]).buffer(entry["width"] / 2)
    area = rough(place.area(entry["area"]), 40, 300)
    if "widen" not in entry:
        return area
    # Only the lake and the sea, not the ponds beside them.
    large = shapely.union_all([p for p in shapely.get_parts(whole) if p.area > 1e6])
    return area.intersection(rough(large.buffer(entry["widen"], quad_segs=4), 40, 300))
