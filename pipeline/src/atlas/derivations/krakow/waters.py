"""The Vistula, its old arm and the town's moat through time.

Today's river, harbours and lakes are OpenStreetMap's. Until 1878 to 1880 an arm of the Vistula parted Kazimierz from
Stradom, where Dietla street runs now, and until the walls came down the Old Town had a moat fed from the Rudawa. The
arm is drawn by hand in content/krakow/geography.yaml, the moat runs outside the wall that has a `moat`, and the lakes
dug or flooded later are listed with their years. The lines follow old maps only roughly.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.landmarks import outside
from atlas.derivations.city.shores import Waters, without_specks
from atlas.derivations.moscow import waters as moscow
from atlas.importers.osm import Feature


def moats(geography: dict) -> BaseGeometry:
    """The moats outside the walls that have one, as wide as the wall says, a few metres beyond its foot."""
    out = []
    for wall in geography["walls"]:
        if "moat" in wall and "points" in wall:
            line = place.line(wall["points"])
            side = outside(line, line.centroid.coords[0])
            middle = line.offset_curve(side * -(wall["moat"] / 2 + wall["width"] / 2 + 4), join_style="round")
            out.append(middle.buffer(wall["moat"] / 2, cap_style="flat"))
    return shapely.union_all(out) if out else shapely.Polygon()


def waters(geography: dict, features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, Waters]:
    """The river of today, and the water of every age of the geography."""
    river, whole = moscow.today(features, inland)
    found = moscow.waters(geography, whole, moscow.dug(geography, features))
    moat = moats(geography)
    ages = []
    for age, (until, shape) in zip(geography["rivers"]["ages"], found.ages, strict=True):
        if age.get("moats"):
            shape = shapely.union_all([shape, moat])
        ages.append((until, shape if until == place.NOW else without_specks(shape.buffer(4).buffer(-8).buffer(4))))
    return river, Waters(found.today, ages)


def banks(geography: dict) -> list[BaseGeometry]:
    """The land that was water before the arm was filled, where no house stood."""
    return [moscow.course(points) for points in geography["rivers"]["channels"].values()]
