"""The Tigris at Samarra, the great canal in the east, and the lake above the barrage.

Today's water is OpenStreetMap's. The barrage of the 1950s dams the river up to a lake, under which the palace of al-Haruni lies, so before
its year the river runs in a bed that content/samarra/geography.yaml draws there. The canals are lines with widths and years, by hand.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import course
from atlas.derivations.babylon.river import today as today
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters

# Waters of today smaller than this many square metres are ponds and pits, not the river.
POND = 60_000

__all__ = ["bed", "canals", "today", "waters"]


def bed(geography: dict, whole: BaseGeometry) -> BaseGeometry:
    """The river before the barrage: today's outside the lake, and the two arms drawn by hand inside it. OpenStreetMap calls the arms above the
    barrage a reservoir, so every large water outside the lake is the river."""
    lake = geography["river"]["lake"]
    old = shapely.union_all([rough(course(lake[part]), 9.0, 260) for part in ("bed", "arm")])
    arms = shapely.union_all([p for p in place.polygons(whole.difference(place.area(lake["area"]))) if p.area > POND])
    return arms.union(old).buffer(12).buffer(-12)


def canals(geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    return [(rough(course([[*p, c["width"]] for p in c["points"]]), min(3.0, c["width"] / 8), 200), place.year(c["from"]), place.year(c["to"])) for c in geography["river"]["canals"]]


def waters(geography: dict, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which a canal or the lake came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    entry = geography["river"]
    dammed, early, lines = place.year(entry["lake"]["from"]), bed(geography, whole), canals(geography)
    turns = sorted({dammed} | {year for _, start, end in lines for year in (start, end) if place.here().first < year < place.NOW})
    ages = []
    for at, then in zip([place.here().first, *turns], turns, strict=False):
        parts = [early if at < dammed else whole, *(shape for shape, start, end in lines if start <= at < end)]
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(whole, ages)
