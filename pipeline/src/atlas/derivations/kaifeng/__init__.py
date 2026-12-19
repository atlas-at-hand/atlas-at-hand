"""The city of Kaifeng, from the Wei capital Daliang through the Northern Song capital to today, for the map close up (atlas/derivations/city).

The Yellow River buried the city several times, and each new one was built on the silt over the last. The landmarks'
dates and sizes, the walls, the waters and the quarters through time are written by hand in content/kaifeng. The
waters and the floods are in waters.py, the houses before ours in fabric.py, and today's in modern.py.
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
from atlas.derivations.beijing.fabric import WIDE, lanes, villages
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.kaifeng import fabric, modern, trees, waters
from atlas.derivations.xian import gaps
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_henan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_henan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the cities that the flood of 1642 buried. What was built later grew into
# today's city.
LATER = 1643
# The codes of the older cover start in 857 BCE and have steps of 10 years, to reach 1643 in one byte.
OLD_YEARS = (LATER - 10 * 250, 10)
# The names of the city through time, before its name of today.
NAMES = [
    {"name": "Yi", "until": -362}, {"name": "Daliang", "until": -225}, {"name": "Junyi", "until": 575},
    {"name": "Bianzhou", "until": 906}, {"name": "Dongjing", "until": 1126}, {"name": "Bianjing", "until": 1233},
    {"name": "Bianliang", "until": 1367},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The walls, gates and palace of the Song city are placed after Meng Fanren (2008), who "
    "gives the lengths of the sides that excavation measured and ties the gates to today's streets, and by the Imperial Way under "
    "Zhongshan Road. The Qing wall follows OpenStreetMap's. Today's buildings are the "
    "outlines of Overture Maps, which joins OpenStreetMap's with those that Shi and others drew from satellite pictures. They "
    "take tagged heights, or the mean of their hectare as satellites measured it in 2018. Their years come from the precinct for "
    "the old temples, from hand-drawn outlines of the growing city before 1980, and from the growth of the built-up ground since "
    "1975. Where satellites see more built ground than the outlines hold, houses are laid out by rule until a hectare holds about "
    "three quarters of what they saw. Earlier houses are laid out by rule in the quarters, as many in each century as each is "
    "thought to have had, more of them near the streets, canals and gates, and in suburbs along the roads out of the gates and all round the outer wall of the Song. "
    "More than 6 km from the middle, outlines under 90 square metres are left out, and under 150 beyond 9 km."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. Some of today's houses are made up to fill hectares where the outlines are missing, so they show how much was "
    "built, not where each house stands. The Qing wall stands and is known to a few metres. The walls of the Song city lie 8 to 12 "
    "metres under today's ground and are known from bore holes and a few digs: the outer wall is drawn as straight lines along the "
    "sides that excavation measured, turned 10 degrees with the streets, and can be wrong by a hundred metres or more, and the palace by fifty. The streets, canals and "
    "markets of the Song are drawn from the texts and can be wrong by a few hundred metres. Where Daliang of the Wei lay is not "
    "known well, and its outline is a guess. The courses of the Bian and the other canals are drawn roughly. The Yellow River runs "
    "in today's bed from about 1400; its earlier courses near the city changed often and are not drawn. How far the floods of 225 "
    "BCE, 1642 and 1841 spread is drawn roughly. How full the quarters were, and how far the suburbs reached along the roads, is a guess. Villages lie where today's place names keep "
    "their names, and their number, size and shape are guesses too. The ground is today's, estimated from a model of roofs: the "
    "ground of the Song city lies about 10 metres below it, that of the Ming about 5."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def kaifeng(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.KAIFENG):
        return [_kaifeng(record, data_dir, data_dir / "web" / release)]


def _kaifeng(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_henan.SOURCE_ID, osm_henan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    # The floods covered everything for a year, so farms and villages keep out of the water that lasted.
    lasting = shapely.union_all([water.today, *(shape for until, shape in water.ages if not waters.flood(until))])
    # No house stood in the water of its time, floods aside: the buried cities keep out of the canals and pools of their
    # age, the later ones out of the lakes since the Qing. Ponds dug since 1950 take the houses of their place in open_now.
    early_water = shapely.union_all([shape for (until, shape) in water.ages if until < LATER and not waters.flood(until)])
    late_water = shapely.union_all([shape for (until, shape) in water.ages if LATER <= until < 1950 and not waters.flood(until)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    closed_early = shapely.union_all([early_water.buffer(4), streets])
    closed_late = shapely.union_all([late_water.buffer(4), streets])
    wide = lanes(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), WIDE, 9)
    open_now = shapely.union_all([*(s for s, _ in green), wide, water.today])
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, open_now=open_now, closed_early=closed_early,
                  closed_late=closed_late, taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("ancient", _ancient), ("towns", _towns), ("villages", _villages))}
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
    # The walls run for kilometres, so each is cut into short strips, which a house is quicker to test against.
    strips = [(shapely.LineString(piece).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"
              for points in [[p[:2] for p in w["points"]]] for i in range(0, len(points) - 1, 8) for piece in [points[i:i + 9]] if len(piece) > 1]

    later = [*jobs["towns"].result(), *jobs["villages"].result()]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["ancient"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*landmarks.replaced(jobs["ancient"].result(), later), *later, *fabric.country(lasting, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves dust behind, not grass, until the flood covers it.
    palaces = [(shape, start, min(end, 1642)) for shape, start, end in taken if start < LATER and end < 1700]
    paved = gaps.paving(data_dir, shapely.union_all([water.today, *(s for s, _ in green)]))
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces, *paved], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields, silt=[shapely.union_all(waters.SILT)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1909, old_from=1930, motorways_from=1995, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.today), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Kaifeng", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    rows += gaps.filled(rows, SHARED["data_dir"], SHARED["open_now"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["closed_early"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"], SHARED["open_now"])


def _villages() -> list:
    return villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"], seed=1662)


STEPS = {"city": kaifeng}
