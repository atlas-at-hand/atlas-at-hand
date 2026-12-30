"""San Francisco, from the shellmounds and villages of the Yelamu to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the outlines of the young city, its fires, its clearances, the made land, the villages and
the camps are written by hand in content/san_francisco. The bay's shores of 1852 to 1979 are the government's surveys,
put together by the same code as Miami's (miami/waters.py). Today's buildings are the city's own outlines with the years
of the assessor's roll, and OpenStreetMap's across the bay (modern.py). The houses before them stand along today's
streets, and a new set of them after every fire (fabric.py). The freeways have their years in roads.py, and the oaks of
the valleys and the planted parks are in trees.py. The ground is USGS 3DEP's bare ground.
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
from atlas.derivations.city.shores import Waters
from atlas.derivations.los_angeles import fabric as grid
from atlas.derivations.los_angeles.roads import freeways
from atlas.derivations.mexico_city.tiles import write_tiles
from atlas.derivations.miami import waters
from atlas.derivations.miami.roads import on_land
from atlas.derivations.moscow import waters as rivers
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.san_francisco import fabric, modern, roads, trees
from atlas.derivations.new_york.modern import House
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, noaa_shorelines_san_francisco, osm_norcal, sf_buildings, usgs_3dep_san_francisco
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_norcal.SOURCE_ID, sf_buildings.SOURCE_ID, noaa_shorelines_san_francisco.SOURCE_ID, usgs_3dep_san_francisco.SOURCE_ID,
          ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Land of the Yelamu", "until": 1776}, {"name": "Yerba Buena", "until": 1847}]
# Piers narrower than this many metres are landing stages, and stay water.
PIER = 12.0
# The last year for which the outlines of the city's growth are drawn by hand.
DRAWN = 1884
# The piers of the old port are paved from this year, an estimate for all of them.
PIERS = 1895
# Metres from the water to the first houses along the port.
QUAY = 90.0
# Water on ground higher than this many metres is a lake at its own height.
SEA_BELOW = 14.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, those that stand mostly on their outlines in OpenStreetMap. "
    "San Francisco's buildings have their outlines and heights from the city's map of 2010 and their years from the assessor's roll; what was built "
    "since, and the towns around the bay, come from OpenStreetMap, with years from the map, from satellites or from the outlines of each town's "
    "growth. The shores of 1852, 1853, 1857, 1882, 1943 and 1979 are the surveys of the U.S. Coast Survey, its successors and NOAA; the shores "
    "between and before them are these surveys without the land that was made later. The city reached each street block in the year that hand-drawn "
    "outlines give until 1884, and after that in the year of the oldest of today's buildings in it. Houses before today's stand along the edges of "
    "the blocks from that year until a fire, a clearance, a freeway or today's building takes their ground. The fires of 1850, 1851 and 1906 "
    "end every house inside their outlines. Villages, camps and farms are laid out by rule. The ground is USGS 3DEP's bare ground."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up block, not of that house: its size, look and years are estimates. Many years on the assessor's "
    "roll are estimates too, and 1900 stands for any old house whose papers burned in 1906; such houses get a year by chance between the city's "
    "arrival and 1908. The outlines of the fires before 1906 and of the city's growth are drawn from accounts and survey sheets, and can be a "
    "block off. The places, sizes and names of the Yelamu's villages come from the mission's registers and are rough. The ground is today's: "
    "the dunes and hills levelled in the 19th century, the slopes of Rincon Hill and Telegraph Hill cut away for quarries and streets, and the bed of "
    "the filled cove are not in it. The years in which clearances and freeways took their ground are rounded."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings and their years: City and County of San Francisco, DataSF (PDDL); shorelines: NOAA, National "
    "Geodetic Survey (public domain); ground: U.S. Geological Survey, 3D Elevation Program (public domain); GHS-BUILT-S and GHS-BUILT-H R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def san_francisco(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SAN_FRANCISCO):
        return [_san_francisco(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """The city's part of the one tile of 3DEP."""
    file = city.lock(usgs_3dep_san_francisco.SOURCE_ID).get(usgs_3dep_san_francisco.DOWNLOADS[0].name)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    margin = city.MARGIN
    with rasterio.open(raw_path(data_dir, file.sha256)) as tile:
        window = from_bounds(lon[0] - margin, lat[0] - margin, lon[1] + margin, lat[1] + margin, tile.transform).round_offsets().round_lengths()
        data = tile.read(1, window=window).astype(float)
        data[data == tile.nodata] = np.nan
        transform = tile.window_transform(window)
    data[np.isnan(data)] = 0.0
    return ground.heights([ground.Raster(data, transform, usgs_3dep_san_francisco.CRS, usgs_3dep_san_francisco.STEP)])


