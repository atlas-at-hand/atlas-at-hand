"""The sea, the creeks, the canals and the moats of Bruges through time.

Today's outlines are OpenStreetMap's. content/bruges/geography.yaml holds the land won from the sea (`fills`) and the
waters that were dug and filled (`dug`), in the form that Amsterdam's derivation reads (amsterdam/waters.py). Two things
are Bruges' own:

- The canals of the old town, the reien, are 8 to 20 metres wide, less than two cells of the pictures of the water. They
  are drawn at least WIDE metres wide (`reien`), so that they read as water and do not break into dashes.
- Most canals follow an older and narrower water: the river before the ship canal, the moat before the ring canal. The
  shared code takes a later canal off the map before its year, so what lay on its course before is put back
  afterwards (`rivers`).
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.amsterdam import waters as amsterdam
from atlas.derivations.city import place, shores
from atlas.derivations.london import _along_names
from atlas.derivations.tokyo import waters as tokyo
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (270, 1050, 1127, 1134, 1180, 1250, 1300, 1420, 1550, 1622, 1665, 1753, 1788, 1814, 1838, 1856, 1897, 1905, 1952, 1985)
# The canals of the old town are drawn at least this many metres wide.
WIDE = 15.0
# Standing water of today smaller than this, in square metres, is left out before PONDS where it lies farther than TOWN
# metres from the Burg and is no moat that geography.yaml names: most was dug for sand, docks, cattle and gardens later.
POND, PONDS, TOWN = 400_000.0, 1850, 2000.0
BURG = (51.2085, 3.2268)


def _lines(features: list[Feature]) -> dict[str, list[BaseGeometry]]:
    lines: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if f.tags.get("waterway") in ("canal", "river", "stream") and f.shape.geom_type == "LineString" and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(place.plane(f.shape))
    return lines


def today(features: list[Feature], inland: list[BaseGeometry], geography: dict, heights) -> tuple[BaseGeometry, BaseGeometry]:
    """Today's water with the canals of the old town, and the ditches."""
    sea = shores.sea(features, inland, heights)
    water, narrow = amsterdam.today([p for p in (*shapely.get_parts(sea), *inland) if not p.is_empty])
    reien = [line.buffer(WIDE / 2) for line in amsterdam._named(_lines(features), {"canals": geography["reien"]})]
    # Joining the wide canals with the areas of the map leaves slivers at their banks.
    return shapely.union_all([water, *reien]).buffer(1).buffer(-1).simplify(0.4), narrow


def waters(features: list[Feature], geography: dict, water: BaseGeometry) -> shores.Waters:
    made = tokyo.waters(features, amsterdam.expanded(geography, features, water), water, AGES)
    olds = _rivers(features, geography["rivers"])
    moats = shapely.union_all([place.line(e["along"]).buffer(e["reach"]) for e in geography["dug"] if "along" in e and "moat" in e["name"]])
    ages = []
    for until, shape in made.ages:
        at = until - 1
        shape = _without_ponds(shape, moats) if until <= PONDS else shape
        ages.append((until, shapely.union_all([shape, *(old for start, end, old in olds if start <= at < end)])))
    return shores.Waters(water, ages)


def _without_ponds(shape: BaseGeometry, moats: BaseGeometry) -> BaseGeometry:
    burg = shapely.Point(place.spot(BURG))
    return shapely.MultiPolygon([p for p in place.polygons(shape) if p.area >= POND or p.distance(burg) < TOWN or p.intersects(moats)])


def _rivers(features: list[Feature], entries: list[dict]) -> list[tuple[int, int, BaseGeometry]]:
    """The older waters: `points`, `streets` or today's `canals` (`within` an area), each `width` metres wide. Where a
    creek widened towards the sea, `mouth` is its width at the first point."""
    lines, out = _lines(features), []
    for entry in entries:
        if "points" in entry:
            pieces = [place.line(entry["points"])]
        elif "streets" in entry:
            pieces = [place.line(e["points"]) for e in _along_names([{"names": entry["streets"]}], features)]
        else:
            pieces = amsterdam._named(lines, entry)
        shapes = [_tapered(p, entry["mouth"], entry["width"]) if "mouth" in entry else p.buffer(entry["width"] / 2) for p in pieces]
        out.append((place.year(entry["from"]), place.year(entry["to"]), shapely.union_all(shapes)))
    return out


def _tapered(line: shapely.LineString, first: float, last: float) -> BaseGeometry:
    """A creek along a winding line, `first` metres wide at its start and `last` at its end."""
    line = _winding(line)
    steps = max(8, int(line.length // 60))
    spots = [line.interpolate(i / steps, normalized=True) for i in range(steps + 1)]
    # Creeks narrow fast near the sea and slowly inland.
    discs = [p.buffer((last + (first - last) * (1 - i / steps) ** 2) / 2, 8) for i, p in enumerate(spots)]
    return shapely.union_all([shapely.convex_hull(shapely.union_all([a, b])) for a, b in zip(discs, discs[1:], strict=False)])


def _winding(line: shapely.LineString) -> shapely.LineString:
    """The same line with its corners rounded, as creeks have none."""
    points = shapely.get_coordinates(line)
    for _ in range(3):
        inner = []
        for p, q in zip(points, points[1:], strict=False):
            inner += [p * 0.75 + q * 0.25, p * 0.25 + q * 0.75]
        points = [points[0], *inner, points[-1]]
    return shapely.LineString(points)
