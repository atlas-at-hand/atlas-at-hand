"""The Los Angeles River and the lakes of the city in every age.

Today's water is OpenStreetMap's: the river in its concrete channel, the reservoirs and the lakes of the parks. Before
the channel the river ran in its own bed, drawn in content/los_angeles/geography.yaml either along today's river line
or by hand as a course with a width at each point (moscow/waters.py), which changes with the floods that moved it. Each
lake of `dug` was made in its year.
"""

from __future__ import annotations

from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters, without_specks
from atlas.derivations.mexico_city.work import spread
from atlas.derivations.moscow.waters import course
from atlas.importers.osm import Feature


def dug(geography: dict, features: list[Feature]) -> list[tuple[int, BaseGeometry]]:
    """Waters of today that were dug or dammed later, each with the year it was first filled (as moscow/waters.py, but
    turning only the areas it needs into the plane)."""
    wanted = {name for entry in geography["dug"] for name in entry["osm"]}
    shapes = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - shapes.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    return [(place.year(entry["from"]), shapely.union_all([shapes[name] for name in entry["osm"]]).buffer(3)) for entry in geography["dug"]]


def courses(geography: dict, features: list[Feature]) -> list[tuple[int, int, BaseGeometry]]:
    """Each course of the river with its first and last year."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF).buffer(200)
    out = []
    for entry in geography["river"]:
        if "follow" in entry:
            lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
                     and f.tags.get("name") == entry["follow"]]
            line = shapely.line_merge(shapely.union_all(lines)).intersection(window).simplify(20)
            shape = line.buffer(entry["width"] / 2, quad_segs=4).buffer(10).buffer(-10)
        else:
            shape = course(entry["points"]).simplify(1.5)
        out.append((place.year(entry["from"]), place.year(entry["to"]), shape))
    return out


def waters(found: list[tuple[int, int, BaseGeometry]], whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    """Today's water, and all water until each year in which a course of the river or a lake came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ends = {last - 1 for _, last, _ in found if last < place.NOW} | {first - 1 for first, _, _ in found if first > place.here().first}
    ends |= {first - 1 for first, _ in later}
    years = sorted(ends)

    def age(n: int) -> BaseGeometry:
        until = years[n]
        gone = [shape for first, shape in later if first > until]
        wet = [shape for first, last, shape in found if first <= until < last]
        shape = shapely.union_all([whole.difference(shapely.union_all(gone)) if gone else whole, *wet])
        return without_specks(shape.intersection(window).buffer(2).buffer(-2))

    ages = [(until, age(n)) for n, until in enumerate(years)]
    ages.append((place.NOW, whole))
    return Waters(whole, ages)


def write(folder: Path, sea_: Waters) -> list[dict]:
    """The pictures of the earlier shores, three to a file, and their entries for the index, as city/shores.py writes
    them, but each file in a process of its own."""
    years = sea_.years
    groups = [years[first:first + 3] for first in range(0, len(years), 3)]
    spread(lambda n: ground.write_shores(folder / f"shores-{n}.webp", [sea_.before(year) for year in groups[n]]), len(groups))
    return [{"until": year, "path": f"{folder.name}/shores-{n}.webp", "channel": i} for n, group in enumerate(groups) for i, year in enumerate(group)]
