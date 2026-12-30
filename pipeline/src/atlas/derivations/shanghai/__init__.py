"""The city of Shanghai, from a creek on the plain below the Wusong through the cotton town, its wall and the foreign
settlements to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the wall, the waters and the quarters through time are written by hand in
content/shanghai. The houses before ours are in fabric.py and today's in modern.py. The waters are Seoul's
(seoul/waters.py). Creeks that became streets are ground again from the year they were filled, so each house and tree
keeps clear of the water of its own years only (_dry), as in Hangzhou.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.seoul import waters
from atlas.derivations.shanghai import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_shanghai
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_shanghai.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# The name of the place before there was a town of Shanghai.
NAMES = [{"name": "Longhua", "until": 1073}]
# Lots keep clear of creeks that were open after this year. The older rivers were wide, and quarters grew on their beds.
CREEKS = 1840
# Processes that share the older quarters.
PARTS = 6

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with "
    "those that Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare as satellites "
    "measured it in 2018. About three hundred have a year in OpenStreetMap. The years of the others come from hand-drawn outlines of the "
    "growing city, from their height, and from the growth of the built-up ground since 1975. A low house inside the city of 1938 dates "
    "from before that year in about seven cases of ten. Earlier houses are laid out by rule: courtyard houses in the old town, and "
    "terraces along lanes in the foreign settlements and Zhabei, between today's streets, as many in each year as a quarter is thought "
    "to have had. The wall follows today's ring of Renmin Road and Zhonghua Road, and the filled creeks follow the streets laid over them."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. How full the quarters were in a year is a guess, and so is how much of Zhabei, Hongkou and the suburbs burned in 1932 and "
    "1937. Villages lie where today's place names keep their names, some hamlets stand for many unknown ones, and the number, size and shape of all are guesses. "
    "The Wusong before 1403 and the creek that became the Huangpu are drawn from general accounts and can be wrong by a kilometre, in "
    "place and in width. The banks of the Huangpu are today's from 1403 on, though wharves have moved them by tens of metres. Of the "
    "hundreds of creeks on the plain only the best known are drawn. The ground is today's, estimated from a model of roofs and "
    "treetops, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def shanghai(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SHANGHAI):
        return [_shanghai(record, data_dir, data_dir / "web" / release)]


def _shanghai(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_shanghai.SOURCE_ID, osm_shanghai.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    late_water = shapely.union_all([water.today, *(shape for until, shape in water.ages if until >= CREEKS)])
    every_water = shapely.union_all([late_water, *(shape for _, shape in water.ages)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed=shapely.union_all([late_water.buffer(3), streets]),
                  folder=folder, water=water, taken={e["osm"] for e in entries if "osm" in e})
    # Today's houses and the older quarters take a minute each, so forked copies of this process make them beside the rest.
    # They read what they need from SHARED rather than having it sent.
    making = ProcessPoolExecutor(PARTS + 3, mp_context=multiprocessing.get_context("fork"))
    jobs = {"today": making.submit(_today), "villages": making.submit(_villages)}
    earlier = making.submit(_shores)
    quarters = [making.submit(_towns, part) for part in range(PARTS)]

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
    before = _dry([*(b for job in quarters for b in job.result()), *jobs["villages"].result(), *fabric.country(late_water, near)], water)
    SHARED.clear()
    houses = [*standing, *landmarks.replaced(landmarks.cleared(before, [*taken, *squares, *strips]), standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=place.here().first, gaps=7)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1908, old_from=1914, motorways_from=1995, water=water.today.buffer(-3), tolerance=1.5)
    # The French planted planes along their avenues, and the city along its other streets since 1950.
    french = shapely.prepared.prep(shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["name"].startswith("The French") and t["name"] != "The French town"]))
    avenues = [(line, max(r["from"], 1902 if french.contains(line.interpolate(0.5, normalized=True)) else 1950) + 6)
               for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000 for line in [shapely.LineString(r["points"])]]
    planted = trees.plant(green, avenues, geography, late_water, houses + city.taken_land(taken))
    planted = planted[~shapely.contains_xy(every_water.difference(late_water), planted[:, 0], planted[:, 1]) | (planted[:, 4] >= 1750)]
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.today), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    making.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Shanghai", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _dry(houses: list, water: shores.Waters) -> list:
    """The houses clear of the water of their years. A house whose ground was still water begins once that was filled, and
    one whose ground became water ends."""
    tree = shapely.STRtree([b.shape for b in houses])
    since = place.here().first
    for until, shape in [*water.ages, (place.NOW, water.today)]:
        for i in tree.query(shape.buffer(2), predicate="intersects").tolist():
            house = houses[i]
            if house.start <= until and house.end > since:
                if house.start < since:
                    house.end = since
                else:
                    house.start = until + 1
        since = until + 1
    return [b for b in houses if b.end - b.start >= 4]


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _towns(part: int) -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed"], part, PARTS)


def _shores() -> list[dict]:
    return shores.write(SHARED["folder"], SHARED["water"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed"], SHARED["features"])


STEPS = {"city": shanghai}
