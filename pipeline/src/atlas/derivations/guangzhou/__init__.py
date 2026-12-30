"""The city of Guangzhou, from the years before Panyu was founded in 214 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the banks of the river, the walls and the quarters through time are written by hand in
content/guangzhou. The Pearl River of each age is in river.py, the houses before ours in fabric.py, today's in modern.py
and the trees in trees.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
import rasterio.features
import shapely
import shapely.geometry
import shapely.prepared
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.beijing.fabric import WIDE, lanes
from atlas.derivations.cairo.river import moved
from atlas.derivations.city import built, ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.guangzhou import fabric, modern, river, trees
from atlas.derivations.hanoi.fabric import settled
from atlas.derivations.seoul import waters
from atlas.derivations.xian import gaps
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_guangdong
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_guangdong.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the towns before the walls of the Ming, on ground that could fall empty again.
LATER = 1380
# The codes of the older cover start in 370 BCE and have steps of 7 years, to reach 1380 in one byte.
OLD_YEARS = (LATER - 7 * 250, 7)
# The tide reaches the city, and the river lies about this high. The city stands on its old bed, so where the river was
# wider, ground lower than `BANKS` metres is drawn at the river's height while it was water.
TIDE, BANKS = 1.0, 11.0
# The names of the city through time, before its name of today.
NAMES = [{"name": "Panyu", "until": 226}, {"name": "Guangzhou", "until": 917}, {"name": "Xingwang", "until": 971}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. The banks of the Pearl River in eleven years between 214 BCE and 1900 are drawn by hand from the "
    "streets and widths that the Guangzhou Daily gave for them in 2022, and between those years the river narrows evenly. The walls of the "
    "Ming follow the streets that replaced them. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those "
    "that Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare as satellites measured it in "
    "2018. Their years come from the precinct for temples and old halls, from hand-drawn outlines of the growing city before 1980, and from "
    "the growth of the built-up ground since 1975. Where satellites see more built ground than the outlines hold, houses are laid out by "
    "rule. Earlier houses are laid out by rule too, as many in each century as a quarter is thought to have had, along today's lanes, which "
    "in the old quarters mostly follow the old ones. The arcades of the 1920s and 1930s stand along the streets that were rebuilt with them, "
    "and the boats of the river people lie along the banks of each age."
)
UNCERTAINTY = (
    "No single ordinary house or boat before 1950 is evidence of a house or boat in that place, and the years and heights of most houses "
    "since then are estimates. Accounts of the river's old banks differ: for the Tang one gives 1,400 metres at the old city and another 650 "
    "to 700. The wider river is drawn. Its banks away from the old city, its islands and its lost creeks are guesses that can be wrong by "
    "hundreds of metres. The walls of the Ming are known to some tens of metres. The three cities of the Song are drawn from texts that name "
    "today's streets. Where the walls of Nanyue's Panyu and of the towns before the Song ran is debated. How full the quarters were is a guess, "
    "and so is how much burned in each fire and war. Villages lie where today's place names keep their names, along the nearest road or stream, "
    "and their number, size and shape are guesses too. The ground is today's, estimated from a model of roofs and treetops, and can be wrong "
    "by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def guangzhou(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.GUANGZHOU):
        return [_guangzhou(record, data_dir, data_dir / "web" / release)]


def _guangzhou(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_guangdong.SOURCE_ID, osm_guangdong.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["waters"]["entries"] += river.ages(geography)
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    wide = lanes(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), WIDE, 9)
    # Forked copies of this process make the houses beside the rest. They fork before any thread starts, and read what they
    # need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, streets=streets, water=water,
                  open_now=shapely.union_all([*(s for s, _ in green), wide, water.today]), taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(5, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("towns", _towns), ("villages", _villages), ("arcades", _arcades), ("boats", _boats))}
    earlier = shores.pictures(folder, water)
    drawing = ProcessPoolExecutor(len(earlier), mp_context=multiprocessing.get_context("fork"))
    drawn = [drawing.submit(ground.write_shores, path, waters_) for path, waters_, _ in earlier]

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    older = [*jobs["towns"].result(), *jobs["villages"].result(), *fabric.country(water.today, near)]
    # The rows with arcades took the place of older houses, and today's houses that of both.
    rows = jobs["arcades"].result()
    before = [*landmarks.replaced(older, rows), *rows]
    # The city stands on land that the river left, so each house keeps clear of the water of its own years.
    before = dry(landmarks.cleared(before, [*taken, *squares, *strips]), water)
    before = settled(landmarks.replaced(before, standing), standing, np.random.default_rng(1955))
    boats = jobs["boats"].result()
    making.shutdown()
    SHARED.clear()
    houses = [*standing, *before, *boats]
    # A palace leaves bare ground behind, not grass, until the fields and trees take it.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    bare = [(place.area(b["area"]), place.year(b["from"]), place.NOW) for b in geography["bare"]]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces, *bare, *_paving(data_dir)], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1903, old_from=1921, motorways_from=1987, water=water.today.buffer(-3), tolerance=2.5)
    # To the metre, which is finer than the roads are drawn (`tolerance`), to keep the index small.
    for road in roads:
        road["points"] = np.round(road["points"]).astype(int).tolist()
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1930) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "tide": TIDE, "tide_below": BANKS, "lowland": True,
        "shores": [entry for _, _, entries_ in earlier for entry in entries_],
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    for picture in drawn:
        picture.result()
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Guangzhou", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(boats):,} boats), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _paving(data_dir: Path) -> list[tuple[shapely.Geometry, int, int]]:
    """The ground of the hectares that satellites saw built on, from the year they first did, with uneven edges instead of steps of 100 metres."""
    x, y = gaps.hectares()
    side = int(np.sqrt(len(x)))
    built_on = built.shares(data_dir, x, y).T.reshape(-1, side, side) >= gaps.PAVED
    size, west = 2 * place.HALF / ground.COVER_CELLS, -place.HALF
    at = west + size * (np.arange(ground.COVER_CELLS) + 0.5)
    spots = moved(np.column_stack([v.ravel() for v in np.meshgrid(at, at)]), 24, 190)
    where = ((spots - [x[0], y[0]]) / gaps.CELL).T[::-1]
    out = []
    for seen, year in zip(built_on, ghsl_built.EPOCHS, strict=True):
        shown = ndimage.map_coordinates(seen.astype(np.float32), where, order=1).reshape(len(at), -1) > 0.5
        shapes = rasterio.features.shapes(shown.astype(np.uint8), mask=shown, transform=rasterio.Affine(size, 0, west, 0, size, west))
        out.append((shapely.MultiPolygon([shapely.geometry.shape(s) for s, _ in shapes]), year - 4, place.NOW))
    return out


SHARED: dict = {}


def dry(houses: list, water: shores.Waters) -> list:
    """The houses clear of the water of every age. One on ground that the river left begins after that."""
    tree = shapely.STRtree([b.shape for b in houses])
    since = place.here().first
    for until, shape in [*water.ages, (place.NOW, water.today)]:
        for i in tree.query(shape.buffer(4), predicate="intersects").tolist():
            house = houses[i]
            if house.start <= until and house.end > since:
                house.start = until + 1
        since = until + 1
    return [b for b in houses if b.end - b.start >= 8]


def _today() -> list:
    return modern.buildings(SHARED["data_dir"], SHARED["features"], SHARED["taken"], SHARED["geography"], SHARED["open_now"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["streets"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["streets"], SHARED["features"])


def _arcades() -> list:
    return fabric.arcades(SHARED["geography"], SHARED["features"], shapely.Polygon())


def _boats() -> list:
    return fabric.boats(SHARED["geography"], SHARED["water"])


STEPS = {"city": guangzhou}
