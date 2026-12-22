"""The city of Syracuse, from the village of Stentinello to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the land won from the sea, the canal of 1552, the quarters of the ancient city
and the villages around are written by hand in content/syracuse. Today's houses come from OpenStreetMap with years from
Istat's census of 2011, and on Ortygia others stand before them on the same lots since 733 BCE (modern.py). The ancient
quarters on the mainland and the villages are laid out by rule (fabric.py).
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
from atlas.derivations.lisbon import quays
from atlas.derivations.naples import churches
from atlas.derivations.naples.fabric import dry, villages
from atlas.derivations.rome import rasters
from atlas.derivations.rome.modern import Census
from atlas.derivations.syracuse import fabric, modern, trees
from atlas.derivations.syracuse.harbours import harbours
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, istat_2011, istat_2011_sicilia, osm_isole, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_isole.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_sicilia.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Syrakousai", "until": -211}, {"name": "Syracusae", "until": 878}]
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5
# The paved ground of the city since the sack of 878, and codes for the years before it that reach the first village.
LATER, OLD_YEARS = 879, (-5520, 26)
# Land lies at least this far above the sea.
SHORE = 0.8

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. The walls of Dionysius follow OpenStreetMap where it has their course. Today's buildings are OpenStreetMap's outlines. "
    "Few have a year, so they share out over the periods in which Istat's census of 2011 counted the homes of their census section as built. Those the "
    "census puts before 1919 take a year, on Ortygia mostly after the earthquake of 1693 and on the mainland after 1885. On Ortygia houses stand on "
    "today's lots since 733 BCE, with an estimated share of the lots built on in each century. The ancient quarters on the mainland, the villages before "
    "the Greeks and the villages around are laid out by rule. Earlier shores are today's without the land that was won from the sea, drawn by hand."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place, and the years of nearly all of today's houses are estimates: the census dates "
    "homes, not every building, and lumps all before 1919 together. How far Achradina, Neapolis and Tyche reached, how full they were and how their "
    "streets ran is known only in part, and so is the course of the walls near the harbours and along the sea. The works of the siege of 415 to 413 BCE "
    "are placed from the account of Thucydides and can be wrong by hundreds of metres. The old shores can be wrong by a hundred metres. The ground is "
    "today's at all times: the sea stood lower in antiquity, and the quarries are as deep as they are now."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def syracuse(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SYRACUSE):
        return [_syracuse(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """TINITALY's bare ground, with the sea, where it has no heights, at 0."""
    measured = ground.heights(rasters(data_dir, tinitaly.SYRACUSE), gaps=True)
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
    lock = city.lock(istat_2011_sicilia.SOURCE_ID)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    east, north = transform("EPSG:4326", istat_2011.CRS, [lon[0] - 0.02, lon[1] + 0.02], [lat[0] - 0.02, lat[1] + 0.02])
    window = shapely.box(east[0], north[0], east[1], north[1])
    sections = istat_2011.read(raw_path(data_dir, lock.get(istat_2011.COUNTS).sha256), raw_path(data_dir, lock.get(istat_2011_sicilia.BOUNDS).sha256),
                               None, istat_2011_sicilia.REGION)
    return Census([s for s in sections if s.shape.intersects(window)])


def quarries(features, geography: dict) -> shapely.Geometry:
    """The ground of the Greek quarries, which the map has as areas."""
    wanted = set(geography["quarries"])
    found = {f.id: place.plane(f.shape) for f in features if f.id in wanted}
    if missing := wanted - found.keys():
        raise ValueError(f"OpenStreetMap has no quarry {', '.join(sorted(missing))}")
    return shapely.union_all([shapely.Polygon(p.exterior) for shape in found.values() for p in place.polygons(shapely.make_valid(shape))])


def _syracuse(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_isole.SOURCE_ID, osm_isole.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    measured = _heights(data_dir)
    inland, green, fields = city.land(features)
    shore = harbours(shores.sea(features, inland, measured), geography)
    water = shore.today
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    first_sea = shore.before(shore.years[0])
    ponds = [p for p in inland if p.area > 1500 and p.distance(water) > 30]
    heights = _sea_level(measured, water)
    ground.write_land(folder / "land.webp", [water, *ponds], [s for s, _ in green], fields)
    earlier = shores.write(folder, shore)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if not s.get("grass")]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    walls = shapely.union_all([shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3) for w in lines if w["kind"] == "wall" and w["to"] - w["from"] > 5])
    # The works of the siege stood for a year or two, over the houses outside the walls.
    works = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall" and w["to"] - w["from"] <= 5]
    # Upright quays where land won from the sea since the 1860s meets the water.
    quay_walls, quay_land = quays.quays(geography, water, heights)
    lines += quay_walls

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, shore, census(data_dir)), [*taken, *squares])

    pits = quarries(features, geography)
    closed = shapely.union_all([walls, water.buffer(4), first_sea.buffer(6), pits])
    early = fabric.early(geography, closed)
    centres = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1919 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 3000])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    around = villages(geography["villages"], centres, shapely.union_all([first_sea.buffer(10), town]), seed=1693, house=fabric.village)
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(first_sea, near, fabric.FARMS)
    made = dry(landmarks.cleared([*early, *around, *countryside], [*taken, *squares, *works]), shore)
    before = landmarks.replaced(made, standing)
    houses = [*standing, *before]
    port = [(place.area(f["area"]).difference(water), place.year(f["year"]), place.NOW) for f in geography["fills"] if f.get("paved")]
    ground.write_cover(folder / "cover.webp", houses, [*paved, *port, *quay_land], later=LATER, old_years=OLD_YEARS, gaps=GAPS)

    last = [b for b in standing if b.end == place.NOW]
    middles, starts = np.array([b.shape.centroid.coords[0] for b in last]), np.array([b.start for b in last])
    roads = today.ways(modern.roads(features), shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1871, old_from=1888, motorways_from=1970, water=water.buffer(-3),
                       tolerance=1.6)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 2)
    rails = modern.railways(features, water.buffer(-3))
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 4500]
    planted = trees.plant(green, avenues, geography, water, shore, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier, "minor": small, "old_years": OLD_YEARS,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first_sea.buffer(4)), *roads, *rails],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Syracuse", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(last):,} houses of today, {len(standing) - len(last):,} before them on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": syracuse}
