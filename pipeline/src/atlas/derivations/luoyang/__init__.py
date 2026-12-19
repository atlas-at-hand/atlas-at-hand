"""The city of Luoyang, from the Zhou town of about 1036 BCE through the Han and Wei city and the Sui and Tang eastern
capital to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/luoyang. The plans of the Sui and Tang city and of the Northern Wei wards are in grid.py, the rivers in
waters.py, the houses before ours in fabric.py and xian/fabric.py, and today's in xian/modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import replace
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
from atlas.derivations.luoyang import fabric, grid, trees, waters
from atlas.derivations.xian import fabric as xian_fabric
from atlas.derivations.xian import gaps, modern
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_henan
from atlas.sources import SourceRecord, get_source

OVERTURE = "overture-luoyang-2026"
INPUTS = (osm_henan.SOURCE_ID, OVERTURE, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the cities before the Jurchen took the town in 1127, whose ground fell to
# fields. What was built later grew into today's city.
LATER = 1127
# The codes of the older cover start in 1124 BCE, before the first year shown, and have steps of 9 years, to reach 1127 in one byte.
OLD_YEARS = (LATER - 9 * 250, 9)
# The names of the city through time, before its name of today.
NAMES = [
    {"name": "Luoyi", "until": place.year("770 BCE")}, {"name": "Wangcheng", "until": place.year("510 BCE")},
    {"name": "Chengzhou", "until": place.year("249 BCE")}, {"name": "Luoyang", "until": 605}, {"name": "Dongdu", "until": 690},
    {"name": "Shendu", "until": 705}, {"name": "Dongdu", "until": 960}, {"name": "Xijing", "until": 1127}, {"name": "Henan", "until": 1913},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The plan of the Sui and Tang city is laid out from its published sizes along the line "
    "from Dingding Gate to the Yingtian Gate, both dug up and rebuilt, and along the south wall. The wards of the Northern Wei are "
    "spaced evenly in the suburbs Yang Xuanzhi describes. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that Shi and others drew from satellite pictures. They take tagged heights, or the mean of their hectare "
    "as satellites measured it in 2018. Their years come from the precinct for the old temples, from hand-drawn outlines of the "
    "growing city before 1980, and from the growth of the built-up ground since 1975. Where satellites see more built ground than the "
    "outlines hold, houses are laid out by rule until a hectare holds about three quarters of what they saw. Earlier houses are laid "
    "out by rule in the wards and quarters, as many in each century as each is thought to have had. More than 6 km from the middle, "
    "outlines under 90 square metres are left out, and under 150 beyond 9 km."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. Some of today's houses are made up to fill hectares where the outlines are missing, so they show how much was "
    "built, not where each house stands. The walls of the Han and Wei city follow their remains, but its palaces, markets and suburbs "
    "are drawn as rectangles after published plans and can be wrong by a few hundred metres. The Northern Wei wards are spaced evenly "
    "and only show how far the city reached. The outer walls of the Sui and Tang city are known from digs, but its wards and streets are "
    "spaced evenly between its gates, so a ward can be wrong by a hundred metres or more. Where the Luo ran before today's bed is "
    "known only roughly: through the Tang city it is drawn 300 metres north of today's, and south of the Han and Wei city 1.8 km "
    "south of its wall. Where the Zhou town of the Duke of Zhou lay is debated, and its outline is a guess. The walls of the Ming town "
    "are drawn from its streets and moat. Villages lie where today's place names keep their names, and their number, size and shape "
    "are guesses too. The ground is today's, estimated from a model of roofs, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)
# The walls of the Sui and Tang city (grid.py): width and height in metres, and their years.
TANG_WALLS = (
    ("Walls of the eastern capital", "outer", 606, 1127, 15, 8), ("Ruins of the walls of the eastern capital", "outer", 1127, 1950, 18, 2),
    ("Walls of the Palace City", "palace", 606, 1127, 16, 10), ("Walls of the Imperial City", "imperial", 606, 1127, 14, 9),
    ("Walls of Yaoyi and Yuanbi", "courts", 606, 960, 10, 8), ("Walls of the Eastern City", "eastern", 606, 1127, 12, 8),
    ("Walls of the Hanjia Granary", "granary", 606, 960, 10, 6),
)


def luoyang(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LUOYANG):
        return [_luoyang(record, data_dir, data_dir / "web" / release)]


def _from_map(geography: dict, features: list) -> None:
    """Walls that the geography names by their OpenStreetMap ids, and bridges given by their ends."""
    by_id = {f.id: f for f in features if f.shape.geom_type.endswith("Polygon")}

    def ring(osm: str) -> shapely.Polygon:
        shape = max(place.polygons(place.plane(by_id[osm].shape)), key=lambda p: p.area)
        return shapely.Polygon(shape.exterior)

    for entry in geography["walls"]:
        if "osm_area" in entry:
            entry["lines"] = [ring(entry.pop("osm_area")).exterior]
    for entry in geography["bridges"]:
        entry["shape"] = place.line(entry.pop("points"))


def _streets_where_built(geography: dict, near: float = 120.0, piece: float = 100.0) -> None:
    """A street before 1127 shows from when the quarters beside it were built on, so that none runs across empty fields."""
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


def _ways(streets: list, wards: list[grid.Ward], first: int, last: int) -> list[dict]:
    """Streets and the lanes of the wards for the index."""
    ways = [{"from": first, "to": last, "width": width, "surface": "earth", "points": np.round(np.array(line.segmentize(80).coords), 1).tolist()}
            for line, width in streets]
    for ward in wards:
        for lane in grid.lanes_of(ward):
            ways.append({"from": first + 4, "to": last, "width": grid.LANE, "surface": "earth", "points": np.round(np.array(lane.coords), 1).tolist()})
    return ways


def _tang(plan: grid.Plan, river: shapely.Geometry) -> tuple[list[dict], list[dict], shapely.Geometry]:
    """The walls of the Tang city for the geography, its streets and lanes for the index, and their ground. No wall runs through the river."""
    walls = []
    for name, part, start, end, width, height in TANG_WALLS:
        on_land = getattr(plan, part).exterior.difference(river.buffer(width))
        walls.append({"name": name, "from": start, "to": end, "width": width, "height": height, "surface": "earth",
                      "lines": [p for p in shapely.get_parts(on_land) if p.length > 30]})
    ground_ = shapely.union_all([line.buffer(width / 2 + 1, cap_style="flat") for line, width in plan.streets])
    return walls, _ways(plan.streets, plan.wards, 606, 1127), ground_


def _luoyang(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_henan.SOURCE_ID, osm_henan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _from_map(geography, features)
    _streets_where_built(geography)
    tang_river, han_river = waters.of(geography, "Luo River of the Tang"), waters.of(geography, "Luo River of the Han")
    plan = grid.tang(geography, tang_river)
    tang_walls, tang_ways, tang_streets = _tang(plan, tang_river)
    geography["walls"] += tang_walls
    walled = shapely.Polygon(place.line(next(w["points"] for w in geography["walls"] if w["name"] == "Walls of Luoyang")).coords)
    precincts = shapely.union_all([place.area(h["area"]) for h in geography["halls"]])
    wei_wards, wei_streets = grid.wei(geography, han_river, shapely.union_all([walled.buffer(60), precincts.buffer(30)]))
    # Streets run only between the wards full enough to have walls; farther out the wards were fields along lanes.
    walled_wards = fabric.walled(wei_wards, geography)
    near = shapely.union_all([w.shape for w in walled_wards]).buffer(grid.WEI_STREET + 5)
    wei_streets = [(part, width) for line, width in wei_streets for part in shapely.get_parts(line.intersection(near)) if part.geom_type == "LineString" and part.length > 50]
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    # No house stood in the water of its time. The Han and Wei city keeps out of the Luo before it moved north over the
    # city's south wall about 1000, the Tang city out of the river until 1127, and the later town out of the moat.
    han_water = shapely.union_all([shape for until, shape in water.ages if until < 1000])
    early_water = shapely.union_all([shape for until, shape in water.ages if until <= LATER + 30])
    late_water = shapely.union_all([shape for until, shape in water.ages if LATER < until < 1950])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    wei_ground = shapely.union_all([line.buffer(width / 2 + 1, cap_style="flat") for line, width in wei_streets])
    closed_early = shapely.union_all([han_water.buffer(4), streets])
    closed_late = shapely.union_all([late_water.buffer(4), streets])
    wide = lanes(features, shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF), WIDE, 9)
    open_now = shapely.union_all([*(s for s, _ in green), wide, water.today])
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, plan=plan, wei=wei_wards, open_now=open_now,
                  closed_early=closed_early, closed_wei=shapely.union_all([closed_early, wei_ground]),
                  closed_tang=shapely.union_all([early_water.buffer(4), streets, tang_streets]), closed_late=closed_late,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(6, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("ancient", _ancient), ("tang", _tang_houses), ("wei", _wei_houses),
                                                          ("towns", _towns), ("villages", _villages))}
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
                              *(w.shape.buffer(150) for w in wei_wards),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    old = [*_unpaved(jobs["ancient"].result(), geography, plan), *jobs["wei"].result(), *jobs["tang"].result()]
    walls = [*fabric.ward_walls(plan.wards, 606, 1127, seed=606), *fabric.ward_walls(walled_wards, 495, 534, seed=495)]
    before = [*landmarks.replaced(old, later), *later, *walls, *xian_fabric.country(every_water, near)]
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
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1910, old_from=1912, motorways_from=1995, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, plan, wei_streets, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], every_water), *tang_ways, *_ways(wei_streets, walled_wards, 495, 534), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Luoyang", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product



def _unpaved(houses: list, geography: dict, plan: grid.Plan) -> list:
    """The Zhou towns where the Tang city later lay stand on grass. The ground keeps one span of years per place before
    LATER (city/ground.py), so their paving would otherwise last until the Tang left, through more than 1,000 years."""
    areas = {e["name"]: place.area(e["area"]) for e in geography["ancient"]}
    tang = shapely.union_all([plan.outer, areas["Shangyang Palace"]]).buffer(80)
    under = shapely.prepared.prep(shapely.union_all([areas["Zhou town by the Chan"], areas["Royal city"]]).intersection(tang))
    return [replace(b, paved=False) if b.start < -100 and under.contains(b.shape.centroid) else b for b in houses]


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"], OVERTURE)
    rows += gaps.filled(rows, SHARED["data_dir"], SHARED["open_now"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["closed_early"], seed=1036)


def _tang_houses() -> list:
    return fabric.tang(SHARED["plan"], SHARED["geography"], SHARED["closed_tang"])


def _wei_houses() -> list:
    return fabric.wei(SHARED["wei"], SHARED["geography"], SHARED["closed_wei"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"], SHARED["open_now"])


def _villages() -> list:
    return villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"], seed=1400)


STEPS = {"city": luoyang}
