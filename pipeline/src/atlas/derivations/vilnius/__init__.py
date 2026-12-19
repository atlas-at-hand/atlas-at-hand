"""The city of Vilnius, from the first people at the meeting of the Neris and the Vilnia to today, for the map close up
(atlas/derivations/city).

The ground is the Copernicus model of the surface, taken down to the bare ground between the houses (city/terrain.py).
The landmarks' dates and sizes, the walls, the edge of the town through time, the fires, the settlements before the
town and the villages are written by hand in content/vilnius. Today's houses come from OpenStreetMap with their years
from rules or from satellites (modern.py), and the houses before them stand along today's streets (fabric.py).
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
from atlas.derivations.moscow.fabric import villages
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.vienna import _bridges, _squares
from atlas.derivations.vilnius import fabric, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_lithuania
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_lithuania.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The Neris valley", "until": 1250}]
# Houses from before this year pave the ground from their first year to their last: the huts of the hill fort and of
# the settlements before the town.
LATER = 1250

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and some their floors, from OpenStreetMap. "
    "A house takes its year from its part of the town, from the growth of the built-up ground that satellites saw since 1975, or from "
    "rules for its floors and its use. Houses before today's stand along today's streets from the year that the town reached a place, "
    "which is drawn by hand for several dates with an edge made ragged by chance, with wings, sheds and gardens in the yards. They are "
    "of timber until brick was usual in each part of the town. Fires end some of them. The hill fort, the settlements before the town "
    "and the villages around it are laid out by rule. The walls are drawn by hand from published plans."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas "
    "of the fires. Almost none of today's houses has a year in the map, so theirs come from rules and satellites and can be wrong by "
    "decades. Streets that are gone are missing, and the wings, sheds and gardens behind the houses are made up. The settlements before the "
    "town and the villages are placed where finds and later names put them, and their sizes are estimates. The lines of the demolished "
    "walls follow today's streets and can be wrong by tens of metres. The ground is estimated from a model of roofs and treetops with "
    "cells of 30 metres, so small slopes and banks are smoothed away."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def vilnius(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.VILNIUS):
        return [_vilnius(record, data_dir, data_dir / "web" / release)]


def _vilnius(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_lithuania.SOURCE_ID, osm_lithuania.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    lakes, green, fields = city.land(features)
    river, ages = waters.waters(geography, features, lakes)
    water = ages.today
    dry = Dry(ages)
    closed = water.buffer(4)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    # Today's houses and the houses before them take a minute or two each, so forked copies of this process make them beside
    # the rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed, open_=open_,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_lined = making.submit(_today), making.submit(_lined)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    hill = place.area(next(w["points"] for w in geography["walls"] if w["name"] == "Rampart of the hill fort"))
    heights = level(surface, _with_hill(surface, terrain.bare(surface, water), hill), water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    _bridges(geography, features)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    standing = landmarks.cleared(made_today.result(), [*taken, *squares, *strips])
    cut = new_streets(geography["opened"], features)
    old_houses, yards = made_lined.result()
    making.shutdown()
    SHARED.clear()
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    early = fabric.early(geography, closed, dry)
    around = villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, gaps=GAPS)

    # A street takes its year from the houses along it, those before today's too.
    along = [*standing, *old_houses]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    old = shapely.prepared.prep(place.area(geography["old"]))
    roads = today.ways(features, old, cKDTree(middles), starts, rail_from=1860, old_from=1387, motorways_from=1970,
                       water=water.buffer(-3), tolerance=2.0, earliest=1400)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Vilnius", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _with_hill(surface: ground.Ground, bare: ground.Ground, hill: shapely.Geometry) -> ground.Ground:
    """The castle hill is too small for city/terrain.py, which takes it for trees and lowers its top by about 25 m. Around
    it the ground keeps the surface model's height less the bushes on its slopes, and meets the bare ground 60 m out."""
    grids = []
    for top, low in ((surface.all, bare.all), (surface.inner, bare.inner)):
        x, y = ground.centres(place.HALF if top is surface.all else place.INNER, top.shape[0])
        near = np.hypot(x - hill.centroid.x, y - hill.centroid.y) < 400
        away = np.full(top.shape, np.inf)
        away[near] = shapely.distance(hill, shapely.points(x[near], y[near]))
        share = np.clip(1 - away / HILL_EDGE, 0, 1)
        grids.append(low + share * np.maximum(top - HILL_BUSHES - low, 0))
    return ground.Ground(*grids)


# How far around the castle hill its height meets the bare ground, and how high the bushes on its slopes are, in metres.
HILL_EDGE, HILL_BUSHES = 60, 4

# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 4

SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


STEPS = {"city": vilnius}
