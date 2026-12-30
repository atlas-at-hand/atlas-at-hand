"""Barcelona, from the Laietani on Montjuïc and Roman Barcino to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores, the quarters and villages through time are written by hand in
content/barcelona. Today's buildings are OpenStreetMap's, with years from the city's counts for each census section (modern.py), the
ground is IGN's, the water in every age is in waters.py, and the houses before ours are in fabric.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from affine import Affine
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.barcelona import churches, fabric, modern, trees, waters
from atlas.derivations.city import ground, landmarks, lots, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.quarters import farms
from atlas.derivations.genoa import STREAM, _sea_level
from atlas.derivations.lisbon import quays
from atlas.derivations.madrid import fabric as madrid
from atlas.derivations.naples.fabric import dry, villages
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, ign_mdt_barcelona, open_data_bcn, osm_cataluna
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_cataluna.SOURCE_ID, open_data_bcn.SOURCE_ID, ign_mdt_barcelona.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Barcino", "until": 700}, {"name": "Barchinona", "until": 1150}]
# The houses of Barcino belong to the older city of the cover, whose codes have steps of 8 years from 600 BCE.
LATER, OLD_YEARS = 800, (-600, 8)
GAPS = 5
# Greens in the old town of fewer square metres are lawns of today's squares.
LAWN = 4_000

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings are OpenStreetMap's, most of them with the floors it counts. Few have a year there. In the city of Barcelona "
    "they take one from the city's count of buildings by decade in each of its 1,068 census sections, and around it from satellites and the drawn growth of the "
    "towns. Earlier houses inside the medieval walls are laid out by rule "
    "between today's lanes, as many in each age as a quarter is thought to have had, and end when a house of today or a street cut later takes their ground. "
    "The part of the Ribera under the Citadel, the huts of the Laietani, Baetulo, the shanty towns and the villages are laid out by rule with lanes of "
    "their own. Earlier shores are today's without the land that was won from the sea, drawn by hand. The ground is IGN's."
)
UNCERTAINTY = (
    "No single house before the 19th century is evidence of a house in that place, and how full each quarter was is an estimate. The number of today's houses "
    "from each decade is right for a census section of Barcelona, but which house has which year is drawn by chance, and the count puts all years before 1901 "
    "together. The medieval walls follow the streets that took their place "
    "and can be wrong by tens of metres, and by more under the Citadel. The shores before 1850, the lagoon of the Cagalell and the old plain of the Llobregat "
    "can be wrong by hundreds of metres. The villages' sizes and the years of the farms are guesses. The ground is today's: Montjuïc's quarries and "
    "the hills levelled for streets are not filled or raised again."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); years of the buildings: Ajuntament de Barcelona, Open Data BCN (CC BY 4.0), changed; ground: MDT05 CC BY 4.0 scne.es "
    "(Instituto Geográfico Nacional); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def barcelona(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BARCELONA):
        return [_barcelona(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """IGN's squares stitched into one grid, since squares that only touch leave a seam half a cell wide between them."""
    source = ign_mdt_barcelona
    lock = city.lock(source.SOURCE_ID)
    cells = round(source.SIDE / source.STEP)
    whole = np.full((cells * source.COUNT, cells * source.COUNT), np.nan)
    north = source.SOUTH + source.SIDE * source.COUNT
    for download in source.DOWNLOADS:
        grid, transform = source.read(raw_path(data_dir, lock.get(download.name).sha256))
        row, column = round((north - transform.f) / source.STEP), round((transform.c - source.WEST) / source.STEP)
        whole[row:row + grid.shape[0], column:column + grid.shape[1]] = grid
    return ground.heights([ground.Raster(whole, Affine(source.STEP, 0, source.WEST, 0, -source.STEP, north), source.CRS, source.STEP)])


def _barcelona(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_cataluna.SOURCE_ID, osm_cataluna.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    measured = _heights(data_dir)
    inland, green, fields = city.land(features)
    walled = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    sea = shores.sea(features, inland, measured)
    streams = [p for p in inland if p.area > STREAM and p.distance(sea) < 9_000 and p.length > 1_500]
    ponds = [p for p in inland if p.area > 4000 and p.distance(sea) > 30]
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(sea)) if part.area > 300]
    water = waters.waters(shapely.union_all([sea, *streams]), geography)
    first = water.before(water.years[0])
    heights = _sea_level(measured, sea)
    lawns = [s for s, _ in green if s.area >= LAWN or not walled.contains(s.centroid)]
    ground.write_land(folder / "land.webp", [sea, *ponds, *streams], lawns, fields)
    earlier = shores.write(folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, sea)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    # Upright quays where the land of the port since the 1860s meets the water. Beaches have none.
    port = [f for f in geography["fills"] if f.get("paved")]
    quay_walls, quay_land = quays.quays({"fills": port}, sea, heights)
    lines += quay_walls

    growth = lots.Growth(geography["later"], np.random.default_rng(1859))
    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, data_dir, growth)
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = churches.minor(today.outlines(features, {e["osm"] for e in entries if "osm" in e}), heights, walled, sites, lanes)
    taken += small_land
    standing = dry(landmarks.cleared(modern.buildings(found), [*taken, *squares]), water)
    cuts = madrid.opened(geography)
    cut = shapely.union_all([shape for _, shape in cuts])
    wet = sea.buffer(4)
    old = madrid.until(fabric.towns(geography, features, wet, cut), standing, cuts)
    gone = modern.terraced(madrid.before(found, growth, shapely.Polygon(), walled))
    lost = fabric.lost(geography, wet)
    grown = lots.outlines(geography["later"])
    spots = np.array([h.shape.centroid.coords[0] for h in found if h.start < 1925])
    around = villages(geography["villages"], spots, shapely.union_all([wet, walled]), house=fabric.village)
    country = farms(first, shapely.union_all([grown[2][1], *(place.area(q["area"]) for q in geography["lost"]),
                                                     *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.6) for v in geography["villages"])]), fabric.FARMS, seed=1000)
    earlier_houses = dry(landmarks.cleared([*old, *gone, *lost], [*taken, *squares, *strips]), water)
    before = landmarks.replaced(dry(landmarks.cleared([*around, *country], [*taken, *squares, *strips]), water), [*standing, *earlier_houses])
    houses = [*standing, *earlier_houses, *before]
    paved = [(place.area(f["area"]).difference(sea), place.year(f["year"]), place.NOW) for f in port]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *paved, *quay_land], later=LATER, old_years=OLD_YEARS, gaps=GAPS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(walled), cKDTree(middles), starts, rail_from=1848, old_from=1400, motorways_from=1970, water=sea.buffer(-3), tolerance=1.6, whole=True)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := water.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 1)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1865) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    avenues += [(place.line(s["points"]), place.year(s["from"]) + 5) for s in geography["streets"] if s["width"] >= 16 and place.year(s["to"]) == place.NOW]
    planted = trees.plant(green, avenues, geography, sea, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], sea), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Barcelona", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(earlier_houses):,} earlier in the town, {len(before):,} in villages and farms, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": barcelona}
