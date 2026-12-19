"""The city of Nanjing, from the village of Beiyinyangying about 4000 BCE through Jiankang and the Ming capital to today,
for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/nanjing. The river and the lakes are in waters.py and the houses before ours in fabric.py. Today's houses are
those of Overture Maps, laid out by Seoul's and Xi'an's rules (seoul/modern.py, xian/modern.py).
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
from atlas.derivations.beijing import trees
from atlas.derivations.beijing.fabric import WIDE, lanes, villages
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.nanjing import fabric, palace, waters
from atlas.derivations.seoul import modern as seoul
from atlas.derivations.xian import gaps
from atlas.derivations.xian import modern as xian
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_beijing, osm_jiangsu
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

SOURCE_ID = "overture-nanjing-2026"
INPUTS = (osm_jiangsu.SOURCE_ID, SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID, osm_beijing.SOURCE_ID)
# Houses from before this year belong to the towns before the Ming. The first Ming emperor walled a new city around
# them and built his palace on Yanque Lake, and what was built later grew into today's city.
LATER = 1368
# The codes of the older cover start in 4132 BCE and have steps of 22 years, to reach 1368 in one byte.
OLD_YEARS = (LATER - 22 * 250, 22)
# The names of the city through time, before its name of today.
NAMES = [
    {"name": "Beiyinyangying", "until": -471}, {"name": "Yuecheng", "until": -332}, {"name": "Jinling", "until": -209}, {"name": "Moling", "until": 212},
    {"name": "Jianye", "until": 313}, {"name": "Jiankang", "until": 589}, {"name": "Jiangning", "until": 937}, {"name": "Jinling", "until": 975},
    {"name": "Jiangning", "until": 1129}, {"name": "Jiankang", "until": 1277}, {"name": "Jiqing", "until": 1356}, {"name": "Yingtian", "until": 1368},
    {"name": "Nanjing", "until": 1645}, {"name": "Jiangning", "until": 1853}, {"name": "Tianjing", "until": 1864}, {"name": "Jiangning", "until": 1912},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The Ming walls follow OpenStreetMap's line of their whole ring, and the parts pulled "
    "down in the 1950s stand until then. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare as satellites measured it in "
    "2018. Their years come from the precinct for the old palaces and temples, from hand-drawn outlines of the growing city before "
    "1980, and from the growth of the built-up ground since 1975. Where satellites see more built ground than the outlines hold, "
    "houses are laid out by rule, and the ground between the blocks is paved from the year they first saw it built on. Earlier houses "
    "are laid out by rule in the towns and quarters, as many in each century as each is thought to have had, first along today's main "
    "streets and rivers and last near a town's edge. Inside the Ming walls they fill the south around the Qinhuai first, and the hills "
    "stay open. The Ming palace's halls, gates and walls follow the plan of Beijing's Forbidden City, which copied it, as OpenStreetMap "
    "draws it. The Yangtze of each age is drawn by hand from published maps of its banks."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. Some of today's houses are made up to fill hectares where the outlines are missing, so they show how much was "
    "built, not where each house stands. The Ming walls stand or are known to a few metres. The walls of the Southern Tang are known "
    "where the Ming built on them, and elsewhere to a hundred metres or so. Where Jiankang and its palace lay is debated, and its "
    "walls are drawn as rectangles that can be wrong by several hundred metres, as can those of Stone City and Yuecheng. Only the "
    "Meridian Gate, the East Glorious Gate and stone bases are left of the Ming palace, so its side halls are Beijing's. How full the "
    "towns were is a guess, and so is how much of the city the Taiping war and the Japanese army destroyed in each quarter. The banks of "
    "the Yangtze before 1800, its islands and the shores of Xuanwu and Yanque lakes are known only roughly. Villages lie where today's "
    "place names keep their names, along the nearest road or stream, and their number, size and shape are guesses too. The ground is "
    "today's, estimated from a model of roofs, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)
# The wall at Pukou across the river is a modern copy, not the Ming wall.
NOT_MING = {"w161968059"}
# Before the 1950s few buildings of the city had more than four floors, and before the 1980s few more than ten: above
# each height in metres, a building of today whose year came out earlier gets a year between these instead.
TALLER = ((14, 1950, 1975, 2015), (32, 1983, 2000, 2022), (90, 1995, 2010, 2024))
BLOCKS = {"council", "dusty", "flats", "glass", "slab"}
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly sheds and the low houses of villages, seen only from high up.
FAR = ((3000, 100), (5000, 200), (8000, 400), (10000, 600))
# How many times sparser than Beijing's the trees of the parks and woods stand.
SPARSER = 1.5


def nanjing(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.NANJING):
        return [_nanjing(record, data_dir, data_dir / "web" / release)]


def ming_walls(geography: dict, features: list[Feature], near: float = 75.0) -> None:
    """The Ming walls of the geography as what stands of them today and what was pulled down.

    OpenStreetMap draws the whole ring with historic=citywalls, and the walls that stand with barrier=city_wall.
    """
    ring = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("historic") == "citywalls" and "barrier" not in f.tags]
    standing = [place.plane(f.shape) for f in features
                if f.shape.geom_type == "LineString" and f.tags.get("barrier") == "city_wall" and f.id not in NOT_MING]
    walls = []
    for entry in geography["walls"]:
        if not entry.pop("ming", False):
            walls.append(entry)
            continue
        gone = shapely.line_merge(shapely.union_all(ring)).difference(shapely.union_all(standing).buffer(near))
        walls.append({**entry, "to": "now", "lines": standing})
        walls.append({**entry, "name": f"{entry['name']}, pulled down", "to": entry["gone"],
                      "lines": [s for s in shapely.get_parts(shapely.line_merge(gone)) if s.length > 25]})
    for entry in walls:
        entry.pop("gone", None)
    geography["walls"] = walls


def inside(features: list[Feature], gap: float = 250.0, wall: float = 7.0) -> shapely.Polygon:
    """The ground within the Ming walls. OpenStreetMap's ring has gaps of up to about 200 metres, which a buffer of `gap`
    closes. The hole it leaves, grown back by as much less half the wall's width, is the ground inside."""
    ring = shapely.union_all([place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.id not in NOT_MING
                              and (f.tags.get("historic") == "citywalls" or f.tags.get("barrier") == "city_wall")])
    hole = max((shapely.Polygon(r) for p in shapely.get_parts(ring.buffer(gap)) for r in p.interiors), key=lambda p: p.area)
    return hole.buffer(gap - wall, join_style="mitre")


