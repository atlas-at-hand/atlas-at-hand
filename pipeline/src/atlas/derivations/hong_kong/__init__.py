"""The city of Hong Kong, from the villages and salt pans of Kowloon Bay to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the quarters through time, the villages and the moored boats are written by hand in
content/hong_kong. The sea of each age is in harbour.py, and the bare ground in relief.py. The houses before ours are in
fabric.py, among them those that OpenHistoricalMap has from old plans, and today's in modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import rasterio.features
import shapely
import shapely.prepared
from affine import Affine
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import built, fields, ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hong_kong import fabric, harbour, modern, relief, trees
from atlas.derivations.lisbon import quays
from atlas.fetch import raw_path
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_hong_kong
from atlas.importers import ohm_hong_kong as ohm
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_hong_kong.SOURCE_ID, ohm.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Kwun Fu Cheung", "until": 1370}, {"name": "Kowloon", "until": 1841}]
# Processes that share the older quarters.
PARTS = 6
# Land won since the first praya ends in walls along the water.
PRAYA = 1865
# Woods have fewer square metres per tree than this, and a park of more square metres than this shows the ground between buildings.
WOODED, PARK = 300, 6000
# Fields lay on ground lower than so many metres that climbs less than so many metres in one, within so many metres of a village.
LOW, GENTLE, FIELDS = 42.0, 0.13, 420.0

# A taxiway that OpenHistoricalMap draws in loops over the bay.
BENT = "w202313684"

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids, most of them on their outlines in OpenStreetMap or OpenHistoricalMap. "
    "The sea of each age is today's with the pieces of land put back that were won from it. OpenHistoricalMap has nearly every piece, traced from old plans, "
    "with the last year in which it was water. Today's buildings are the outlines of Overture Maps, nearly all from OpenStreetMap, with tagged heights or the "
    "mean of their hectare as satellites measured it in 2018. About 1,500 have a year there, those of large housing estates take the estate's years, and the "
    "others a year by their height and their quarter. Of the houses before today's, about 3,500 are OpenHistoricalMap's, from plans of Victoria of about 1897, "
    "of Shau Kei Wan and Kowloon and from a survey of the Walled City. The others are laid out by rule as rows of tong lau between today's streets, huts, "
    "resettlement blocks, villas and villages, as many in each year as a quarter is thought to have had. The ground under the towers is filled in from the "
    "slopes, parks and old shores around them."
)
UNCERTAINTY = (
    "A single ordinary house before today's is evidence of a house there only where OpenHistoricalMap has one, and its last year is often a guess. The years "
    "and heights of most of today's buildings are estimates. The shore of 1841 agrees with the British survey of that year to some tens of metres, and each "
    "piece of won land came within a few years of its date. Before 1841 the shore is the same, though bays silted up. Villages lie where maps of the 19th "
    "century have them, but when most were founded, how large they were and where the fields lay are guesses, and so are the salt pans of the Song. How many "
    "huts and boats there were is a guess too. The ground is today's, estimated from a model of roofs, and can be wrong by ten metres on the slopes. Hills that "
    "were cut away are drawn as simple mounds."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); OpenHistoricalMap contributors (CC0); buildings Overture Maps Foundation (ODbL); heights produced using Copernicus "
    "WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights "
    "reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def hong_kong(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HONG_KONG):
        return [_hong_kong(record, data_dir, data_dir / "web" / release)]


def _hong_kong(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_hong_kong.SOURCE_ID, osm_hong_kong.FILE)
    historic = list(ohm.read(raw_path(data_dir, city.lock(ohm.SOURCE_ID).get(ohm.FILE).sha256)))
    geography, entries = place.content("geography"), place.content("landmarks")
    # Landmarks on an outline of OpenHistoricalMap name it with "ohm-" before its id.
    outlined = [*features, *(Feature(f"ohm-{f.id}", f.tags, f.shape) for f in historic)]
    taken_ids = {e["osm"] for e in entries if "osm" in e} | {shape["osm"] for e in entries for shape in e.get("also_osm", [])}
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, _ = city.land(features)
    shore = harbour.harbour(shores.sea(features, inland, surface), historic, inland, geography["sea"])
    water = shore.today
    rows = modern.outlines(data_dir, features, {i for i in taken_ids if not i.startswith("ohm-")})
    usual = built.heights(data_dir, *np.array([[r.middle.x, r.middle.y] for r in rows]).T)
    lakes, made = shapely.union_all([s for _, s in shore.lakes]), shapely.union_all([s for _, s in shore.fills])
    every_building = [(r.shape, modern.height(r, m)) for r, m in zip(rows, usual.tolist(), strict=True)]
    every_building += [(place.plane(f.shape), 60.0) for f in features if f.id in taken_ids and f.shape.geom_type.endswith("Polygon")]
    heights = relief.bare(surface, water, made, lakes, every_building, [s for s, dense in green if dense < WOODED], [s for s, _ in green if s.area > PARK],
                          relief.spots(geography["heights"], features))
    olds = _old_streets(geography["old_streets"], features)
    closed = shapely.union_all([water.buffer(3), *(line.buffer(width / 2 + 1, cap_style="flat") for _, width, line in olds)])
    SHARED.update(data_dir=data_dir, features=features, historic=historic, geography=geography, closed=closed, folder=folder, shore=shore, rows=rows,
                  taken={i.removeprefix("ohm-") for i in taken_ids if i.startswith("ohm-")})
    # Today's houses, the shores and the older quarters each take a while, so forked copies of this process make them beside the rest.
    # They read what they need from SHARED rather than having it sent.
    making = ProcessPoolExecutor(PARTS + 10, mp_context=multiprocessing.get_context("fork"))
    jobs = {job.__name__: making.submit(job) for job in (_today, _villages, _traced)}
    ages = [making.submit(_shores, first) for first in range(0, len(shore.years), 3)]
    quarters = [making.submit(_towns, part) for part in range(PARTS)]

    *_, floors = landmarks.landmarks(entries, outlined, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, outlined, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    quay_walls, quay_land = quays.along([(year, shape) for year, shape in shore.fills if year >= PRAYA], water, heights)
    lines += quay_walls
    squares = [(place.area(s["area"]).difference(water), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]

    standing = fabric.dry(landmarks.cleared(jobs["_today"].result(), [*taken, *strips]), shore)
    traced = fabric.dry(landmarks.cleared(jobs["_traced"].result(), [*taken, *strips]), shore)
    # A house by rule gives way to one that an old plan shows on its ground.
    known = [(b.shape, b.start, b.end) for b in traced]
    low = _level(heights)
    near = shapely.union_all([*(place.area(e["area"]).buffer(100) for e in geography["towns"]), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 60) for v in geography["villages"])])
    ruled = [*(b for job in quarters for b in job.result()), *jobs["_villages"].result(), *fabric.country(water, near, low)]
    ruled = fabric.dry(landmarks.cleared(ruled, [*taken, *squares, *strips, *known]), shore)
    moored = fabric.boats(geography, water)
    SHARED.clear()
    before = landmarks.replaced([*traced, *ruled], standing)
    houses = [*standing, *before]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *quay_land], later=1841, gaps=7)
    ponds = [p for p in inland if p.area > 2500 and p.distance(water) > 25]
    ground.write_land(folder / "land.webp", [water, *ponds], [s.difference(water) for s, _ in green], [])
    farmed = fields.write(folder, {"villages": [], "fields": _fields(geography, historic, heights, water)}, [])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    known_streets = {name for s in geography["old_streets"] for name in s["names"]}
    nowhere = shapely.prepared.prep(shapely.Polygon())
    roads = today.ways([f for f in features if f.tags.get("name:en") not in known_streets], nowhere, cKDTree(middles), starts, rail_from=1910, old_from=1841,
                       motorways_from=1972, water=water.buffer(-3), tolerance=1.6, earliest=1906)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 1)
    roads += [*_streets(olds, shore), *_airfield(historic, water, geography), *city.streets(geography["streets"], water)]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1960) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 8000]
    planted = trees.dry(trees.plant(green, avenues, geography, water, houses + city.taken_land(taken)), shore,
                        (geography["airport"]["years"][0], shapely.union_all([place.area(area) for area in geography["airport"]["areas"]])))
    tiles = write(folder / "tiles", [*houses, *moored], planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": 12, "shores": [entry for age in ages for entry in age.result()], "fields": farmed,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": roads,
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    making.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Hong Kong", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(traced):,} from old plans, {len(ruled):,} by rule, {len(moored):,} boats, {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    return modern.buildings(SHARED["rows"], SHARED["features"], SHARED["data_dir"], SHARED["geography"])


def _traced() -> list:
    return fabric.traced(SHARED["historic"], SHARED["taken"])


def _towns(part: int) -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed"], part, PARTS)


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed"], SHARED["features"])


def _shores(first: int) -> list[dict]:
    """One file of the earlier shores, as shores.write makes them, with three years in it."""
    shore = SHARED["shore"]
    years = shore.years[first:first + 3]
    name = f"shores-{first // 3}.webp"
    ground.write_shores(SHARED["folder"] / name, [shore.before(year) for year in years])
    return [{"until": year, "path": f"{SHARED['folder'].name}/{name}", "channel": i} for i, year in enumerate(years)]


def _old_streets(entries: list[dict], features: list[Feature]) -> list[tuple[int, float, shapely.LineString]]:
    """The first year, the width and the line of each old street, along today's street of its name."""
    named: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") in modern.STREETS and not f.tags.get("tunnel") and not f.tags.get("bridge"):
            named.setdefault(f.tags.get("name:en") or f.tags.get("name", ""), []).append(place.plane(f.shape))
    out = []
    for entry in entries:
        near = shapely.Point(place.spot(entry["near"])).buffer(entry["within"]) if "near" in entry else None
        for name in entry["names"]:
            if name not in named:
                raise ValueError(f"the map has no {name}")
            whole = shapely.line_merge(shapely.union_all(named[name]))
            whole = whole.intersection(near) if near is not None else whole
            out += [(entry["from"], entry["width"], piece) for piece in shapely.get_parts(whole) if piece.geom_type == "LineString" and piece.length > 12]
    return out


