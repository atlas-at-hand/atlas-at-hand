"""The houses of Lahore before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The quarters of content/lahore/geography.yaml fill and empty with the city's fortunes. A house is drawn as Delhi's
of its style and age (delhi/fabric.py): before Akbar the walled city's houses are of the sultans' style. The suburbs
outside the walls lie along their `roads` and around their `clusters`, and their lots fill from there outwards, so
that they thin towards the fields and empty from their edges.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.delhi.fabric import house
from atlas.importers.osm import Feature

# The Mongols sack the city, Timur's army comes, Akbar makes it his capital, Ranjit Singh takes it, the British come, and Partition.
TURNS = (1241, 1398, 1584, 1799, 1849, 1947)
LOT = 240
# Akbar's capital, from which the houses of the Mughal style are drawn.
MUGHAL = 1560
# The walls keep these to their own ground.
WALLED = {"The fort"}
# How much of a suburb's lot's rank comes from how far out it lies from the road or place it grew from, the rest being
# chance. Above about 1 - DRAWN of the way out, a lot is never built on.
DRAWN = 0.7


def towns(geography: dict, features: list[Feature], dry: Dry, closed: BaseGeometry, seed: int = 1584) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = _quarters(geography["towns"])
    spines = {entry["name"]: _spines(entry) for entry in geography["towns"] if "roads" in entry}
    for quarter in found:
        if quarter.name not in spines and quarter.name not in WALLED and styles[quarter.name] != "colonial":
            quarter.area = rough(quarter.area, 22, 180)
    old = [q for q in found if styles[q.name] == "mughal" and q.name not in spines]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        return house("sultanate" if style == "mughal" and start < MUGHAL else style, shape, start, end, rng)

    def rank(quarter: Quarter, shape: shapely.Polygon, first: float) -> float:
        """A suburb's lots by a road or by the place it grew around fill first; those out in the fields fill last."""
        if quarter.name not in spines:
            return first
        middle = shape.centroid
        out = min(1.0, min(spine.out(middle) for spine in spines[quarter.name]))
        return (1 - DRAWN) * first + DRAWN * out**1.3

    houses = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=430, block=2600, rank=rank)
    return on_land(houses, dry)


@dataclass(frozen=True)
class Spine:
    """A road a suburb grew along, or a place it grew around (a line of no length), and how far it reached from it."""

    line: BaseGeometry
    reach: float

    def width(self, along: np.ndarray | float) -> np.ndarray:
        """How far the suburb reaches at so many metres along the road: less far from the gate, and unevenly."""
        length = max(self.line.length, 1.0)
        phase = (self.line.centroid.x + self.line.centroid.y) / 97
        along = np.asarray(along)
        wave = 0.75 + 0.45 * np.sin(along / 260 + phase) + 0.25 * np.sin(along / 110 + 2 * phase)
        # Where the wave dips below naught, fields or gardens come up to the road.
        return self.reach * np.clip(wave, 0, 1.4) * (1 - 0.4 * along / length)

    def out(self, point: shapely.Point) -> float:
        """How far out a point lies, 0 on the road and 1 at the suburb's edge."""
        if self.line.length == 0:
            return self.line.distance(point) / self.reach
        return self.line.distance(point) / max(float(self.width(self.line.project(point))), 1.0)

    def land(self) -> BaseGeometry:
        if self.line.length == 0:
            return self.line.buffer(self.reach)
        along = np.arange(0, self.line.length + 1, 40.0)
        return shapely.union_all([self.line.interpolate(d).buffer(w) for d, w in zip(along, self.width(along).tolist(), strict=True) if w > 15])


def _spines(entry: dict) -> list[Spine]:
    """The roads a suburb grew along and the places it grew around."""
    return [Spine(place.line(road["points"]), road["width"]) for road in entry["roads"]] + \
        [Spine(shapely.Point(place.spot(cluster["at"])), cluster["radius"]) for cluster in entry.get("clusters", [])]


def land(entry: dict) -> BaseGeometry:
    """A quarter's land: its `area`, or for a suburb the ground along its roads, within its `area` if it has one."""
    if "roads" not in entry:
        return place.area(entry["area"])
    spread = rough(rough(shapely.union_all([spine.land() for spine in _spines(entry)]), 70, 420), 22, 150)
    return spread.intersection(place.area(entry["area"])) if "area" in entry else spread


def _quarters(entries: list[dict]) -> list[Quarter]:
    """The quarters with their own land, as city/quarters.py makes them. What two of them hold belongs to the first."""
    out, before = [], shapely.Polygon()
    for entry in entries:
        shape = land(entry)
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(Quarter(entry["name"], shape.difference(before), years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", LOT)))
        before = before.union(shape)
    return out
