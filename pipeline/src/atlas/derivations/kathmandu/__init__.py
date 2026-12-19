"""The Kathmandu valley, from the villages on the old lake's bed through the Licchavi towns and the three Malla cities of
Kantipur, Lalitpur and Bhaktapur to today's city, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the ponds and the towns through time are written by hand in content/kathmandu. The houses
before ours are in fabric.py and today's in modern.py. The waters and the trees follow Seoul's rules.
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
from atlas.derivations.kathmandu import fabric, modern
from atlas.derivations.seoul import trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_nepal
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_nepal.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the villages and the Licchavi towns, some of whose ground fell empty again. What
# was built later grew into the Malla towns and today's city.
LATER = 1200
# The codes of the older cover start in 310 BCE and have steps of 6 years, to reach 1200 in one byte.
OLD_YEARS = (-310, 6)
NAMES = [{"name": "Kantipur", "until": 1768}]
# The Ring Road, built with China's help and finished in 1977, the Araniko Highway to Tibet of 1966 and the Rajpath to
# India of 1956, the first road into the valley, by their names in OpenStreetMap.
ROAD_YEARS = {"Kathmandu Ringroad": 1977, "Araniko Highway": 1966, "Tribhuvan Rajpath": 1956}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: the temples under tiered roofs on their "
    "plinths, the stupas with their domes, cubes and spires, and the stone towers of the shikharas. Where only the place or the "
    "ground plan is known, the rest is a plain reconstruction. Today's buildings are OpenStreetMap's, drawn by volunteers and by "
    "Kathmandu Living Labs. They take tagged floors, or the mean height of their hectare as satellites measured it in 2018. Their years "
    "come from hand-drawn outlines of the growing city before 1975 and from the growth of the built-up ground since then; in the old "
    "towns a share is taken to have been rebuilt after the earthquake of 1934. Earlier houses are laid out by rule between today's lanes, "
    "as many in each century as a town is thought to have had."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then "
    "are estimates. The extent of the Licchavi and Malla towns in each century is a guess from the places of their monuments and "
    "inscriptions, and so is how full they were. The palaces of the Licchavis are known from inscriptions and a Chinese account, not "
    "from digs, so they are left out. Villages lie where today's place names keep their names, and their number, size and shape are "
    "guesses. The rivers keep today's beds at every date, though they moved, and the ponds have today's shores. Many temples were rebuilt "
    "after the earthquakes of 1255, 1833, 1934 and 2015, and the look before a rebuilding is taken to be that of today. The ground is "
    "today's, estimated from a model of roofs and treetops, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space "
    "GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def kathmandu(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.KATHMANDU):
        return [_kathmandu(record, data_dir, data_dir / "web" / release)]


def _kathmandu(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_nepal.SOURCE_ID, osm_nepal.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]] or [shapely.Polygon()])
    closed = shapely.union_all([every_water.buffer(4), streets])
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed=closed, taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(3, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("towns", _towns), ("villages", _villages))}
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

    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*jobs["towns"].result(), *jobs["villages"].result(), *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    parks = [place.area(p["area"]) for p in geography["parks"]]
    ground.write_land(folder / "land.webp", [water.today], [*(s for s, _ in green), *parks], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=9999, old_from=1600, motorways_from=1990, water=water.today.buffer(-3),
                       tolerance=1.5, earliest=1900)
    roads = [r for r in roads if r["surface"] != "rail"]
    # Roads built in one go take their year from their name, and the Ring Road was lined with trees.
    for name, year in ROAD_YEARS.items():
        line = shapely.prepared.prep(shapely.union_all([place.plane(f.shape).buffer(25) for f in features
                                                        if f.shape.geom_type == "LineString" and f.tags.get("name") == name and f.tags.get("highway")]))
        for road in roads:
            if line.contains(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
                road["from"] = year
    avenues = [(shapely.LineString(r["points"]), r["from"] + 8) for r in roads if r["from"] == ROAD_YEARS["Kathmandu Ringroad"]]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Kathmandu", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed"], SHARED["features"])


STEPS = {"city": kathmandu}
