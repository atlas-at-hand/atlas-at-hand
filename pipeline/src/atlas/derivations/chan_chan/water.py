"""The sea and the river Moche in every age.

Today's coast and river are OpenStreetMap's. Where it draws the river only as a line, the bed is as wide as BED. The river
ran in a wider bed of stones before dykes held it, whose width is an estimate. Early in the 17th century treasure hunters
turned it against the Huaca del Sol; content/chan_chan/geography.yaml has the course that it may have had before
(`courses`), drawn by hand. The land that the canals watered is found as Lima's is (lima/water.py).
"""

from __future__ import annotations

from dataclasses import dataclass

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.lima.water import irrigated, sea_level
from atlas.importers.osm import Feature

__all__ = ["irrigated", "river", "sea_level", "waters"]

# Until dykes were built along its lower course, how much wider its bed of stones was on each side, and the width of its
# bed where the map has only a line, in metres.
DYKED, WIDER, BED = 1960, 14.0, 34.0
# How far from the line of the Moche an area of river can lie and still be part of its bed, in metres.
BESIDE = 200.0
NAMES = {"Río Moche", "Moche"}


def river(features: list[Feature]) -> BaseGeometry:
    """The Moche as OpenStreetMap draws its bed."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    course = shapely.union_all([place.plane(f.shape) for f in features
                                if f.tags.get("waterway") == "river" and f.tags.get("name") in NAMES and f.shape.geom_type == "LineString"])
    # The Río Seco at Huanchaco is a river on the map too, but its bed is dry in most years.
    beds = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")]
    beds = [bed for bed in beds if bed.distance(course) < BESIDE]
    return shapely.union_all([*beds, course.buffer(BED / 2)]).intersection(window).buffer(3).buffer(-3)


@dataclass
class Waters:
    """The sea and the river: today's, and all water until each year in which the river was turned or dyked."""

    sea: BaseGeometry
    moche: BaseGeometry
    # The year in which the river left each old course, that course, and the reach of today's that took its place.
    courses: list[tuple[int, BaseGeometry, BaseGeometry]]

    @property
    def today(self) -> BaseGeometry:
        return shapely.union_all([self.sea, self.moche])

    @property
    def years(self) -> list[int]:
        return sorted({until for until, _, _ in self.courses} | {DYKED})

    def before(self, year: int) -> BaseGeometry:
        bed = self.moche
        for until, old, reach in self.courses:
            if year <= until:
                bed = shapely.union_all([bed.difference(reach), old])
        if year <= DYKED:
            bed = rough(bed.buffer(WIDER), 6, 120).union(bed)
        return shapely.union_all([self.sea, bed])

    def land_since(self, at: shapely.Point) -> int | None:
        """No land here was won from the sea."""
        return None


def waters(sea: BaseGeometry, moche: BaseGeometry, entries: list[dict]) -> Waters:
    return Waters(sea, moche, [(place.year(e["until"]), place.line(e["points"]).buffer(e.get("width", BED) / 2), place.area(e["reach"])) for e in entries])
