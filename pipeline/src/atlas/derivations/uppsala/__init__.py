"""The town of Uppsala and Gamla Uppsala, from a bay of the Baltic in the Bronze Age to today, for the map close up (atlas/derivations/city).

The land rises out of the sea, so the water of each age comes from today's ground and the shore displacement of the
Uppsala area (waters.py, with Stockholm's waters.py). The landmarks' dates and sizes, the edge of the town through
time, the fires, the farms and the villages are written by hand in content/uppsala. Today's houses come from
OpenStreetMap with their years from the map, from rules or from satellites (Stockholm's modern.py), and the houses
before them stand along today's streets (fabric.py).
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
from atlas.derivations.city import fields as farmed, ground, landmarks, place, shores, terrain, today
from atlas.derivations.city import trees as shared_trees
from atlas.derivations.city.buildings import write
from atlas.derivations.moscow import _walls
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg import bridges, trees
from atlas.derivations.st_petersburg import waters as petersburg_waters
from atlas.derivations.st_petersburg.modern import outlines
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm import modern
from atlas.derivations.stockholm import waters as rising
from atlas.derivations.stockholm.fabric import villages
from atlas.derivations.uppsala import fabric, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_sweden
from atlas.sources import SourceRecord, get_source

NAMES = [{"name": "The Fyris plain", "until": 400}, {"name": "Uppsala", "until": 1050}, {"name": "Uppsala and Östra Aros", "until": 1273}]
INPUTS = (osm_sweden.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and some their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since 1975, or from rules for its "
    "floors, its use and its part of the town. Houses before today's stand along today's streets from the year that the town reached a place, "
    "which is drawn by hand for several dates and tested at places moved by up to a few hundred metres, with fewer houses towards the edge, "
    "and with sheds, gardens and trees in the yards. They are of timber, bare and later painted red or ochre, until brick and stone were "
    "usual in each part of the town. The fire of 1702 ends most of them. The farms and villages around the town are laid out by rule. "
    "The land rises out of the sea: before each year the water stood higher against today's ground, by a shore displacement for the "
    "Uppsala area of about 16 metres in 1000 BCE, 6 metres around 1000 and 3.6 metres around 1300, after published curves for southern Uppland, "
    "drawn at the level of the first year of each century or half century. Water reaches every place lower than that which it can reach from "
    "today's Ekoln and Fyris. Where the model of the ground lies too high along the river in the medieval town, the riverside is drawn as water "
    "until the year the curve falls below its excavated height. Roads before 1900 are of earth, and in the town of cobbles from 1700."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas of the fires. "
    "Most of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "Streets that are gone are missing, and the sheds and gardens behind the houses are made up. "
    "The farms and villages before the town are placed where later names, churches and graves put them, and their sizes are estimates. "
    "The old shores come from a model of the ground with the houses and trees taken out, which can be wrong by metres in the built-up town, and "
    "from a shore displacement that is an estimate to about 2 metres in the first millennium and up to 5 metres in the Bronze Age, where published "
    "curves for Uppland differ; people also raised and dug the ground, so a shore can be off by some hundred metres. The ground is today's, "
    "estimated from a model of roofs and treetops."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


# How far today's farmland around a village counts as its fields, in metres.
FIELDS_REACH = 2_200.0


def uppsala(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.UPPSALA):
        return [_uppsala(record, data_dir, data_dir / "web" / release)]


def _uppsala(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_sweden.SOURCE_ID, osm_sweden.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lakes, green, fields = city.land(features)
    # No coast lies in the square: Ekoln is Mälaren's, and the Fyris runs into it.
    water = petersburg_waters.today(features, lakes, shapely.Polygon()).simplify(1.0)
    bare = terrain.bare(surface, water)
    ages = rising.waters(geography, features, water, rising.Rising(bare, surface, water, waters.RISE), waters.AGES)
    # Stockholm's ages hold only the water that rose and fell with the sea. The Fyris above it, and the lakes, lay in their beds of today.
    inland = _inland(features).intersection(water)
    ages = shores.Waters(ages.today, [(until, shape if until == place.NOW else shapely.union_all([shape, inland])) for until, shape in ages.ages])
    dry = Dry(ages)
    closed = water.buffer(4)
    late = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["from"]) > 1900] or [shapely.Polygon()])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000]).difference(late)
    # Today's houses and the houses before them take a minute or so each, so forked copies of this process make them beside
    # the rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed, open_=open_,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_lined = making.submit(_today), making.submit(_lined)
    # The pictures of the earlier waters take a minute, mostly outside Python, so a thread draws them.
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    # The ground places its fields and woods by the fields of each age: today's near the villages, and those drawn by hand.
    # The villages of the Uppsala plain lay close together, so their fields reach further than the 1.5 km of fields.py.
    fields_of_ages = farmed.write(folder, geography, fields, reach=FIELDS_REACH)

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
    around = villages(geography["villages"], shapely.union_all([closed, town]), dry, farm=fabric.farm)
    before = landmarks.replaced(landmarks.cleared(around, [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    # Gaps wider than about 50 m between houses stay gardens and grass.
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    # A street takes its year from the houses along it, those before today's too: the grid of the town from the 1640s.
    along = [*standing, *old_houses]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    lanes = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1550 for a in g["areas"]])
    roads = today.ways(features, shapely.prepared.prep(lanes), cKDTree(middles), starts, rail_from=1866, old_from=1280, motorways_from=1965,
                       water=water.buffer(-3), tolerance=2.0, earliest=1645)
    for road in roads:
        # A road on land that was water came after the land, and the railway after 1866, in the old town too.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if won := dry.since(middle):
            road["from"] = max(road["from"], won + 2)
        if road["surface"] == "rail":
            road["from"] = max(road["from"], 1866)
    roads = _unpaved(roads, place.area(geography["old"]))
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    # Spruce, Scots pine and birch, and the forests and today's woods as closed woods.
    woods = shared_trees.Woods()
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards, dry, shared_trees.NORDIC, woods)
    tiles = write(folder / "tiles", houses, planted, heights, woods.stands())

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]], "fields": fields_of_ages,
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Uppsala", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets), {len(planted):,} trees and {len(woods.stands()):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 4
# The Fyris above the falls in the town lies several metres above Ekoln, so ground above this many metres stays at its
# own height while it is water, as a river does, rather than lying at the lake's.
SEA_BELOW = 3.0

# Streets in the town were cobbled from about COBBLED, and roads were of earth outside it until ASPHALT.
COBBLED, ASPHALT = 1700, 1900

SHARED: dict = {}


def _inland(features) -> shapely.Geometry:
    """Today's rivers and lakes, without the ponds, basins and reservoirs that people made."""
    parts = []
    for f in features:
        tags = f.tags
        if not f.shape.geom_type.endswith("Polygon"):
            continue
        if tags.get("waterway") == "riverbank" or (tags.get("natural") == "water" and tags.get("water", "river") in ("river", "lake")):
            shape = shapely.make_valid(place.plane(f.shape))
            if tags.get("water") or shape.area > 20_000:
                parts.append(shape)
    return shapely.union_all(parts or [shapely.Polygon()])


def _unpaved(roads: list[dict], town: shapely.Geometry) -> list[dict]:
    """The roads of today as they were before ASPHALT: of earth, and in the town of cobbles from COBBLED."""
    out = []
    town = shapely.prepared.prep(town)
    for road in roads:
        if road["surface"] != "asphalt" or road["from"] >= ASPHALT:
            out.append(road)
            continue
        inside = town.contains(shapely.LineString(road["points"]).interpolate(0.5, normalized=True))
        steps = [(road["from"], "earth"), *([(max(road["from"], COBBLED), "stone")] if inside else []), (ASPHALT, "asphalt")]
        for (start, surface), (end, _) in zip(steps, [*steps[1:], (place.NOW, "")], strict=True):
            if end > start:
                out.append({**road, "from": start, "to": end if end != place.NOW else road["to"], "surface": surface})
    return out


def _today() -> list:
    rows = outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


STEPS = {"city": uppsala}
