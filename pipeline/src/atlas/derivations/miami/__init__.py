"""Miami, from the village of the Tequesta to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the outlines of the first town, the years of the made islands, the canals, the villages
and the homesteads are written by hand in content/miami. The bay's shores of 1928, 1935, 1945 and 1973 are the
government's surveys (waters.py). Today's buildings are the county's, with the years of its property roll (modern.py).
The houses before them stand along today's streets from the year the city reached each block (fabric.py), the motorways
have their years in roads.py, and the woods, the mangroves and the marsh are in trees.py. The ground is USGS 3DEP's bare
ground.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.lots import Growth
from atlas.derivations.los_angeles import fabric as grid
from atlas.derivations.los_angeles.roads import freeways
from atlas.derivations.mexico_city.tiles import write_tiles
from atlas.derivations.miami import fabric, modern, roads, trees, waters
from atlas.derivations.moscow import waters as rivers
from atlas.derivations.moscow.waters import Dry
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, miami_dade_buildings, noaa_shorelines_miami, osm_florida, usgs_3dep_miami
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_florida.SOURCE_ID, miami_dade_buildings.SOURCE_ID, noaa_shorelines_miami.SOURCE_ID, usgs_3dep_miami.SOURCE_ID,
          ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Tequesta", "until": 1763}, {"name": "Biscayne Bay country", "until": 1836}, {"name": "Fort Dallas", "until": 1896}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, those that stand mostly on their outlines in OpenStreetMap. "
    "Today's buildings have their outlines, heights and years from Miami-Dade County's map of buildings and its property roll; "
    "blocks that the county draws as one are taken apart with OpenStreetMap's buildings. The shores of 1928, "
    "1935, 1945 and 1973 are the surveys of the U.S. Coast and Geodetic Survey and NOAA; the shores between and before them are these surveys "
    "without the islands, fills and canals that came later. The city reached each street block in the year that hand-drawn outlines of the first "
    "town give, or else in the year of the oldest of today's buildings in it. Houses before today's stand along the edges of the blocks from that "
    "year, where today's building came much later or none stands, until today's buildings, a clearance or a motorway take their ground. The "
    "Tequesta's villages, the homesteads and the pine woods, mangroves and marsh are laid out by rule. The ground is USGS 3DEP's bare ground."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up block, not of that house: its size, look and years are estimates. The roll's year is that of the "
    "main building on a parcel, which may be a rebuilding. Before 1928 the bay's shores are estimates, and the beach moved with every storm. The "
    "places and sizes of the Tequesta's houses are guesses. The ground is today's: the rapids of the river, the burial mounds and the marsh "
    "before its drainage are not in it. The years in which motorways and clearances took their ground are rounded."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings and their years: Miami-Dade County (public record); shorelines: NOAA, National Geodetic Survey "
    "(public domain); ground: U.S. Geological Survey, 3D Elevation Program (public domain); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, "
    "JRC, CC BY 4.0)"
)


def miami(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MIAMI):
        return [_miami(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """The city's part of the one tile of 3DEP. Its cells of about 10 metres give the finer ground in the middle its detail."""
    file = city.lock(usgs_3dep_miami.SOURCE_ID).get(usgs_3dep_miami.FILE)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    margin = city.MARGIN
    with rasterio.open(raw_path(data_dir, file.sha256)) as tile:
        window = from_bounds(lon[0] - margin, lat[0] - margin, lon[1] + margin, lat[1] + margin, tile.transform).round_offsets().round_lengths()
        data = tile.read(1, window=window).astype(float)
        data[data == tile.nodata] = np.nan
        transform = tile.window_transform(window)
    # The tile has no heights far out in the ocean.
    data[np.isnan(data)] = 0.0
    return ground.heights([ground.Raster(data, transform, usgs_3dep_miami.CRS, usgs_3dep_miami.STEP)])


