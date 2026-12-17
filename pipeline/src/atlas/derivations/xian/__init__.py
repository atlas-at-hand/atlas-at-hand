"""The city of Xi'an, from the village of Banpo about 4800 BCE through Han and Tang Chang'an to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/xian. The plan of the Sui and Tang city is in grid.py, the rivers and pools in waters.py, the houses before
ours in fabric.py, and today's in modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.ops import substring

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.beijing.fabric import WIDE, lanes, villages
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.xian import fabric, gaps, grid, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_shaanxi
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_shaanxi.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the cities before 904, Han and Tang Chang'an among them, whose ground fell
# empty. What was built later grew into today's city.
LATER = 904
# The codes of the older cover start in 4846 BCE and have steps of 23 years, to reach 904 in one byte.
OLD_YEARS = (LATER - 23 * 250, 23)
# The names of the city through time, before its name of today.
NAMES = [
    {"name": "Banpo", "until": -1046}, {"name": "Hao", "until": -771}, {"name": "Xianyang", "until": -202}, {"name": "Chang'an", "until": 582},
    {"name": "Daxing", "until": 618}, {"name": "Chang'an", "until": 904}, {"name": "Jingzhao", "until": 1312}, {"name": "Fengyuan", "until": 1369},
    {"name": "Xi'an", "until": 1930}, {"name": "Xijing", "until": 1943},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The plan of the Sui and Tang city is laid out from its published sizes between what "
    "can be seen of it today: the line of Zhuque Street, the south wall of the Imperial City under the Ming wall, the parks on the west and "
    "south walls and the south wall of the Daming Palace. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare "
    "as satellites measured it in 2018. Their years come from the precinct for the old temples and the mosque, from hand-drawn outlines "
    "of the growing city before 1980, and from the growth of the built-up ground since 1975. Where satellites see more built "
    "ground than the outlines hold, houses are laid out by rule until a hectare holds about three quarters of what they saw, "
    "and the ground between the blocks is paved from the year they first saw it built on. Earlier houses are laid out by rule in the "
    "wards and quarters, as many in each century as each is thought to have had. More than 6 km from the middle, outlines under 90 "
    "square metres are left out, and under 150 beyond 9 km. The Ming walls follow OpenStreetMap's outline of them."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. Some of today's houses are made up to fill hectares where the outlines are missing, so they show how much was "
    "built, not where each house stands. The Ming walls stand and are known to a few metres. The outer walls of the Tang city are known from digs and from the parks "
    "on their line, but its wards and streets are spaced evenly between them, so a ward can be wrong by a hundred metres or more. "
    "The walls of Han Chang'an are drawn roughly from published plans, and its palaces and markets as rectangles, which can be wrong "
    "by a few hundred metres. How full the wards and towns were is a guess, and in a ward that was not full the houses stand along "
    "its lanes first, which is a guess too. The precincts of the two temples around the pagodas are drawn as rectangles of a guessed size. Where the Wei ran in the Han and when it moved north is "
    "known only roughly, and its earlier course is a guess. Villages lie where today's place names keep their names, along the nearest "
    "road or stream, and their number, size and shape are guesses too. The ground is today's, estimated from a model of roofs, and can "
    "be wrong by several metres: the ground of the Tang city lies a few metres below today's."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)
# The walls of the Sui and Tang city (grid.py): width and height in metres, and their years.
TANG_WALLS = (
    ("Walls of Chang'an", "outer", 582, 904, 12, 6), ("Ruins of the walls of Chang'an", "outer", 904, 1500, 16, 2),
    ("Walls of the Palace City", "palace", 582, 904, 18, 10), ("Walls of the Imperial City", "imperial", 582, 904, 15, 9),
)


def xian(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.XIAN):
        return [_xian(record, data_dir, data_dir / "web" / release)]


def _from_map(geography: dict, features: list) -> None:
    """Areas and walls that the geography names by their OpenStreetMap ids, as points of their own."""
    by_id = {f.id: f for f in features if f.shape.geom_type.endswith("Polygon")}

    def ring(osm: str) -> shapely.Polygon:
        shape = max(place.polygons(place.plane(by_id[osm].shape)), key=lambda p: p.area)
        return shapely.Polygon(shape.exterior)

    for entry in [*geography["ancient"], *geography["towns"]]:
        if "osm" in entry:
            lon, lat = place.to_globe(*np.array(ring(entry["osm"]).exterior.coords).T)
            entry["area"] = np.column_stack([lat, lon]).tolist()
    for entry in geography["walls"]:
        if "osm_ring" in entry:
            # Along the middle of the wall's outline.
            inner = ring(entry.pop("osm_ring")).buffer(-entry["width"] / 2, join_style="mitre")
            entry["lines"] = [max(place.polygons(inner), key=lambda p: p.area).exterior]
        elif "osm_area" in entry:
            entry["lines"] = [ring(entry.pop("osm_area")).exterior]


def _streets_where_built(geography: dict, near: float = 120.0, piece: float = 100.0) -> None:
    """A street before 904 shows from when the quarters beside it were built on, so that none runs across empty fields."""
    quarters = []
    for entry in geography["ancient"]:
        years = [place.year(y) for y, share in entry["levels"] if share > 0]
        if years:
            quarters.append((place.area(entry["area"]).buffer(near), years[0], place.year(entry["levels"][-1][0])))
    out = []
    for street in geography["streets"]:
        first, last = place.year(street["from"]), place.year(street["to"])
        if first >= LATER:
            out.append(street)
            continue
        line = place.line(street["points"])
        count = max(1, round(line.length / piece))
        runs: list[tuple[int, list]] = []
        for i in range(count):
            part = substring(line, line.length * i / count, line.length * (i + 1) / count)
            starts = [start for area, start, end in quarters if area.intersects(part) and end > first]
            if not starts:
                runs.append((last, []))
                continue
            start = max(first, min(starts))
            if runs and runs[-1][0] == start:
                runs[-1][1].append(part.coords[-1])
            else:
                runs.append((start, [part.coords[0], part.coords[-1]]))
        for start, points in runs:
            if len(points) < 2 or start >= last:
                continue
            lon, lat = place.to_globe(*np.array(points).T)
            out.append({**street, "from": start, "points": np.column_stack([lat, lon]).round(6).tolist()})
    geography["streets"] = out


def _tang(plan: grid.Plan) -> tuple[list[dict], list[dict], shapely.Geometry]:
    """The walls of the Tang city for the geography, its streets and lanes for the index, and their ground."""
    walls = [{"name": name, "from": start, "to": end, "width": width, "height": height, "surface": "earth", "lines": [getattr(plan, part).exterior]}
             for name, part, start, end, width, height in TANG_WALLS]
    ways = [{"from": 583, "to": 904, "width": width, "surface": "earth", "points": np.round(np.array(line.segmentize(80).coords), 1).tolist()}
            for line, width in plan.streets]
    for ward in plan.wards:
        for lane in _lane_lines(ward):
            ways.append({"from": 590, "to": 904, "width": grid.LANE, "surface": "earth", "points": np.round(np.array(lane.coords), 1).tolist()})
    ground_ = shapely.union_all([line.buffer(width / 2 + 1, cap_style="flat") for line, width in plan.streets])
    return walls, ways, ground_


def _lane_lines(ward: grid.Ward) -> list[shapely.LineString]:
    """The middle lines of a ward's lanes, inside its walls."""
    inner = ward.shape.buffer(-grid.WARD_WALL[0])
    return [p for p in shapely.get_parts(ward.lane_lines().intersection(inner)) if p.length > 20]


