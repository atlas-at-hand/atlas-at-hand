"""The city of Alexandria, from the Egyptian village of Rhakotis to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the street grid, the shores and canals of each age and the quarters through
time are written by hand in content/alexandria. The water of each age is in waters.py and the houses before today's in
fabric.py. Today's houses come from Overture Maps as in Cairo (cairo/modern.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria import fabric, waters
from atlas.derivations.cairo import modern, mosques
from atlas.derivations.city import ground, landmarks, lots, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.trees import Planting, scatter
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_egypt
from atlas.sources import SourceRecord, get_source

OVERTURE = "overture-alexandria-2026"
INPUTS = (osm_egypt.SOURCE_ID, OVERTURE, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Rhakotis", "until": -330}]
# Houses from before this year belong to the ancient and medieval city. The Turkish town and all after it grew into today's.
LATER = 1500
# The codes of the older cover start in 1010 BCE and have steps of 12 years, so that the walled town's last houses of 1860 fit.
OLD_YEARS = (-1010, 12)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "computers drew from satellite pictures. They take their height from the mean of their hectare, as satellites measured it in 2018, and "
    "their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the city of the 19th and 20th centuries. "
    "Earlier houses are laid out by rule on the blocks of the ancient street grid and in the quarters around, as many in each century as a "
    "quarter is thought to have had. The shores, the lake and the canals of each age are today's with changes drawn by hand."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The street grid follows Mahmoud el-Falaki's survey of 1866, which later digs confirmed in some places and not in others. Where the Library "
    "and the Mouseion stood is not known: they are drawn in the palace quarter, where ancient writers put them. The course of the Ptolemaic walls, "
    "the place of the Roman camp at Nicopolis and the outlines of the quarters are guesses that can be wrong by hundreds of metres. "
    "The royal quarter, Antirrhodos and the tip of Cape Lochias lie 5 to 7 metres under the sea today. While they were land they are drawn "
    "2 metres above the sea of their time, and their sinking in 365. The coast more likely sank over centuries. How fast the causeway to Pharos "
    "silted up into today's isthmus, and the shores of Lake Mareotis in each age, are drawn from a few dated points. The ground is otherwise "
    "today's, from a model of roofs, and can be wrong by several metres: the ancient city lies up to 10 metres under the modern one. "
    "Copernicus has no heights east of 30 degrees east in the files the atlas holds, so that strip takes the heights of its western edge. "
    "Lesser mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def alexandria(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ALEXANDRIA):
        return [_alexandria(record, data_dir, data_dir / "web" / release)]


def _alexandria(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_egypt.SOURCE_ID, osm_egypt.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = waters.filled(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID), gaps=True))
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, surface)
    lakes, water = waters.today(features, inland, sea)
    changes = waters.Changes(water, geography["shores"])
    ages = changes.waters()
    wet, first_sea = waters.Wet(ages), ages.ages[0][1]
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    heights = waters.raised(terrain.bare(surface, water), changes.sunk())
    earlier = waters.write(folder, ages, ([water], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, source_id=OVERTURE)
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    for mosque, land in zip(small, small_land, strict=True):
        # The Turkish town stands on ground that was sea until about 1400.
        if mosque["phases"][0]["from"] < 1550:
            mosque["phases"][0]["from"] = 1550 + int(abs(mosque["at"][0] * 7 + mosque["at"][1] * 3)) % 250
    small_land = [(land, mosque["phases"][0]["from"], end) for mosque, (land, _, end) in zip(small, small_land, strict=True)]
    taken += small_land
    standing = modern.buildings([r for r in rows if r.name not in drawn], data_dir, {**geography, "towns": []})
    standing += fabric.predecessors(standing, geography, old)
    standing = waters.on_land(landmarks.cleared(standing, [*taken, *squares, *strips]), wet)

    grid = fabric.Grid(geography["grid"])
    ancient, walled = (place.area(geography["walls"][i]["points"]) for i in (0, 1))
    closed = quarters.streets(geography, place.NOW)
    found = fabric.houses(geography, ancient, grid.blocks(), closed)
    around = fabric.villages(geography, closed)
    near = shapely.union_all([ancient.buffer(300), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"]), old.buffer(200)])
    countryside = fabric.farms(first_sea, near)
    made = waters.on_land(landmarks.cleared([*found, *around, *countryside], [*taken, *squares, *strips]), wet)
    before = landmarks.replaced(made, standing)
    houses = [*standing, *before]
    # A palace leaves dust behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if start < 400 and end < 1000]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1856, old_from=1900, motorways_from=1985,
                       water=water.buffer(-3), tolerance=1.5)
    for road in roads:
        # A road on ground that was water came after the ground.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if dry := wet.since(middle.x, middle.y):
            road["from"] = max(road["from"], dry + 2)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1965 and np.hypot(*r["points"][0]) < 8000]
    planted = plant(green, avenues, geography, wet, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"]), *grid.ways(ancient, walled), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Alexandria", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


def plant(green: list, avenues: list, geography: dict, wet: waters.Wet, water, buildings: list) -> np.ndarray:
    """Today's parks and avenues, the gardens of the geography, and date palms on the land around the lake."""
    trees = Planting(water, buildings, seed=331)
    rng = trees.rng
    trees.parks(green, {"palm": 0.45, "round": 0.4, "pine": 0.15})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = "palm" if rng.random() < 0.5 else "round"
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Palm groves and orchards stood along the canal and the lake. What was water grows none in those years.
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (1800, 2))):
        for dx, dy in rng.normal(0, 40, (int(rng.integers(4, 14)), 2)):
            start, end = (-950, int(rng.integers(600, 1500))) if i % 2 == 0 else (int(rng.integers(1600, 1850)), int(rng.integers(1900, 1990)))
            if (span := wet.dry(x + dx, y + dy, start, end)) and span[1] - span[0] > 30:
                trees.add(x + dx, y + dy, rng.uniform(7, 15), "palm" if rng.random() < 0.8 else "round", *span)
    return trees.all()


STEPS = {"city": alexandria}
