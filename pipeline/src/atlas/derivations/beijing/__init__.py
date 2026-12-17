"""The city of Beijing, from the town of Ji in 1045 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/beijing. The lakes and moats are in waters.py, the houses before ours in fabric.py, and today's in modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.beijing import fabric, modern, trees, waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_beijing
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_beijing.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the towns before the Ming, whose ground can fall empty again, as the north of
# Dadu did. What was built later grew into today's city.
LATER = 1373
# The codes of the older cover start in 1060 BCE and have steps of 12 years.
OLD_YEARS = (-1060, 12)
# The names of the city through time, before its name of today.
NAMES = [
    {"name": "Ji", "until": 611}, {"name": "Youzhou", "until": 938}, {"name": "Yanjing", "until": 1153}, {"name": "Zhongdu", "until": 1267},
    {"name": "Dadu", "until": 1368}, {"name": "Beiping", "until": 1403}, {"name": "Beijing", "until": 1928}, {"name": "Beiping", "until": 1949},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with "
    "those that Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare as satellites "
    "measured it in 2018. Their years come from the precinct for the halls of the palace and the great temples, from hand-drawn outlines "
    "of the growing city before 1980, and from the growth of the built-up ground since 1975. A low house in the lanes of the old city "
    "stands since before 1949 in about three cases of ten. Earlier houses are laid out by rule between today's lanes, as many in each "
    "century as a quarter is thought to have had. More than 6 km from the middle, outlines under 90 square metres are left out, "
    "and under 150 beyond 9 km. The walls of the Ming follow today's moats and ring road."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. The walls of the Ming and the Qing are known to a few metres, and those of the Yuan from their ruins. The walls of "
    "Zhongdu can be wrong by a few hundred metres, those of Youzhou and the Liao by more, and where Ji lay is debated. How full the "
    "towns were is a guess. Villages lie where today's place names keep their names, along the nearest road or stream, and "
    "their number, size and shape are guesses too. The ground is today's, estimated from a model of roofs, and can be wrong by several metres: the hill of "
    "Jingshan and the island in Beihai show before they were piled up. The Yuan canals through the city and the lakes before the "
    "Ming are drawn roughly, from today's lakes."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def beijing(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BEIJING):
        return [_beijing(record, data_dir, data_dir / "web" / release)]


def _beijing(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_beijing.SOURCE_ID, osm_beijing.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    # No house ever stood in the old lakes and moats. Ponds dug since 1950 take the houses of their place in open_now.
    old_water = shapely.union_all([shape for until, shape in water.ages if until < 1950])
    closed = shapely.union_all([old_water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    # Today's houses and those before the Yuan take minutes each, so forked copies of this process make them beside the
    # rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed=closed, taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_ancient = making.submit(_today), making.submit(_ancient)
    # The pictures of the earlier waters take a minute, mostly outside Python, so a thread draws them.
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    wide = fabric.lanes(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), fabric.WIDE, 9)
    open_now = shapely.union_all([*(s for s, _ in green), wide, water.today])
    later = [*fabric.towns(geography, features, closed, open_now), *fabric.villages(geography, closed, features)]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["ancient"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    # The squares hold the old halls of the palace, which today's outlines draw.
    standing = landmarks.cleared(made_today.result(), [*taken, *strips])
    before = [*landmarks.replaced(made_ancient.result(), later), *later, *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves dust behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1897, old_from=1915, motorways_from=1990, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, every_water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Beijing", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["closed"])


STEPS = {"city": beijing}
