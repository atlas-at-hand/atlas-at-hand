"""Timbuktu, from the floodplain of the Niger before the Tuareg camp of about 1100 through the town of the Mali and Songhai
empires, the Moroccan pashas and the French to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the quarters through time and the villages are written by hand in content/timbuktu.
The houses before ours are in fabric.py, today's in modern.py, and the trees in trees.py.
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
from atlas.derivations.seoul import waters
from atlas.derivations.timbuktu import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_mali
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mali.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before the French came pave the ground from their first year to their last. What came later grew into
# today's town.
LATER = 1894
# The codes of the older cover start before the town and have steps of 5 years, so that they reach today: the old town
# has been lived in all the time.
OLD_YEARS = (990, 5)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: the mosques and tombs of banco with their "
    "buttresses, pinnacles and wooden stakes, the forts and the buildings of today. Where only the place or a description is known, the "
    "rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures, with pieces of one house joined. They take tagged floors, or the mean "
    "height of their hectare as satellites measured it in 2018. Their years come from hand-drawn outlines of the town in 1894, 1960 and "
    "1990 and from the growth of the built-up ground since 1975; in the old town most are taken to have been rebuilt in banco since the "
    "French came. Earlier houses are laid out by rule between today's lanes, as many in each century as a quarter is thought to have had: "
    "courtyard houses of banco near the mosques and the market, and huts of matting and thatch farther out, more of them the earlier the "
    "year. The Tuareg camp is tents by a well. The villages are laid out the same way at the places that keep their names. The water is "
    "today's, without the canal to the town before it was dug again."
)
UNCERTAINTY = (
    "No plan of Timbuktu older than the drawings of René Caillié in 1828 and Heinrich Barth in 1853 is known, and little has been dug, "
    "so the extent of the town in each century, the share of courtyard houses to huts and the number of houses are estimates from the "
    "chronicles and the travellers' accounts. No single house before 1960 is evidence of a house in that place, and the years and heights "
    "of most houses since then are estimates. The camp of about 1100 is known only from the tradition the Ta'rikh al-Sudan records. The "
    "Niger's flood and its channels changed from year to year and from century to century; the water drawn is today's at every date, and "
    "the dunes are today's too. The places of the palace of the Mali kings, the Moroccan kasbah, the old forts and many tombs are known "
    "only roughly, and their sizes are guesses. The ground is today's, estimated from a model of roofs and treetops, and can be wrong by "
    "several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space "
    "GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def timbuktu(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TIMBUKTU):
        return [_timbuktu(record, data_dir, data_dir / "web" / release)]


def valley(features: list, water: shapely.Geometry) -> shapely.Geometry:
    """The floodplain that the Niger waters: today's marshes and fields, and the land beside the water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    wet = [shapely.make_valid(place.plane(f.shape)) for f in features if f.shape.geom_type.endswith("Polygon")
           and (f.tags.get("natural") == "wetland" or f.tags.get("landuse") in ("farmland", "orchard", "allotments", "meadow"))]
    return shapely.union_all([*wet, water.buffer(120)]).buffer(40).buffer(-40).intersection(window)


def _timbuktu(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mali.SOURCE_ID, osm_mali.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    # The cemeteries are bare sand around the tombs, not green.
    graves = shapely.prepared.prep(shapely.union_all([place.plane(f.shape) for f in features
                                                      if f.tags.get("landuse") == "cemetery" and f.shape.geom_type.endswith("Polygon")]))
    green = [(shape, dense) for shape, dense in green if not graves.contains(shape.representative_point())]
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]] or [shapely.Polygon()])
    closed = shapely.union_all([every_water.buffer(6), streets])
    # The houses of each age take a while each, so forked copies of this process make them beside the rest. They fork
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

    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*jobs["towns"].result(), *jobs["villages"].result()]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    flood = valley(features, water.today)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields, valley=[flood])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=9999, old_from=1990, motorways_from=1990, water=water.today.buffer(-3),
                       tolerance=1.5, earliest=1960)
    planted = trees.plant(green, geography, water, flood, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Timbuktu", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed"], SHARED["features"])


STEPS = {"city": timbuktu}
