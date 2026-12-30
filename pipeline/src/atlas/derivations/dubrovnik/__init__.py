"""The city of Dubrovnik, or Ragusa, from the late antique fort on the rock to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores of each age and the quarters are written by hand in content/dubrovnik. The shallow water between the rock
and the slope is made as at Alexandria (alexandria/waters.py). relief.py makes the ground, fabric.py the houses of which nothing is left, modern.py today's
and those that stood on their lots before, and trees.py the trees.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria import waters
from atlas.derivations.antioch.fabric import heaps
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.dubrovnik import fabric, modern, relief, trees
from atlas.derivations.genoa.churches import minor
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_croatia
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_croatia.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Lausa", "until": 640}, {"name": "Ragusium", "until": 1189}, {"name": "Ragusa", "until": 1918}]
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later is the modern city.
LATER = 1880
OLD_YEARS = (290, 10)
# The streets inside the walls were paved from the 14th century on, and all of them by about 1440.
PAVED = 1390

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. The walls and towers lie where OpenStreetMap has them, and each stage of them "
    "follows the years in the books. The shallow water between the rock and the slope is drawn by hand after what historians wrote about it. Until the fire of 1296 all "
    "houses are laid out by rule. Since then they stand on today's lots, because the streets have kept the lines of the plan made after the statute of 1272 and after that "
    "fire. Blocks that OpenStreetMap draws whole are cut into lots. How many houses fell in 1520 and 1667, and how many roofs the shells of 1991 opened, follows the "
    "counts in the books, and which houses they were is chance. Outside the walls, today's outlines take their height from the mean of their hectare in 2018 and their year from "
    "the growth of the built-up ground since 1975, or from hand-drawn outlines of the older suburbs. Trees are laid out by chance."
)
UNCERTAINTY = (
    "How the rock and the shore lay before the 13th century is debated. The map shows a shallow cove from the east, open water in its mouth and marsh at its western end. "
    "Others see a channel that made the rock an island. Its outline and the years in which it was filled are estimates. The date of the first church under the "
    "cathedral is debated between the 5th and the 11th century, and that of the first fort between the 5th and the 9th. The line of the walls before the middle of the 13th "
    "century is a guess. No house before 1667 is evidence of one in that place, and the years of today's houses are estimates. The houses opened by the shells of 1991 are as many "
    "as UNESCO's survey counted as heavily damaged, on lots drawn by lot. The ground is today's at all dates, estimated from a model of the surface with the roofs "
    "taken off, and can be wrong by five metres inside the walls."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def dubrovnik(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.DUBROVNIK):
        return [_dubrovnik(record, data_dir, data_dir / "web" / release)]


def _dubrovnik(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_croatia.SOURCE_ID, osm_croatia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, surface)
    _, water = waters.today(features, inland, sea)
    changes = waters.Changes(water, geography["shores"])
    ages = changes.waters()
    wet = waters.Wet(ages)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]

    walled = place.area(geography["walled"])
    everything = [r.shape for r in today.outlines(features, set())]
    heights = waters.raised(relief.bare(surface, water, everything, walled, geography["relief"]), changes.sunk())
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors, margin=9)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 0.5), w["from"], w["to"]) for w in lines if w["kind"] == "wall" and w["width"] > 1.5]
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]

    drawn = {e["osm"] for e in entries if "osm" in e} | set(geography["left_out"])
    open_water = shapely.prepared.prep(water.buffer(-2))
    rows = [r for r in modern.outlines(features, drawn, walled) if not open_water.contains(r.middle)]
    ways = [place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2022])
    small, named, small_land = minor(rows, heights, walled, sites, shapely.STRtree(ways))
    taken += small_land
    present = modern.buildings([r for r in rows if r.name not in named], data_dir, geography, walled)
    standing = waters.on_land(landmarks.cleared(present, [*taken, *squares, *strips], shortest=1), wet)

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 0.6) for s in geography["streets"] if s["surface"] != "rail"])
    towns = fabric.towns(geography, wet, closed)
    built = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    made = landmarks.cleared([*towns, *fabric.villages(geography, wet, closed.union(built))], [*taken, *squares, *strips])
    before = landmarks.replaced(made, standing)
    houses = [*standing, *before]
    houses += waters.on_land(landmarks.cleared(heaps(houses, fabric.FALLS), [*taken, *squares, *strips], shortest=1), wet)
    # Courts, lanes and the ground around the churches inside the walls are stone, except where a garden is.
    gardens = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if g["to"] == "now"])
    lanes = [(part, PAVED, place.NOW) for part in place.polygons(walled.difference(gardens).difference(water))]
    # The quays of Gruž are stone and concrete, but hold houses, so they are no squares.
    lanes += [(place.area(q["area"]), place.year(q["from"]), place.year(q["to"])) for q in geography["quays"]]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *lanes], later=LATER, old_years=OLD_YEARS)
    earlier = waters.write(folder, ages, ([water], [s for s, _ in green], fields))

    last = [b for b in standing if b.end == place.NOW]
    middles, starts = np.array([b.shape.centroid.coords[0] for b in last]), np.array([b.start for b in last])
    roads = today.ways(features, shapely.prepared.prep(walled), cKDTree(middles), starts, rail_from=1901, old_from=1910, motorways_from=2008,
                       water=water.buffer(-3), tolerance=1.2, earliest=1900)
    for road in roads:
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if dry := wet.since(middle.x, middle.y):
            road["from"] = max(road["from"], dry + 2)
    away = shapely.union_all([built.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 60) for v in geography["villages"])])
    planted = trees.plant(green, geography, ages, away, houses + city.taken_land(taken), present, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], every=20), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Dubrovnik", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(last):,} houses of today, {len(houses) - len(last):,} before them, {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": dubrovnik}