def _streets(olds: list, shore: harbour.Harbour) -> list[dict]:
    """The old streets, each part from when its ground was land."""
    out = []
    for year, width, line in olds:
        rest = line.difference(shore.today)
        parts = [(year, rest)]
        for won, shape in shore.fills:
            if won >= year and shape.intersects(rest):
                parts.append((won + 1, rest.intersection(shape)))
                parts[0] = (year, parts[0][1].difference(shape))
        out += [{"from": first, "to": place.NOW, "width": width, "surface": "asphalt", "points": np.round(np.array(piece.simplify(0.8).coords), 1).tolist()}
                for first, part in parts for piece in shapely.get_parts(part) if piece.geom_type == "LineString" and piece.length > 8]
    return out


def _airfield(historic: list[Feature], water: shapely.Geometry, geography: dict) -> list[dict]:
    """The runway and taxiways of Kai Tak."""
    out = []
    for f in historic:
        kind = f.tags.get("aeroway")
        if f.id == BENT or kind not in ("runway", "taxiway") or f.shape.geom_type != "LineString" or f.tags.get("runway") == "displaced_threshold":
            continue
        first, last = ohm.years(f)
        # Its runway lay there for some years after the last flight.
        last = max(last, geography["airport"]["years"][0]) if last and last >= 1998 else last
        for piece in shapely.get_parts(place.plane(f.shape).difference(water)):
            out.append({"from": first or 1963, "to": last or geography["airport"]["years"][0], "width": 61 if kind == "runway" else 23, "surface": "asphalt", "points": np.round(np.array(piece.coords), 1).tolist()})
    return out


