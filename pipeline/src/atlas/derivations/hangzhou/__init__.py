"""The city of Hangzhou, from the village of Kuahuqiao about 6000 BCE through Qiantang, the Wuyue capital and Lin'an
of the Southern Song to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/hangzhou. The houses before ours are in fabric.py and today's in modern.py, by Beijing's rules. The waters are
Seoul's (seoul/waters.py), with the lake's causeways and islands as water until they were made, and the trees Beijing's,
but with the woods on the hills standing at every date (trees.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hangzhou import fabric, modern, trees
from atlas.derivations.seoul import waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_zhejiang
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_zhejiang.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the towns before the Ming, whose ground can fall empty again, as the palace of
# the Song did. What was built later grew into today's city.
LATER = 1368
# The codes of the older cover start in 6132 BCE and have steps of 30 years, to reach 1368 in one byte.
OLD_YEARS = (LATER - 30 * 250, 30)
# The names of the city through time, before its name of today.
NAMES = [{"name": "Kuahuqiao", "until": -5599}, {"name": "Qiantang", "until": 588}, {"name": "Hangzhou", "until": 1128}, {"name": "Lin'an", "until": 1276}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with "
    "those that Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare as satellites "
    "measured it in 2018. Their years come from the precinct for the halls of the temples and old houses, from hand-drawn outlines of "
    "the growing city before 1980, and from the growth of the built-up ground since 1975. A low house in the lanes of the old city "
    "stands since before 1949 in about three cases of ten. Earlier houses are laid out by rule between today's lanes, as many in each "
    "century as a quarter is thought to have had. The walls follow today's ring roads, the lake shore and the hills, as the written "
    "records of their course say. The lake's causeways and islands are water before the years they were made."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. The walls of the Ming and the Qing are known to some tens of metres, those of the Song and the Wuyue to a few hundred, "
    "and the town of the Sui and the Tang only roughly. How full the quarters were is a guess. Villages lie where today's place names "
    "keep their names, and their number, size and shape are guesses too. The bay that covered the plain before the town, the "
    "lagoon that became West Lake, and the bank of the Qiantang before it was walled and filled are drawn from general accounts and "
    "can be wrong by a kilometre or more. The south bank is today's, and tidal flats that were dry at low tide are drawn as land. The lake's shores are today's, apart from the causeways, the islands and the western waters. "
    "The ground is today's, estimated from a model of roofs and treetops, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def hangzhou(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HANGZHOU):
        return [_hangzhou(record, data_dir, data_dir / "web" / release)]


def _hangzhou(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_zhejiang.SOURCE_ID, osm_zhejiang.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    late_water = shapely.union_all([water.today, *(shape for until, shape in water.ages if until >= LATER)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    # No house of the towns since the Ming stands where the lake, the river or the canals were in any year of that age. The
    # older towns stood on ground that was sea or lagoon a few centuries before, so each of their houses keeps clear of the
    # water of its own years only (_dry).
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed_early=streets,
                  closed_late=shapely.union_all([late_water.buffer(4), streets]), taken={e["osm"] for e in entries if "osm" in e})
    # Today's houses and the older towns take minutes each, so forked copies of this process make them beside the rest.
    # They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    making = ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("ancient", _ancient), ("towns", _towns), ("villages", _villages))}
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

    later = [*jobs["towns"].result(), *jobs["villages"].result()]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["ancient"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*landmarks.replaced(_dry(jobs["ancient"].result(), water), later), *later, *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves bare ground behind, not grass, until the fields and trees take it.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1907, old_from=1913, motorways_from=1990, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, every_water, houses + city.taken_land(taken), heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Hangzhou", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _dry(houses: list, water: shores.Waters) -> list:
    """The houses that stand clear of the water of every age they stood in."""
    tree = shapely.STRtree([b.shape for b in houses])
    starts, ends = np.array([b.start for b in houses]), np.array([b.end for b in houses])
    wet = np.zeros(len(houses), bool)
    since = place.here().first
    for until, shape in [*water.ages, (place.NOW, water.today)]:
        hit = tree.query(shape.buffer(4), predicate="intersects")
        wet[hit[(starts[hit] <= until) & (ends[hit] > since)]] = True
        since = until + 1
    return [b for b, w in zip(houses, wet) if not w]


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["closed_early"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"])


STEPS = {"city": hangzhou}
