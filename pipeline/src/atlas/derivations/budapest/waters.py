"""The Danube in every age: today's from OpenStreetMap, and before the quays and the regulation of the 1870s wider.

Moscow's waters.py makes today's water, the waters dug later and the channels and ponds drawn by hand. Here the river
also grows by some metres along the stretches where stone quays were built from the 1850s to the 1880s
(content/budapest/geography.yaml, `banks`), which is an estimate.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.moscow import waters as moscow


def waters(geography: dict, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    found = moscow.waters(geography, whole, later)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ages = []
    for until, shape in found.ages:
        wider = [whole.buffer(b["by"], quad_segs=4).intersection(place.area(b["area"])) for b in geography["rivers"].get("banks", []) if until <= place.year(b["until"])]
        if wider:
            shape = shapely.union_all([shape, *wider]).intersection(window).buffer(2).buffer(-2)
        ages.append((until, shape))
    return Waters(found.today, ages)