def _san_francisco(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    clock = time.monotonic()

    def lap(what: str) -> None:
        print(f"{time.monotonic() - clock:5.0f} s  {what}", flush=True)
    features = city.osm(data_dir, osm_norcal.SOURCE_ID, osm_norcal.FILE)
    rows = list(sf_buildings.read(city.lock(sf_buildings.SOURCE_ID), data_dir))
    geography, entries = place.content("geography"), place.content("landmarks")
    lap("sources")
    heights = _heights(data_dir)
    lakes, green, fields = city.land(features)
    whole, ponds = water(features, lakes, heights)
    surveys = waters.surveyed(place.content("surveys"))
    for when, area in geography["trusted"].items():
        surveys[when] = tuple(shape.intersection(place.area(area)) for shape in surveys[when])
    ages = without_piers(waters.ages(geography, surveys, whole, ponds), piers(features))
    dry = Dry(ages)
    folder.mkdir(parents=True, exist_ok=True)
    ground.write_land(folder / "land.webp", [ages.today], [s for s, _ in green], fields)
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
    wharves = [piece for b in geography["bridges"] for piece in roads.wharf(b, ages)]
    lines = landmarks.lines({**geography, "bridges": wharves}, features, heights, whole)
    lap("ground and landmarks")

    growth = Growth(geography["growth"], np.random.default_rng(1847), before=8)
    fires = fabric.fires(geography)
    houses = modern.houses(rows, features, data_dir, growth, zones["city"], fires[-1][1], ages.today)
    middles = np.array([[h.x, h.y] for h in houses])
    known = np.array([h.start for h in houses])
    # Nor on the quay of the old port.
    quay = ages.today.buffer(QUAY).intersection(place.area(geography["quay"]))
    open_ = shapely.union_all([s for s, _ in green if s.area > 12_000] + [place.area(a) for a in geography["open"]] + [quay])
    blocks = grid.blocks(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), ages.today.buffer(4))
    # Today's houses around the old town are younger than the fire of 1906, so there the drawn outlines say when a block began.
    drawn = shapely.union_all([place.area(a) for step in geography["growth"] if step["year"] <= DRAWN for a in step["areas"]])
    reached = grid.block_years(blocks, middles, known, growth, prep(drawn))
    houses = beside(houses, taken)
    standing = landmarks.cleared(modern.buildings(houses, zones, dry), [*taken, *squares])
    lap("today's buildings")

    ways, taken_by_roads = freeways(features, roads.year)
    ways = [w for way in ways for w in roads.off_water(way, whole)]
    cleared = [*((place.area(c["area"]), place.year(c["from"]), place.year(c["to"])) for c in geography["cleared"]), *taken_by_roads]
    old = fabric.before(blocks, reached, standing, zones, cleared, open_, fires, np.array(geography["filled_lots"], float))
    old = landmarks.cleared(fabric.dry(old, dry), [*taken, *squares], shortest=1)
    lap("older houses")
    villages = fabric.villages(geography["villages"], ages.before(1849).buffer(6))
    farms = fabric.farms(geography["farms"], ages.before(1849).union(ages.today))
    before = landmarks.replaced(landmarks.cleared([*villages, *farms], taken, shortest=1), [*old, *standing], shortest=1)
    built = [*standing, *old, *before]
    ground.write_cover(folder / "cover.webp", built, [*squares, *paved(geography, features, ages)])
    lap("cover")

    starts = np.array([b.start for b in standing])
    near = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    surface = [f for f in features if f.tags.get("highway") not in ("motorway", "motorway_link")]
    streets = today.ways(surface, zones["core"], near, starts, rail_from=1869, old_from=1850, motorways_from=1937, water=whole.buffer(-3), tolerance=2.5, earliest=1860)
    streets = on_land(streets, ages, first=1840)
    planted = trees.plant(green, geography, ages, built + city.taken_land(taken), blocks, reached, heights)
    lap("streets and trees")
    tiles = write_tiles(folder / "tiles", built, planted, heights)
    lap("tiles")

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "shores": earlier.result(), "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], whole), *(_metres(w) for w in [*streets, *ways])],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="San Francisco", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(built):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