def _xian(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_shaanxi.SOURCE_ID, osm_shaanxi.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _from_map(geography, features)
    _streets_where_built(geography)
    plan = grid.plan(geography["tang"])
    tang_walls, tang_ways, tang_streets = _tang(plan)
    geography["walls"] += tang_walls
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    # No house stood in the water of its time: the cities before 904 keep out of that of their age, the later ones out of
    # the moats and lakes since the Ming. Ponds dug since 1950 take the houses of their place in open_now.
    early_water = shapely.union_all([shape for until, shape in water.ages if until <= LATER])
    late_water = shapely.union_all([shape for until, shape in water.ages if LATER < until < 1950])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    closed_early = shapely.union_all([early_water.buffer(4), streets])
    closed_late = shapely.union_all([late_water.buffer(4), streets])
    wide = lanes(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), WIDE, 9)
    open_now = shapely.union_all([*(s for s, _ in green), wide, water.today])
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, plan=plan, open_now=open_now,
                  closed_early=closed_early, closed_tang=shapely.union_all([closed_early, tang_streets]), closed_late=closed_late,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(5, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("ancient", _ancient), ("tang", _tang_houses), ("towns", _towns), ("villages", _villages))}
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
    near = shapely.union_all([plan.outer.buffer(300), *(place.area(e["area"]).buffer(200) for e in [*geography["ancient"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    old = [*jobs["ancient"].result(), *jobs["tang"].result()]
    before = [*landmarks.replaced(old, later), *later, *fabric.ward_walls(plan), *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves dust behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    paved = gaps.paving(data_dir, shapely.union_all([water.today, *(s for s, _ in green)]))
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces, *paved], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1934, old_from=1930, motorways_from=1990, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, plan, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *tang_ways, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Xi'an", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    rows += gaps.filled(rows, SHARED["data_dir"], SHARED["open_now"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["closed_early"])


def _tang_houses() -> list:
    return fabric.tang(SHARED["plan"], SHARED["geography"], SHARED["closed_tang"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"], SHARED["open_now"])


def _villages() -> list:
    return villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"], seed=1370)


STEPS = {"city": xian}
