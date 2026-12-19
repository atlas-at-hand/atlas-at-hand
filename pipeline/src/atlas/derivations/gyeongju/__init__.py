"""The city of Gyeongju, from the villages of Saro about 100 BCE through Seorabeol, the capital of Silla, and the Joseon
town to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/gyeongju. The plan of the Silla city is in grid.py, the houses before ours in fabric.py, and today's in
modern.py. The waters and the trees follow Seoul's rules, and the tombs are Nara's round ones.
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
from atlas.derivations.gyeongju import fabric, modern
from atlas.derivations.nara import _tombs
from atlas.derivations.seoul import trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_south_korea
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_south_korea.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to Saro, Seorabeol and the Goryeo town, whose ground fell empty again. What was
# built later grew into today's town.
LATER = 1392
# The codes of the older cover start in 108 BCE and have steps of 6 years, to reach 1392 in one byte.
OLD_YEARS = (LATER - 6 * 250, 6)
NAMES = [{"name": "Saro", "until": 503}, {"name": "Seorabeol", "until": 935}]
# The railways by their names, with the years they ran. The old lines through the town closed in December 2021.
RAILWAYS = (("구 동해선", 1918, 2021), ("구 중앙선", 1918, 2021), ("구. 중앙선", 1918, 2021), ("경부고속선", 2010, place.NOW), ("동해", 2021, place.NOW),
            ("중앙선", 2021, place.NOW), ("건천", 2021, place.NOW), ("경주삼각", 2021, place.NOW))
OLD_LINES = {"disused"}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The tombs are round mounds of their published sizes, and the ground under them is "
    "made level. The plan of the Silla city repeats the blocks of 167.5 by 172.5 metres that digs east of Hwangnyongsa found, "
    "and its streets show while the blocks beside them are built on. Today's buildings are the outlines of Overture Maps, which "
    "joins OpenStreetMap's with those that Shi and others drew from satellite pictures. They take tagged heights, or the mean of "
    "their hectare as satellites measured it in 2018. Their years come from the precinct for the halls of the temples and shrines, "
    "from hand-drawn outlines of the growing town before 1980, and from the growth of the built-up ground since 1975. Earlier houses "
    "are laid out by rule, in the blocks of the plan and between today's lanes, as many in each century as a quarter is thought to "
    "have had, and a share of them under tiles and the rest under thatch."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then "
    "are estimates. The plan of the Silla city is known from digs in a few places; that it covered the whole plain in blocks of one "
    "size, and when each part was laid out, are guesses, and so is how full each ward was. Samguk yusa gives the capital 178,936 "
    "households, which most historians doubt. The palaces in Wolseong are known from digs only in part, and the look of their halls "
    "is a reconstruction. The walls of the Joseon town are drawn from old maps and can be wrong by a few tens of metres. Villages lie "
    "where today's place names keep their names, along the nearest road or stream, and their number, size and shape are guesses. "
    "The streams keep today's beds at every date, though they moved and were walled since. The ground is today's, estimated from a "
    "model of roofs and treetops, and can be wrong by several metres; it is made level around each tomb."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and from Shi et al. (2023), "
    "A first high-quality vector data of buildings in East Asian countries (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def gyeongju(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.GYEONGJU):
        return [_gyeongju(record, data_dir, data_dir / "web" / release)]


def _gyeongju(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_south_korea.SOURCE_ID, osm_south_korea.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    # The model of the surface holds the tombs, smoothed out, and the solids draw them, so the ground under each is made level.
    heights = ground.levelled(heights, _tombs(entries, heights), margin=40)
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    early_water = shapely.union_all([shape for until, shape in water.ages if until < LATER] or [water.today])
    late_water = shapely.union_all([shape for until, shape in water.ages if until >= LATER] or [water.today])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    closed_early = shapely.union_all([early_water.buffer(4), streets])
    closed_late = shapely.union_all([late_water.buffer(4), streets])
    # The houses of each age take minutes each, so forked copies of this process make them beside the rest. They fork
    # before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed_early=closed_early,
                  closed_late=closed_late, taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork"))
    jobs = {name: making.submit(job) for name, job in (("today", _today), ("wards", _wards), ("towns", _towns), ("villages", _villages))}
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
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["wards"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    before = [*landmarks.replaced(jobs["wards"].result(), later), *later, *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves bare ground behind, not grass, until the fields take it.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)
    # Today's parks are green over the ground that houses paved before them.
    parks = [place.area(p["area"]) for p in geography["parks"]]
    ground.write_land(folder / "land.webp", [water.today], [*(s for s, _ in green), *parks], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    roads = _ways(features, old_town, cKDTree(middles), starts, water.today.buffer(-3))
    # Trees line the wide streets of the town, not the roads across the fields.
    town = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][-1]["areas"]]))
    avenues = [(line, max(r["from"], 1960) + 8) for r in roads if r["width"] in (13, 11) and r["surface"] != "rail"
               for line in [shapely.LineString(r["points"])] if town.contains(line.interpolate(0.5, normalized=True))]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*fabric.streets(geography, houses), *city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Gyeongju", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _ways(features: list[Feature], old_town, built: cKDTree, starts: np.ndarray, water) -> list[dict]:
    """Today's roads, each railway from the year its line reached the town, and the old lines until they closed."""
    roads = [f for f in features if f.tags.get("railway") not in ("rail", *OLD_LINES)]
    out = today.ways(roads, old_town, built, starts, rail_from=1918, old_from=1930, motorways_from=1970, water=water, tolerance=1.5)
    groups: dict[tuple[int, int], list] = {}
    for f in features:
        kind, name = f.tags.get("railway"), f.tags.get("name", "")
        if kind not in ("rail", *OLD_LINES) or f.tags.get("service") in ("siding", "yard", "spur", "crossover"):
            continue
        found = next(((start, end) for word, start, end in RAILWAYS if word in name), None)
        if found is None:
            continue
        groups.setdefault(found, []).append(Feature(f.id, {**f.tags, "railway": "rail"}, f.shape))
    for (start, end), group in groups.items():
        made = today.ways(group, old_town, built, starts, rail_from=start, old_from=start, motorways_from=1970, water=water, tolerance=1.5)
        out += [{**way, "from": start, "to": end} for way in made]
    return out


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"])


def _wards() -> list:
    return fabric.wards(SHARED["geography"], SHARED["closed_early"])


def _towns() -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed_late"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["closed_late"], SHARED["features"])


STEPS = {"city": gyeongju}
