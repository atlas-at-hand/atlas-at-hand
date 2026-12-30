"""The sea at Marseille in every age, drawn by hand in content/marseille/geography.yaml: the ancient harbour, whose horn at the
Bourse silted up, the basins of the arsenal and the customs, which were dug and filled again, and the coast before the ports."""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores


def waters(today: BaseGeometry, geography: dict) -> shores.Waters:
    """`today` is the sea. A fill was water until its `year`, and if it has a `since`, from that year on. What was `dug` was land until a year."""
    fills = [(place.year(e.get("since", -9999)), place.year(e["year"]), place.area(e["area"]).difference(today)) for e in geography["fills"]]
    dug = [(place.year(e["until"]), place.area(e["area"]).intersection(today)) for e in geography["dug"]]
    years = sorted({y for since, until, _ in fills for y in (since, until) if y > -9999} | {y for y, _ in dug})
    ages = []
    for year in years:
        dry = shapely.union_all([shape for made, shape in dug if made >= year])
        wet = [shape for since, until, shape in fills if since < year <= until]
        # Round the corners of the hand-drawn areas a little.
        ages.append((year, shores.without_specks(shapely.union_all([today.difference(dry), *wet]).buffer(5).buffer(-12).buffer(7))))
    return shores.Waters(today, ages)


def dry_since(ages: shores.Waters, at: shapely.Point) -> int | None:
    """The year by which a place was land for good, if it was once water."""
    return max((until for until, shape in ages.ages if shape.contains(at)), default=None)
