"""The city of Stockholm, from the archipelago of the Bronze Age to today, for the map close up (atlas/derivations/city).

The land rises out of the sea, so the water of each age comes from today's ground and the shore displacement
(waters.py). The landmarks' dates and sizes, the walls, the edge of the town through time, the fires, the fills and the
waters that were dug or are gone, the farms and the villages are written by hand in content/stockholm. Today's houses
come from OpenStreetMap with their years from the map, from rules or from satellites (modern.py), and the houses before
them stand along today's streets (fabric.py).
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
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.moscow import _walls
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg import bridges, trees
from atlas.derivations.st_petersburg.modern import outlines
from atlas.derivations.st_petersburg import waters as petersburg_waters
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm import fabric, modern, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_sweden
from atlas.sources import SourceRecord, get_source

NAMES = [{"name": "The outlet of Mälaren", "until": 1252}]
INPUTS = (osm_sweden.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and many their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since 1975, or from rules for its "
    "floors, its use and its part of the town. Houses before today's stand along today's streets from the year that the town reached a place, "
    "which is drawn by hand for several dates with an edge made ragged by chance, with sheds, gardens and trees in the yards. They are of timber, painted red or ochre, until brick and "
    "stone were usual or required in each part of the town. Fires end some of them. The farms and villages around the town are laid out by rule. "
    "The land rises out of the sea: before each year the water stood higher against today's ground, by the shore displacement that geologists "
    "give for the Stockholm area, about 14 metres in 1000 BCE and 3 metres around 1300. Water reaches every place lower than that which it can "
    "reach from today's sea or lake. Quays and fills, canals dug later and lakes filled in are drawn by hand with their years."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas of the fires. "
    "Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "Streets that are gone are missing, and the sheds and gardens behind the houses are made up. "
    "The farms and villages before the city are placed where later names and finds put them, and their sizes are estimates. "
    "The old shores come from a model of the ground with the houses and trees taken out, which can be wrong by metres in the built-up city, and "
    "from a shore displacement that is known to perhaps half a metre; people also raised and levelled the ground, so a shore can be off by a hundred "
    "metres. The fills and the lost waters are drawn by hand and can be wrong by as much, their years by decades. "
    "The ground is today's, estimated from a model of roofs and treetops."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def stockholm(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.STOCKHOLM):
        return [_stockholm(record, data_dir, data_dir / "web" / release)]


def _stockholm(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_sweden.SOURCE_ID, osm_sweden.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lakes, green, fields = city.land(features)
    sea = shores.sea(features, lakes, surface)
    # The map's shores have points every few decimetres, which makes buffers take minutes; a metre is finer than the masks.
    water = petersburg_waters.today(features, lakes, sea).simplify(1.0)
    bare = terrain.bare(surface, water)
    ages = waters.waters(geography, features, water, waters.Rising(bare, surface, water))
    dry = Dry(ages)
    closed = water.buffer(4)
    late = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["from"]) > 1900] or [shapely.Polygon()])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000]).difference(late)
    # Today's houses and the houses before them take a minute or two each, so forked copies of this process make them beside
    # the rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed, open_=open_,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_lined = making.submit(_today), making.submit(_lined)
    # The pictures of the earlier waters take a minute, mostly outside Python, so a thread draws them.
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    heights = level(surface, bare, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water)
    lines += bridges.lines(geography, features, heights, water, ages)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    standing = landmarks.cleared(made_today.result(), [*taken, *squares, *strips])
    cut = new_streets(geography["opened"], features)
    old_houses, yards = made_lined.result()
    making.shutdown()
    SHARED.clear()
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared(around, [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    # Gaps wider than about 50 m between houses stay gardens and grass: the yards of the malmar and the parks of the stone city.
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    # A street takes its year from the houses along it, those before today's too: the grids of the malmar from the 1640s,
    # the lanes of the town between the bridges from about 1300.
    along = [*standing, *old_houses]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    lanes = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1350 for a in g["areas"]])
    roads = today.ways(features, shapely.prepared.prep(lanes), cKDTree(middles), starts, rail_from=1862, old_from=1300, motorways_from=1960,
                       water=water.buffer(-3), tolerance=2.0, earliest=1640)
    for road in roads:
        # A road on land that was water came after the land.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if won := dry.since(middle):
            road["from"] = max(road["from"], won + 2)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards, dry)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads, *_lanes(features, lanes, water)],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Stockholm", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 4
# The lanes of the town between the bridges, of earth and then cobbled, and their widths by OpenStreetMap's kind.
LANES = {"pedestrian": 5.0, "residential": 5.0, "living_street": 5.0, "service": 3.5, "footway": 2.5, "steps": 2.5}
COBBLED = 1500


def _lanes(features: list, town, water) -> list[dict]:
    """Today's lanes inside the medieval town, which follow the medieval ones, so that its streets stay paved between the yards."""
    town = town.difference(water)
    shapely.prepare(town)
    out = []
    for f in features:
        width = LANES.get(f.tags.get("highway", ""))
        if width is None or f.shape.geom_type != "LineString" or not town.intersects(f.shape):
            continue
        for piece in shapely.get_parts(f.shape.intersection(town)):
            if piece.geom_type == "LineString" and piece.length > 8:
                points = np.round(np.array(piece.coords), 1).tolist()
                out += [{"from": 1300, "to": COBBLED, "width": width, "surface": "earth", "points": points},
                        {"from": COBBLED, "to": place.NOW, "width": width, "surface": "stone", "points": points}]
    return out


SHARED: dict = {}


def _today() -> list:
    rows = outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


STEPS = {"city": stockholm}
