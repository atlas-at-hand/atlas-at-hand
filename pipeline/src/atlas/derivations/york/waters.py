"""The Ouse, the Foss and the King's Fishpool in every age.

Today's rivers are OpenStreetMap's. Both were wider before the town took ground from their banks, by the metres that
`banks` in content/york/geography.yaml gives. In 1069 the Conqueror dammed the Foss below his castle, and the pool behind
the dam filled the low ground up to the walls until it silted up. The pieces of `fills` were water from and until their
years, and the waters of `dug` were dug later, and so were all other ponds of today (`ponds`). How wide the rivers were and where the pool lay are estimates from the low
ground on Ordnance Survey's heights.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters, without_specks


def pool(geography: dict) -> BaseGeometry:
    """All the ground that the King's Fishpool ever covered, but not the castle's moat."""
    return shapely.union_all([place.area(f["area"]) for f in geography["fills"] if f.get("flat", True)]).buffer(8).buffer(-8)


def ponds(geography: dict, river: BaseGeometry, whole: BaseGeometry, dug: list[tuple[int, BaseGeometry]]) -> tuple[int, BaseGeometry]:
    """The lakes and ponds of today that `dug` does not name, with the one year that stands for all of them."""
    return place.year(geography["ponds"]), whole.difference(shapely.union_all([river.buffer(3), *(shape for _, shape in dug)])).buffer(3)


def waters(geography: dict, rivers: BaseGeometry, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    """`rivers` are today's rivers, and `whole` is all of today's water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    fills = [(place.year(f["from"]), place.year(f["year"]), place.area(f["area"])) for f in geography["fills"]]
    natural = rivers.difference(shapely.union_all([shape.buffer(0.5) for _, shape in later])) if later else rivers
    banks = [(place.year(b["until"]), natural.buffer(b["by"], quad_segs=4).intersection(place.area(b["area"]))) for b in geography["banks"]]
    ends = {year for _, year, _ in fills} | {first - 1 for first, _, _ in fills} | {first - 1 for first, _ in later} | {until for until, _ in banks}
    ages = []
    for until in sorted(ends):
        gone = [shape for first, shape in later if first > until]
        wet = [shape for first, last, shape in fills if first <= until <= last]
        # Round the corners of the hand-drawn areas a little, but not today's rivers.
        drawn = shapely.union_all(wet).buffer(9).buffer(-15).buffer(6) if wet else shapely.Polygon()
        wider = [shape for last, shape in banks if until <= last]
        shape = shapely.union_all([whole.difference(shapely.union_all(gone)) if gone else whole, drawn, *wider])
        ages.append((until, without_specks(shape.intersection(window))))
    ages.append((place.NOW, whole))
    return Waters(whole, ages)
