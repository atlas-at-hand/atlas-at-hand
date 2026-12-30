"""The sea at Hong Kong in every age: today's, and the land that was won from it piece by piece since 1841.

OpenHistoricalMap has nearly every piece of filled sea as an outline of its own, traced from old plans, with the last year in which
it was water. content/hong_kong/geography.yaml gives a year for the pieces without one, and draws what the map lacks. Each piece
goes with the nearest of the ages listed there, so that the city needs one picture of the sea for each age and not for each
piece. Reservoirs are the other way round: water that was land before its dam.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Shores
from atlas.importers import ohm_hong_kong as ohm
from atlas.importers.osm import Feature

# A piece smaller than this many square metres does not show, and one without a year may only be left out silently if it is smaller than LOOSE.
SMALL, LOOSE = 150.0, 8_000.0
# Water left over between two filled pieces, up to this many square metres, is a fault of the outlines and no pond.
PUDDLE = 30_000.0
# Before this year no pier or breakwater is part of the shore, so land thinner than twice so many metres is a fault too.
SPITS = (1960, 7.0)
# How far the pieces reach into each other, so that no thread of land stays between two of them.
OVER = 2.0
# The coast keeps its corners to within so many metres, a tenth of a cell of the map's pictures.
FINE = 1.3


@dataclass
class Harbour(Shores):
    """Today's sea, the land won from it, and water inland that people made."""

    # The first year of each reservoir with its outline.
    lakes: list[tuple[int, BaseGeometry]] = field(default_factory=list)

    def before(self, year: int) -> BaseGeometry:
        water = super().before(year)
        parts = shapely.get_parts(water)
        water = shapely.union_all(parts[(shapely.area(parts) > PUDDLE) | shapely.intersects(parts, self.today)])
        if year < SPITS[0]:
            # Threads of land between two pieces, or between a piece and today's sea, are faults of the outlines.
            water = water.union(water.buffer(SPITS[1], join_style="mitre").buffer(-SPITS[1], join_style="mitre"))
        later = [shape.buffer(4, quad_segs=2) for made, shape in self.lakes if made >= year]
        return water.difference(shapely.union_all(later)) if later else water


def parcels(features: Iterable[Feature]) -> list[Feature]:
    """The outlines of water that was filled."""
    return [f for f in features if f.shape.geom_type.endswith("Polygon") and ohm.years(f)[0] is None and (
        f.tags.get("natural") in ("bay", "strait") or f.tags.get("water") in ("sea", "basin") or (f.tags.get("natural") == "water" and "water" not in f.tags))]


def harbour(today: BaseGeometry, features: Iterable[Feature], inland: list[shapely.Polygon], written: dict) -> Harbour:
    """The sea in every age. `written` is the part `sea` of the city's geography."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    today = shapely.make_valid(today.simplify(FINE))
    ages = sorted(written["ages"])
    islands = shapely.union_all([place.area(e["area"]) for e in written["islands"]])

    def age(year: int) -> int:
        return min(ages, key=lambda a: (abs(a - year), a))

    found: dict[int, list[BaseGeometry]] = {a: [] for a in ages}
    known = shapely.Polygon()
    for entry in written["instead"]:
        shape = place.area(entry["area"]).difference(known)
        found[age(entry["year"])].append(shape)
        known = known.union(shape)
    first = known
    dated, loose = [], []
    for f in parcels(features):
        if f.id in written["leave"]:
            continue
        shape = shapely.make_valid(place.plane(f.shape).simplify(FINE)).intersection(window)
        if shape.difference(today).area < SMALL:
            continue
        year = written["made"].get(f.id) or ohm.years(f)[1]
        if year is None:
            if shape.difference(today).area > LOOSE:
                loose.append(f.id)
            continue
        dated.append(shape)
        found[age(year)].append(shape.difference(first))
    if loose:
        raise ValueError(f"no year for the filled sea of {', '.join(sorted(loose))}")
    known = shapely.union_all([known, *dated])
    for entry in written["more"]:
        shape = (place.line(entry["line"]).buffer(entry["width"] / 2) if "line" in entry else place.area(entry["area"])).difference(known)
        found[age(entry["year"])].append(shape)
        known = known.union(shape)
    fills = []
    for a in ages:
        shape = shapely.union_all([s.buffer(OVER, quad_segs=2) for s in found[a]]).difference(shapely.union_all([today, islands]))
        fills.append((a, shape.simplify(0.3)))
    lakes = []
    for lake in written["lakes"]:
        at = shapely.Point(place.spot(lake["at"]))
        lakes.append((lake["year"], next(p for p in inland if p.buffer(5).contains(at))))
    return Harbour(shapely.union_all([today, *(shape for _, shape in lakes)]), fills, lakes)