def shaped(geography: dict, ming: shapely.Polygon) -> None:
    """Quarters `within` the Ming walls or `outside` them take that part of their area, and the palace its plan (palace.py)."""
    for entry in [*geography["ancient"], *geography["towns"]]:
        if "within" in entry or "outside" in entry:
            shape = place.area(entry["area"])
            entry["shape"] = shape.intersection(ming) if entry.pop("within", None) else shape.difference(ming.buffer(entry.pop("outside")))
    walls = palace.walls()
    for entry in geography["squares"]:
        if entry.pop("palace", False):
            entry["area"] = walls
    for entry in geography["walls"]:
        if entry.pop("palace", False):
            entry["points"] = [*walls, walls[0]]


def _nanjing(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_jiangsu.SOURCE_ID, osm_jiangsu.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    ming = inside(features)
    ming_walls(geography, features)
    shaped(geography, ming)
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    # No house stood in the water of its time: the towns before the Ming keep out of that of their age, the later ones
    # out of the river, moats and lakes since. Water dug since 1950 takes the houses of its place in open_now.
    early_water = shapely.union_all([shape for until, shape in water.ages if until <= LATER])
    late_water = shapely.union_all([water.today, *(shape for until, shape in water.ages if LATER < until < 1950)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    wide = lanes(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), WIDE, 9)
    open_now = shapely.union_all([*(s for s, _ in green), wide, water.today])
    # The palace's own halls stand on its ground (palace.py), and after it fell nobody built there until the airfield of 1927.
    grounds = place.area(palace.walls())
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, open_now=open_now,
                  closed_early=shapely.union_all([early_water.buffer(4), streets]), closed_late=shapely.union_all([late_water.buffer(4), streets, grounds]),
                  taken={e["osm"] for e in entries if "osm" in e}, inside=ming)
    making = ProcessPoolExecutor(5, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("ancient", _ancient), ("towns", _towns), ("villages", _villages), ("palace", _palace))}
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

    later = [*jobs["towns"].result(), *jobs["villages"].result()]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["ancient"], *geography["towns"]] if not e.get("suburbs")),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*landmarks.replaced(jobs["ancient"].result(), later), *later, *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    # The palace's courts are paved squares, so only its great halls and walls clear its own halls.
    halls = landmarks.cleared(jobs["palace"].result(), [*taken, *strips])
    houses = [*standing, *landmarks.replaced([*before, *halls], standing)]
    # A palace leaves dust behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    paved = gaps.paving(data_dir, shapely.union_all([water.today, *(s for s, _ in green)]))
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces, *paved], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1908, old_from=1929, motorways_from=1990, water=water.today.buffer(-3), tolerance=2.5)
    # To the metre, which is finer than the roads are drawn (`tolerance`), to keep the index small.
    for road in roads:
        road["points"] = np.round(road["points"]).astype(int).tolist()
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1930) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    # The forests of Purple Mountain and the parks hold most trees: fewer of them keep the files small (SPARSER).
    planted = trees.plant([(shape, dense * SPARSER) for shape, dense in green], avenues, geography, every_water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Nanjing", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    every = seoul.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"], SOURCE_ID)
    # The small outlines left out still count as built ground, so that no house is made up in their place.
    rows = [r for r in every if r.shape.area >= max([0, *(shed for far, shed in FAR if np.hypot(r.middle.x, r.middle.y) > far)])]
    rows += gaps.filled(every, SHARED["data_dir"], SHARED["open_now"])
    return newer(xian.buildings(rows, SHARED["data_dir"], SHARED["geography"]))


def newer(houses: list[Building]) -> list[Building]:
    """Today's blocks with years that their heights allow (TALLER)."""
    rng = np.random.default_rng(1980)
    for house in houses:
        for height, low, likely, high in TALLER:
            if house.kind in BLOCKS and house.height > height and house.start < low:
                house.start = int(rng.triangular(low, likely, high))
    return houses


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["features"], SHARED["closed_early"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"], SHARED["open_now"], SHARED["inside"])


def _palace() -> list:
    return palace.halls(SHARED["data_dir"])


def _villages() -> list:
    return villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"], seed=1368)


STEPS = {"city": nanjing}
