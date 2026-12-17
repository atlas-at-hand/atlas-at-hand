"""The city of Moscow, from the hillforts by the river to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the rings of walls, the edge of the town through time, the fires, the Neglinnaya and
the villages are written by hand in content/moscow. Today's houses come from OpenStreetMap with their years from the map,
from rules or from satellites (modern.py), and the houses before them stand along today's streets (fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.moscow import bridges, churches, fabric, modern, trees, waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_moscow
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_moscow.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The Moskva valley", "until": 1147}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and many their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since 1975, or from rules for its "
    "floors and its part of the town. Houses before today's stand along today's streets from the year that the town reached a place, which is "
    "drawn by hand for ten dates, with gaps for yards. Large blocks of today are crossed by made-up lanes, so that houses stand inside them "
    "too. Sheds, stables and wings stand in rows in the yards, more of them in the crowded middle, and the rest of each yard is a garden with "
    "trees. The great fires end the houses in their areas. Inside the Kremlin, before the 14th century and in the villages they are "
    "laid out by rule. The Kremlin's walls follow today's, the outer rings follow today's ring roads, and the Neglinnaya and its ponds are drawn "
    "by hand from general knowledge of published maps."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas of the fires. "
    "Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "Streets and lanes that are gone are missing or made up, and so are the outbuildings and gardens behind the houses. The lines of the outer walls follow today's ring roads and can be wrong by tens of "
    "metres where the walls did not. Where the earlier walls of the Kremlin stood, inside today's, is estimated. "
    "Lesser churches have their true place and size, but an estimated year and look, and keep their domes in the Soviet years, when many lost them. "
    "The ground is today's, estimated from a model of roofs and treetops, and the old town lay some metres lower in places."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def moscow(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MOSCOW):
        return [_moscow(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    return waters.level(surface, terrain.bare(surface, water), water)


def _walls(geography: dict, features: list[Feature]) -> None:
    """Walls that follow today's ring roads take their line from the streets of those names, and those around an area of the map from its edge."""
    lines: dict[str, list] = {}
    areas: dict[str, BaseGeometry] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(place.plane(f.shape))
        elif f.shape.geom_type.endswith("Polygon"):
            areas[f.id] = f.shape
    for entry in geography["walls"]:
        if "outline" in entry:
            # A wall drawn on the map as a strip, or a monastery whose grounds end at its wall.
            entry["lines"] = [_circuit(place.plane(areas[name]), entry["width"]) for name in entry["outline"]]
        if "names" not in entry:
            continue
        if missing := [name for name in entry["names"] if name not in lines]:
            raise ValueError(f"OpenStreetMap has no street {', '.join(missing)}")
        found = shapely.union_all([s for name in entry["names"] for s in lines[name] if s.distance(shapely.Point(0, 0)) < entry["within"]])
        entry["lines"] = ring(found, place.spot(entry["around"]))


def _circuit(area: BaseGeometry, width: float) -> shapely.LineString:
    """The middle of a wall around an area. Where the map draws the wall itself in pieces between its towers, the area is what they enclose."""
    largest = shapely.Polygon(max(shapely.get_parts(area), key=lambda p: p.area).exterior)
    hull = shapely.concave_hull(area, ratio=0.3).union(area)
    inside = largest if largest.area > hull.area / 2 else hull
    inner = max(shapely.get_parts(inside.buffer(-width / 2, join_style="mitre")), key=lambda p: p.area)
    return shapely.LineString(inner.exterior.coords).simplify(2)


def ring(streets: BaseGeometry, middle: tuple[float, float], step: float = 1.0) -> list[shapely.LineString]:
    """The line between the two carriageways of a ring road, by rays from its middle. Where no street crosses a ray, the line breaks."""
    pieces, piece = [], []
    for a in np.radians(np.arange(0, 360 + step, step)):
        ray = shapely.LineString([middle, (middle[0] + np.sin(a) * 9000, middle[1] + np.cos(a) * 9000)])
        hits = np.hypot(*(shapely.get_coordinates(ray.intersection(streets)) - middle).T)
        if not len(hits):
            pieces.append(piece)
            piece = []
            continue
        # The nearer carriageway, and the other one if it lies within a boulevard's width.
        near = hits[hits < hits.min() + 120]
        d = (near.min() + near.max()) / 2
        piece.append((middle[0] + np.sin(a) * d, middle[1] + np.cos(a) * d))
    pieces.append(piece)
    return [shapely.LineString(p).simplify(6) for p in pieces if len(p) > 2 and shapely.LineString(p).length > 150]


def _moscow(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_moscow.SOURCE_ID, osm_moscow.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    lakes, green, fields = city.land(features)
    river, water = waters.today(features, lakes)
    ages = waters.waters(geography, water, waters.dug(geography, features))
    dry = waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)

    heights = _heights(data_dir, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, river)
    lines += bridges.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = churches.minor(rows, heights, old, sites)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"] if "points" in s)])
    cut = new_streets(geography["opened"], features)
    # Parks laid out on the ground of a quarter that was cleared, such as Zaryadye, were houses before.
    late = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["from"]) > 1900])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000]).difference(late)
    old_houses, yards = fabric.lined(features, geography, closed, open_, dry)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    early = fabric.early(geography, closed, dry)
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1851, old_from=1880, motorways_from=1962, water=water.buffer(-3), tolerance=2.0)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets([s for s in geography["streets"] if "points" in s], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Moscow", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": moscow}
