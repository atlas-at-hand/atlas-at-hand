"""The city of Genoa, from the oppidum on Castello to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls and forts, the land won from the sea, the edge of the city through time, the quarters
that were torn down and the villages along the coast are written by hand in content/genoa. Today's houses come from
OpenStreetMap with years from Istat's census of 2011 and the houses before them on the same lots, some of them towers in the
12th and 13th centuries (modern.py). The oppidum, Roman Genua, the lost quarters and the villages are laid out by rule
(fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from rasterio.warp import transform
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.genoa import churches, fabric, modern, trees
from atlas.derivations.lisbon import quays
from atlas.derivations.rome import rasters
from atlas.derivations.rome.modern import Census
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, istat_2011, istat_2011_liguria, osm_nord_ovest, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_nord_ovest.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_liguria.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Genua", "until": 600}]
# Roads that run high over the ground, drawn as landmarks.
ELEVATED = ("Strada Aldo Moro", "Viadotto Genova San Giorgio", "Viadotto Genova-San Giorgio")
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5
# Water inland of more square metres than this is a river, and greens in the old town of fewer are lawns of today's squares.
STREAM, LAWN = 20_000, 4_000
# Land lies at least this far above the sea.
SHORE = 1.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Few have a year, so they share out over the periods in which Istat's census "
    "of 2011 counted the homes of their census section as built. Those the census puts before 1919 take a year between the time the city reached their "
    "place, drawn by hand, and 1918, and in the old town most of them one of the 13th to the 18th century. Houses before today's stand on today's lots "
    "from that time, with an estimated share of the lots built on in each century. Some of the 12th and 13th centuries are towers, which an edict cut "
    "to 20 metres in 1196. The oppidum, Roman Genua, the quarters torn down between 1890 and 1980 and the villages are laid out by rule. Earlier shores are "
    "today's without the land that was won from the sea, drawn by hand."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place, and the years of nearly all of today's houses are estimates: the census dates "
    "homes, not every building, and lumps all before 1919 together. The Roman town is known from few excavations, and its walls are not drawn because "
    "none are proved. The walls of the 9th and of the 14th century are placed to within tens of metres. The old shores can be wrong by a hundred metres or "
    "more. The ground is today's: the hills of San Benigno and Sant'Andrea, which were cut away, are not raised again."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def genoa(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.GENOA):
        return [_genoa(record, data_dir, data_dir / "web" / release)]


def _streets(entries: list[dict], shore: shores.Shores) -> list[dict]:
    """The streets of the content, without what lay in the sea when they were laid out."""
    seas = {made: shore.before(made).buffer(4) for made in [*shore.years, place.NOW]}
    out = []
    for made, sea in seas.items():
        before = max((y for y in shore.years if y < made), default=-place.NOW)
        out += city.streets([s for s in entries if before <= place.year(s["from"]) < made], sea)
    return out


def _heights(data_dir: Path) -> ground.Ground:
    """TINITALY's bare ground, with the sea, where it has no heights, at 0."""
    measured = ground.heights(rasters(data_dir, tinitaly.GENOA), gaps=True)
    return ground.Ground(*(np.nan_to_num(grid, nan=0.0) for grid in (measured.all, measured.inner)))


def _sea_level(heights: ground.Ground, water: shapely.Geometry) -> ground.Ground:
    """The water at 0 and the land just above it, as OpenStreetMap draws the coast."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, 0.0, np.maximum(grid, SHORE)))
    return ground.Ground(*grids)


def census(data_dir: Path) -> Census:
    """The census sections around the city, of every commune."""
    lock = city.lock(istat_2011_liguria.SOURCE_ID)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    east, north = transform("EPSG:4326", istat_2011.CRS, [lon[0] - 0.02, lon[1] + 0.02], [lat[0] - 0.02, lat[1] + 0.02])
    window = shapely.box(east[0], north[0], east[1], north[1])
    sections = istat_2011.read(raw_path(data_dir, lock.get(istat_2011.COUNTS).sha256), raw_path(data_dir, lock.get(istat_2011_liguria.BOUNDS).sha256),
                               None, istat_2011_liguria.REGION)
    return Census([s for s in sections if s.shape.intersects(window)])


def _genoa(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_nord_ovest.SOURCE_ID, osm_nord_ovest.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    measured = _heights(data_dir)
    inland, green, fields = city.land(features)
    old = place.area(geography["old"])
    water = shores.sea(features, inland, measured)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    shore = shores.shores(water, geography["fills"])
    streams = [p for p in inland if p.area > STREAM]
    first_sea = shore.before(shore.years[0])
    ponds = [p for p in inland if p.area > 4000 and p.distance(water) > 30]
    heights = _sea_level(measured, water)
    # The squares of the old town had no lawns until late, and one picture serves all ages.
    paved = shapely.union_all([area for e in geography["squares"] if old.contains((area := place.area(e["area"])).centroid)])
    lawns = [s.difference(paved) for s, _ in green if not (s.area < LAWN and old.contains(s.centroid))]
    ground.write_land(folder / "land.webp", [water, *ponds, *streams], lawns, fields)
    # The rivers were there at all times. The sea alone decides where houses and roads may be.
    earlier = shores.write(folder, shores.Shores(shapely.union_all([water, *streams]), shore.fills))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    walls = shapely.union_all([shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3) for w in lines if w["kind"] == "wall"])
    # Upright quays where land won from the sea since the 1860s meets the water.
    quay_walls, quay_land = quays.quays(geography, water, heights)
    lines += quay_walls

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, shore, census(data_dir)), [*taken, *squares])

    closed = shapely.union_all([walls, water.buffer(4)])
    early = fabric.early(geography, shapely.union_all([closed, first_sea.buffer(6)]))
    lost = fabric.lost(geography, closed)
    spots = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1919 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 2500])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1800 for a in g["areas"]])
    around = fabric.villages(geography["villages"], spots, shapely.union_all([first_sea.buffer(10), town]), house=fabric.village)
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(first_sea, near, fabric.FARMS)
    made = fabric.dry(landmarks.cleared([*early, *lost, *around, *countryside], [*taken, *squares]), shore)
    before = landmarks.replaced(made, standing)
    houses = [*standing, *before]
    port = [(place.area(f["area"]).difference(water), place.year(f["year"]), place.NOW) for f in geography["fills"] if f.get("paved")]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *port, *quay_land], gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    # Streets with a year of their own come from the content, and the viaducts are landmarks.
    known = {*ELEVATED, *(s["name"] for s in geography["streets"] if s.get("whole"))}
    roads = today.ways([f for f in features if f.tags.get("name") not in known], shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1853, old_from=1560, motorways_from=1960, water=water.buffer(-3), tolerance=1.6)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 1)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, water, shore, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*_streets(geography["streets"], shore), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Genoa", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today and on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": genoa}
