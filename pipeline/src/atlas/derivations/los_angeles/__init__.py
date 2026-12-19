"""Los Angeles, from the Tongva villages on the river to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the river's courses, the lakes, the outlines of the pueblo and the town of the 19th
century, the clearances, the villages and the ranchos are written by hand in content/los_angeles. Today's buildings
come from OpenStreetMap with the years of the county assessor's roll (modern.py), the houses before them stand along
today's streets from the year the city reached each block (fabric.py), the freeways have their years in roads.py and
the river in river.py. The ground is USGS 3DEP's bare ground.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.merge import merge
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, today
from atlas.derivations.city.lots import Growth
from atlas.derivations.los_angeles import fabric, modern, river, roads, trees
from atlas.derivations.mexico_city.tiles import write_tiles
from atlas.derivations.moscow import waters as moscow_waters
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, osm_socal, usgs_3dep_los_angeles
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_socal.SOURCE_ID, usgs_3dep_los_angeles.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Yaanga", "until": 1781}, {"name": "El Pueblo de la Reina de los Ángeles", "until": 1850}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, most of those that stand on their outlines in OpenStreetMap. "
    "Today's buildings have their outlines, heights and years from OpenStreetMap, into which Los Angeles County's outlines and the years of its "
    "assessor's roll were imported. The city reached each street block in the year that hand-drawn outlines of the pueblo and the town of the "
    "19th century give, or else in the year of the oldest of today's buildings in it. Houses before today's stand along the edges of the blocks "
    "from that year, where today's building came much later or none stands, until today's buildings, a clearance or a freeway take their ground. "
    "The Tongva villages, the first pueblo and the ranch houses are laid out by rule. The river's courses before its concrete channel are drawn "
    "by hand from general knowledge of old maps. The ground is USGS 3DEP's bare ground."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up block, not of that house: its size, look and years are estimates. The assessor's year is "
    "that of the main building on a parcel, which may be a rebuilding. The years in which freeways and clearances took their ground are rounded. "
    "The places and sizes of the Tongva villages and of the first pueblo are guesses, and so are the river's courses before 1938, which floods "
    "moved again and again. The ground is today's: hills cut down for streets, such as Bunker Hill and Fort Moore Hill, stand as they are now."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL), with Los Angeles County's building outlines and assessor's years; ground: U.S. Geological Survey, "
    "3D Elevation Program (public domain); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def los_angeles(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LOS_ANGELES):
        return [_los_angeles(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """The two tiles of 3DEP as one raster. Its cells of about 10 metres give the finer ground in the middle its detail."""
    lock = city.lock(usgs_3dep_los_angeles.SOURCE_ID)
    tiles = [rasterio.open(raw_path(data_dir, lock.get(f"USGS_13_{t}.tif").sha256)) for t in usgs_3dep_los_angeles.TILES]
    try:
        lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
        margin = city.MARGIN
        data, transform = merge(tiles, bounds=(lon[0] - margin, lat[0] - margin, lon[1] + margin, lat[1] + margin), nodata=tiles[0].nodata)
        nodata = tiles[0].nodata
    finally:
        for tile in tiles:
            tile.close()
    grid = data[0].astype(float)
    grid[grid == nodata] = np.nan
    return ground.heights([ground.Raster(grid, transform, usgs_3dep_los_angeles.CRS, usgs_3dep_los_angeles.STEP)])


def _los_angeles(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    clock = time.monotonic()

    def lap(what: str) -> None:
        print(f"{time.monotonic() - clock:5.0f} s  {what}", flush=True)
    features = city.osm(data_dir, osm_socal.SOURCE_ID, osm_socal.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land(features)
    channel, whole = moscow_waters.today(features, lakes)
    later = river.dug(geography, features)
    courses = river.courses(geography, features)
    ages = river.waters(courses, whole, later)
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], fields)
    folder.mkdir(parents=True, exist_ok=True)
    earlier = river.write(folder, ages)
    lap("shores")
    zones = {name: place.area(points) for name, points in geography["zones"].items()}
    prepared = {name: prep(shape) for name, shape in zones.items()}

    heights = _heights(data_dir)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, channel)
    lap("ground and landmarks")

    # Today's buildings, the street blocks and the year the city reached each.
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    known = modern.years(rows)
    lap("outlines")
    middles = np.array([[r.middle.x, r.middle.y] for r in rows])
    growth = Growth(geography["growth"], np.random.default_rng(1850), before=20)
    open_ = shapely.union_all([s for s, _ in green if s.area > 12_000] + [place.area(a) for a in geography["open"]])
    lap("growth")
    found = fabric.blocks(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), whole.buffer(4))
    lap("blocks found")
    reached = fabric.block_years(found, middles, known, growth, prepared["core"])
    lap("blocks")
    own_block = np.zeros(len(rows), int)
    house, block = shapely.STRtree(found).query(shapely.points(middles), predicate="within")
    own_block[house] = reached[block]
    standing = modern.buildings(rows, known, own_block, data_dir, zones)
    standing = landmarks.cleared(standing, [*taken, *squares])
    lap("today's buildings")

    ways, freeway_land = roads.freeways(features)
    cleared = [*((place.area(c["area"]), place.year(c["from"]), place.year(c["to"])) for c in geography["cleared"]), *freeway_land]
    old = fabric.lined(found, reached, standing, prepared, cleared, open_)
    old = landmarks.cleared(old, [*taken, *squares])
    lap("older houses")
    first_water = ages.before(place.here().first)
    villages = fabric.villages(geography["villages"], first_water.buffer(10))
    pueblo = fabric.pueblo(geography["pueblo"], whole.buffer(10))
    ranchos = fabric.ranchos(geography["ranchos"])
    before = landmarks.cleared([*villages, *pueblo, *ranchos], taken)
    before = landmarks.replaced(before, [*old, *standing])
    houses = [*standing, *old, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)
    lap("cover")

    starts = np.array([b.start for b in standing])
    built = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    surface = [f for f in features if f.tags.get("highway") not in ("motorway", "motorway_link")]
    streets = today.ways(surface, prepared["plaza"], built, starts, rail_from=1876, old_from=1850, motorways_from=1960, water=channel.buffer(-3),
                         tolerance=2.5, earliest=1860)
    named = {a["name"]: place.year(a["from"]) for a in geography["palms"]}
    avenues = [(place.plane(f.shape), named[f.tags["name"]]) for f in features
               if f.shape.geom_type == "LineString" and f.tags.get("highway") and f.tags.get("name") in named]
    planted = trees.plant(green, geography, whole, houses + city.taken_land(taken), found, reached, avenues, courses)
    lap("streets and trees")
    tiles = write_tiles(folder / "tiles", houses, planted, heights)
    lap("tiles")

    parts = {
        "names": NAMES, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"]), *(_metres(w) for w in [*streets, *ways])],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Los Angeles", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _metres(way: dict) -> dict:
    """A road with its points to the metre, which keeps the index small."""
    return {**way, "points": [[round(x), round(y)] for x, y in way["points"]]}


STEPS = {"city": los_angeles}
