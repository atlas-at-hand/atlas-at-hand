"""The Firth of Forth, the lochs of Edinburgh and the land won for the docks of Leith and Granton, in every age.

Today's coast is OpenStreetMap's (city/shores.py). Each piece of `fills` in content/edinburgh/geography.yaml was water
until its year, and some only from a year: the Nor' Loch was dammed in the valley north of the castle about 1460 and
drained from 1759. The waters of `dug` were dug or dammed later. All of these areas are drawn by hand and are estimates.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters, without_specks


def waters(geography: dict, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    """Today's water, and all water until each year in which a loch or a piece of shore came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    fills = [(place.year(f.get("from", -10_000)), place.year(f["year"]), place.area(f["area"]).difference(whole)) for f in geography["fills"]]
    ends = {year for _, year, _ in fills} | {first - 1 for first, _, _ in fills if first > -10_000} | {first - 1 for first, _ in later}
    ages = []
    for until in sorted(ends):
        gone = [shape for first, shape in later if first > until]
        wet = [shape for first, last, shape in fills if first <= until <= last]
        # Round the corners of the hand-drawn areas a little, but not today's narrow streams.
        drawn = shapely.union_all(wet).buffer(5).buffer(-12).buffer(7) if wet else shapely.Polygon()
        shape = shapely.union_all([whole.difference(shapely.union_all(gone)) if gone else whole, drawn])
        ages.append((until, without_specks(shape.intersection(window))))
    ages.append((place.NOW, whole))
    return Waters(whole, ages)


class Won:
    """Tells by which year a place won from the water was land."""

    def __init__(self, geography: dict):
        self.fills = [(place.year(f["year"]), place.area(f["area"])) for f in geography["fills"]]
        for _, shape in self.fills:
            shapely.prepare(shape)

    def since(self, at: shapely.Point) -> int | None:
        return max((year for year, shape in self.fills if shape.contains(at)), default=None)