def _miami(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    clock = time.monotonic()

    def lap(what: str) -> None:
        print(f"{time.monotonic() - clock:5.0f} s  {what}", flush=True)
    features = city.osm(data_dir, osm_florida.SOURCE_ID, osm_florida.FILE)
    rows = list(miami_dade_buildings.read(city.lock(miami_dade_buildings.SOURCE_ID), data_dir))
    geography, entries = place.content("geography"), place.content("landmarks")
    lap("sources")
    heights = _heights(data_dir)
    lakes, green, fields = city.land(features)
    whole, ponds = water(features, lakes, heights)
    ages = waters.ages(geography, waters.surveyed(place.content("surveys")), whole, ponds)
    dry = Dry(ages)
    all_water = ages.today
    folder.mkdir(parents=True, exist_ok=True)
    ground.write_land(folder / "land.webp", [all_water], [s for s, _ in green], fields)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    lap("shores")
    zones = {name: prep(place.area(points)) for name, points in geography["zones"].items()}

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, whole)
    lap("ground and landmarks")

    found = modern.sharpened(modern.outlines(rows, all_water.buffer(-3)), features)
    known = modern.years(found)
    middles = np.array([[o.middle.x, o.middle.y] for o in found])
    growth = Growth(geography["growth"], np.random.default_rng(1896), before=10)
    open_ = shapely.union_all([s for s, _ in green if s.area > 12_000] + [place.area(a) for a in geography["open"]])
    blocks = grid.blocks(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), all_water.buffer(4))
    reached = grid.block_years(blocks, middles, known, growth, zones["core"])
    own_block = np.zeros(len(found), int)
    house, block = shapely.STRtree(blocks).query(shapely.points(middles), predicate="within")
    own_block[house] = reached[block]
    standing = modern.buildings(found, known, own_block, data_dir, zones, dry)
    standing = landmarks.cleared(standing, [*taken, *squares])
    lap("today's buildings")

    ways, taken_by_roads = freeways(features, roads.year)
    cleared = [*((place.area(c["area"]), place.year(c["from"]), place.year(c["to"])) for c in geography["cleared"]), *taken_by_roads]
    old = grid.lined(blocks, reached, standing, zones, cleared, open_, seed=1896, looks=fabric.looks, filled=np.array(geography["filled_lots"], float))
    old = landmarks.cleared(fabric.on_land(old, dry), [*taken, *squares])
    lap("older houses")
    villages = fabric.villages(geography["villages"], ages.before(place.here().first).buffer(6))
    farms = fabric.farms(geography["farms"], ages.before(1896).union(all_water))
    before = landmarks.replaced(landmarks.cleared([*villages, *farms], taken), [*old, *standing])
    houses = [*standing, *old, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)
    lap("cover")

    starts = np.array([b.start for b in standing])
    built = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    surface = [f for f in features if f.tags.get("highway") not in ("motorway", "motorway_link")]
    streets = today.ways(surface, zones["core"], built, starts, rail_from=1896, old_from=1897, motorways_from=1961, water=whole.buffer(-3), tolerance=2.5, earliest=1900)
    streets = roads.on_land(streets, ages)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1912) + 8) for r in streets
               if r["surface"] == "asphalt" and np.hypot(*r["points"][len(r["points"]) // 2]) < 9000]
    planted = trees.plant(green, geography, ages, houses + city.taken_land(taken), blocks, reached, avenues, heights)
    lap("streets and trees")
    tiles = write_tiles(folder / "tiles", houses, planted, heights)
    lap("tiles")

    parts = {
        "names": NAMES, "sea": True, "shores": earlier.result(), "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], whole), *(_metres(w) for w in [*streets, *ways])],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Miami", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


def water(features: list, lakes: list, heights: ground.Ground) -> tuple[shapely.Geometry, list]:
    """The bay and the ocean with the river and the canals, and the lakes."""
    river, _ = rivers.today(features, lakes)
    whole = shapely.union_all([shores.sea(features, lakes, heights), river]).buffer(2).buffer(-2)
    near = prep(whole.buffer(3))
    joined = [p for p in lakes if near.intersects(p)]
    return shapely.union_all([whole, *joined]), [p for p in lakes if p.area > rivers.SMALLEST and not near.intersects(p)]


def _metres(way: dict) -> dict:
    """A road with its points to the metre, which keeps the index small."""
    return {**way, "points": [[round(x), round(y)] for x, y in way["points"]]}


STEPS = {"city": miami}
