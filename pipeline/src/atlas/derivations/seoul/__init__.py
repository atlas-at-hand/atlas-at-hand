"""The city of Seoul, from the village of Amsa about 4000 BCE through Baekje's Hanseong and Joseon's Hanyang to today,
for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/seoul. The Han and the streams are in waters.py, the houses before ours in fabric.py, and today's in modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.ops
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.seoul import fabric, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_south_korea
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_south_korea.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to Amsa, the Baekje towns and the Goryeo town of Namgyeong, whose ground could
# fall empty again. What was built later grew into today's city.
LATER = 1394
# The codes of the older cover start in 4106 BCE and have steps of 22 years, to reach 1394 in one byte.
OLD_YEARS = (LATER - 22 * 250, 22)
# The Han lies at about this height. While a bank of today was water, its ground is drawn at it, up to `BANKS` metres:
# the land won from the river in the 1970s, and the ground model's roofs on it, lie 15 to 35 m high.
TIDE, BANKS = 4.0, 40.0
# The names of the city through time, before its name of today.
NAMES = [
    {"name": "Amsa", "until": -17}, {"name": "Hanseong", "until": 475}, {"name": "Bukhansan", "until": 757}, {"name": "Hanyang", "until": 1067},
    {"name": "Namgyeong", "until": 1308}, {"name": "Hanyang", "until": 1395}, {"name": "Hanseong", "until": 1910}, {"name": "Gyeongseong", "until": 1946},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The walls of Hanyang follow OpenStreetMap where they stand, and old maps where they "
    "were torn down. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that Shi and others "
    "drew from satellite pictures. They take tagged heights, or the mean of their hectare as satellites measured it in 2018. Their "
    "years come from the precinct for the halls of the palaces and shrines, from hand-drawn outlines of the growing city before 1980, "
    "and from the growth of the built-up ground since 1975. In the quarters of hanok that are left, about half of the low houses "
    "stand since before 1960. Earlier houses are laid out by rule between today's lanes, as many in each century as a quarter is "
    "thought to have had, and a share of them under tiles and the rest under thatch. More than 7 km from the middle, outlines under "
    "70 square metres are left out, and under 120 beyond 10 km."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. The walls of Hanyang are known to a few metres where they stand, and the parts torn down from old maps to a few tens. "
    "The towns of Baekje are known from their walls and from digs, but how full they were is a guess, and so is the share of tiled "
    "roofs in each quarter of Hanyang. Where Namgyeong of the Goryeo lay is known only roughly. Villages lie where today's place names "
    "keep their names, along the nearest road or stream, and their number, size and shape are guesses too. The Han's banks, sandbanks "
    "and islands before the works of 1967 to 1986 are drawn by hand from general knowledge of old maps and can be wrong by a few hundred "
    "metres. The ground is today's, estimated from a model of roofs and treetops, and can be wrong by several metres: the land won "
    "from the river since the 1960s and the hills of rubbish on Nanjido show before they were made."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def seoul(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SEOUL):
        return [_seoul(record, data_dir, data_dir / "web" / release)]


# How far the drawn ring can lie from the pieces of wall that stand, in metres.
NEAR = 60


def _walls(geography: dict, features: list) -> None:
    """The walls of the geography that stand in part: what stands from OpenStreetMap, and the rest of the ring as drawn.

    A piece of the ring that was torn down ends in the year of the nearest place in its `lost`, or in its `to`.
    """
    names: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and (f.tags.get("barrier") == "city_wall" or f.tags.get("historic") == "citywalls"):
            names.setdefault(f.tags.get("name", ""), []).append(place.plane(f.shape))
    out = []
    for entry in geography["walls"]:
        if "standing" not in entry:
            out.append(entry)
            continue
        ring = place.line(entry.pop("ring"))
        # Many pieces have no name, such as most of those on Bugaksan: those that run along the ring belong to it.
        along = [line for line in names.get("", []) if line.difference(ring.buffer(NEAR)).length < 0.3 * line.length]
        standing = shapely.union_all([*(line for name in entry.pop("standing") for line in names[name]), *along])
        lost = entry.pop("lost", [])
        out.append({**entry, "lines": [piece for piece in shapely.get_parts(shapely.line_merge(standing)) if piece.length > 20]})
        for gap in shapely.get_parts(ring.difference(standing.buffer(NEAR))):
            if gap.length < 30:
                continue
            # The ring is drawn a little beside the pieces that stand, so a piece torn down reaches into them, leaving no gap.
            ends = sorted(ring.project(shapely.Point(gap.coords[i])) for i in (0, -1))
            piece = shapely.ops.substring(ring, max(ends[0] - NEAR, 0), min(ends[1] + NEAR, ring.length))
            middle = piece.interpolate(0.5, normalized=True)
            near = [(shapely.Point(place.spot(p[:2])).distance(middle), p[2]) for p in lost]
            end = min(near)[1] if near and min(near)[0] < 1500 else entry["lost_to"]
            out.append({**{k: v for k, v in entry.items() if k != "lost_to"}, "to": end, "lines": [piece]})
    for entry in out:
        entry.pop("lost_to", None)
    geography["walls"] = out


def _seoul(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_south_korea.SOURCE_ID, osm_south_korea.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    # No house stood in the water of its time: the towns before 1394 keep out of that of their age, the later ones out of the
    # river and streams of every time since, so the shacks of the 1950s keep out of the Cheonggyecheon before it was covered.
    early_water = shapely.union_all([shape for until, shape in water.ages if until < LATER])
    late_water = shapely.union_all([shape for until, shape in water.ages if until >= LATER])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    closed_early = shapely.union_all([early_water.buffer(4), streets])
    closed_late = shapely.union_all([late_water.buffer(4), streets])
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed_early=closed_early,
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
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    later = [*jobs["towns"].result(), *jobs["villages"].result()]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["ancient"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*landmarks.replaced(jobs["ancient"].result(), later), *later, *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves dust behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1900, old_from=1912, motorways_from=1985, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1960) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "tide": TIDE, "tide_below": BANKS, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Seoul", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _ancient() -> list:
    return fabric.ancient(SHARED["geography"], SHARED["closed_early"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"])


STEPS = {"city": seoul}