def water(features: list, lakes: list, heights: ground.Ground) -> tuple[shapely.Geometry, list]:
    """The bay and the ocean with the creeks, without the piers that buildings stand on, and the lakes."""
    river, _ = rivers.today(features, lakes)
    wide = shapely.union_all(piers(features)).buffer(-PIER / 2).buffer(PIER / 2)
    # Thinned first, and with coarse corners, because buffering the bay's 50,000 points takes minutes.
    whole = shapely.union_all([shores.sea(features, lakes, heights), river]).simplify(1).buffer(2, quad_segs=2).buffer(-2, quad_segs=2).difference(wide)
    near = prep(whole.buffer(3))
    joined = [p for p in lakes if near.intersects(p)]
    return shapely.union_all([whole, *joined]), [p for p in lakes if p.area > rivers.SMALLEST and not near.intersects(p)]


def beside(houses: list[House], taken: list[tuple]) -> list[House]:
    """The houses without the outlines of landmarks that stand today, which would show before their landmark was built."""
    marks = np.array([shape for shape, _, until in taken if until >= place.NOW], dtype=object)
    shapes = np.array([h.shape for h in houses], dtype=object)
    house, mark = shapely.STRtree(marks).query(shapes, predicate="intersects")
    covered = np.bincount(house, shapely.area(shapely.intersection(shapes[house], marks[mark])), minlength=len(houses)) / shapely.area(shapes)
    return [h for h, share in zip(houses, covered.tolist(), strict=True) if share < 0.5]


def paved(geography: dict, features: list, ages: Waters) -> list[tuple]:
    """Yards, quays, fairs and piers where no grass grew, with their years. Houses may stand on them."""
    # The survey of 1943 has the piers of the old port, many of which are gone.
    docks = [*piers(features), *place.polygons(ages.today.difference(ages.before(1940))), ages.today.buffer(QUAY).intersection(place.area(geography["quay"]))]
    return [*((place.area(p["area"]), place.year(p["from"]), place.NOW) for p in geography["paved"]), *((p, PIERS, place.NOW) for p in docks if p.area > 400)]


def piers(features: list) -> list[shapely.Geometry]:
    shapes = [place.plane(f.shape) for f in features if f.tags.get("man_made") == "pier" and f.shape.geom_type.endswith("Polygon")]
    return [p for p in shapes if p.is_valid]


def without_piers(ages: Waters, found: list[shapely.Geometry]) -> Waters:
    """The ages without today's piers in the water before the port had them. An old survey does not say so where a pier
    is narrower than the error between two surveys."""
    ground = shapely.union_all(found).buffer(6)
    return Waters(ages.today, [(until, shape.union(ground.intersection(shape.buffer(40))) if until <= 1900 else shape) for until, shape in ages.ages])


def _metres(way: dict) -> dict:
    """A road with its points to the metre, which keeps the index small."""
    return {**way, "points": [[round(x), round(y)] for x, y in way["points"]]}


STEPS = {"city": san_francisco}