def _level(heights: ground.Ground):
    """Whether a place lies on level ground, where farms could stand."""
    def level(x: float, y: float) -> bool:
        around = heights.at(np.array([x, x + 40, x - 40, x, x]), np.array([y, y, y, y + 40, y - 40]))
        return 2.0 < around[0] < LOW and float(np.ptp(around)) < 80 * GENTLE
    return level


def _fields(geography: dict, historic: list[Feature], heights: ground.Ground, water: shapely.Geometry) -> list[dict]:
    """The fields of each age: the level ground around each village while it stood, and the fields that old maps show around Kowloon."""
    grid = heights.all
    step = 2 * place.HALF / grid.shape[0]
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(grid, 1.5), step))
    level = ndimage.binary_opening((grid > 1.5) & (grid < LOW) & (slope < GENTLE), iterations=2)
    shapes = rasterio.features.shapes(level.astype(np.uint8), mask=level, transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF))
    open_land = shapely.union_all([shapely.geometry.shape(s).simplify(12) for s, _ in shapes]).difference(water)
    out = []

    def add(shape: shapely.Geometry, first: int, last: int) -> None:
        for part in place.polygons(shape):
            if part.area > 1500:
                lon, lat = place.to_globe(*np.array(part.exterior.coords).T)
                out.append({"area": np.column_stack([lat, lon]).tolist(), "from": first, "to": last})

    for village in geography["villages"]:
        standing = [place.year(year) for year, share in village["levels"] if share > 0]
        near = fields._wandering(shapely.Point(place.spot(village["at"])), FIELDS, village["name"])
        # The last rice fields went in the 1970s and 1980s.
        add(open_land.intersection(near), min(standing), min(max(standing), 1978))
    for f in historic:
        if f.tags.get("landuse") == "farmland" and f.shape.geom_type.endswith("Polygon"):
            add(place.plane(f.shape), 1750, ohm.years(f)[1] or 1925)
    return out


STEPS = {"city": hong_kong}
