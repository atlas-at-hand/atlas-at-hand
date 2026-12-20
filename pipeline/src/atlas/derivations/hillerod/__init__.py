"""Hillerød, from the farms and woods of north Zealand to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the growth of the town at the castle's gate, the villages, the old forests, the gardens
and the waters dug since are written by hand in content/hillerod. Today's houses come from OpenStreetMap with their
years from rules and satellites (modern.py). The houses of the town before today's stand along today's streets, and the
farms of the villages along today's roads (fabric.py). The forests and gardens are in trees.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import trees as shared_trees
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hillerod import fabric, modern, trees
from atlas.derivations.moscow.waters import level
from atlas.derivations.st_petersburg import bridges
from atlas.derivations.st_petersburg import waters as petersburg_waters
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.washington.fabric import paving
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_denmark
from atlas.sources import SourceRecord, get_source

NAMES = [{"name": "Hillerødsholm", "until": 1560}, {"name": "Frederiksborg", "until": 1908}]
INPUTS = (osm_denmark.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# The widest gap in cells between houses that is paved too, so that the gardens of the villas stay green.
GAPS = 3
# Roundabouts came to Denmark's roads from the 1970s.
ROUNDABOUTS = 1975

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap. Few have a year there, so most take one "
    "from rules: from the growth of the town drawn by hand for twelve dates, from the satellites that saw the built-up ground grow since 1975, "
    "and for the houses of farms, from the years the farms moved out of the villages after the land reforms. Houses of the town before today's "
    "stand in rows along today's streets from the year the town reached a place, farther apart towards its edge. The farms of the villages "
    "stand along today's roads near their churches and ponds, fewer away from the middle, as many in each year as the village is thought to have had. "
    "Today's lakes are OpenStreetMap's; the lakes made again from wet meadows and the pits dug for gravel and clay are water from their years. "
    "The kings' forests have their outlines from OpenStreetMap and stand in every age, and the other woods of today are taken to be planted "
    "after the forest law of 1805. Roads that are asphalt today are earth before 1930, and roundabouts are taken to be no older than 1975."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates. "
    "Most of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "The farms of the villages are placed by rule along today's roads, and how many each village had in a year is an estimate. "
    "Streets that are gone are missing. The edges of the town before 1900 are drawn by hand from today's streets and published histories and "
    "can be wrong by a hundred metres, and the edges of the old forests by several hundred. The ground is today's, estimated from a model of roofs and treetops."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def hillerod(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HILLEROD):
        return [_hillerod(record, data_dir, data_dir / "web" / release)]


def _hillerod(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_denmark.SOURCE_ID, osm_denmark.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["growth"] = fabric.as_areas(geography["growth"])
    forests = _forests(geography, features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lakes, green, fields = city.land(features)
    sea = shores.sea(features, lakes, surface)
    water = petersburg_waters.today(features, lakes, sea).simplify(1.0)
    bare = terrain.bare(surface, water)
    ages = petersburg_waters.waters(geography, features, water, lakes)
    dry = Dry(ages)
    closed = water.buffer(4)
    # Today's houses and the houses before them take a minute each, so forked copies of this process make them beside the rest.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_villages = making.submit(_today), making.submit(_villages)
    earlier = shores.write(folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    # The villages' fields of each age, from today's farmland around them (city/fields.py).
    farmed = city_fields.write(folder, geography, fields)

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
    parks = shapely.union_all([place.area(g["area"]) for g in geography["gardens"]] or [shapely.Polygon()])
    old = fabric.lined(features, geography, closed, parks, standing)
    old = landmarks.cleared(old, [*taken, *squares, *strips])
    farms = made_villages.result()
    making.shutdown()
    SHARED.clear()
    before = landmarks.replaced(landmarks.cleared(farms, [*taken, *squares, *strips]), [*old, *standing])
    houses = [*standing, *old, *before]
    ground.write_cover(folder / "cover.webp", paving(houses), squares, later=1000, gaps=GAPS)

    # A road takes its year from the houses along it, those before today's too; the roads between the villages are old.
    middles = np.array([b.shape.centroid.coords[0] for b in houses])
    starts = np.array([b.start for b in houses])
    # Roundabouts are of our time, so they are made apart from the rest and kept to after ROUNDABOUTS.
    near = cKDTree(middles)
    rounds = [f for f in features if f.tags.get("junction") in ("roundabout", "circular")]
    others = [f for f in features if f.tags.get("junction") not in ("roundabout", "circular")]
    roads = []
    for group, newest in ((others, None), (rounds, ROUNDABOUTS)):
        made = today.ways(group, shapely.prepared.prep(shapely.Polygon()), near, starts, rail_from=1864, old_from=1600,
                          motorways_from=1970, water=water.buffer(-3), tolerance=2.4, earliest=1000)
        roads += [dict(r, **{"from": max(r["from"], newest)}) if newest and r["surface"] != "rail" else r for r in made]
    lanes = today.ways(fabric.lanes(features, geography), shapely.prepared.prep(shapely.Polygon()), near, starts, rail_from=1864,
                       old_from=1600, motorways_from=1970, water=water.buffer(-3), tolerance=2.4, earliest=1000)
    roads = (fabric.road_years(roads, geography, near, forests) + fabric.lane_surfaces(fabric.road_years(fabric.old_lanes(lanes, geography), geography, near, forests))
             + fabric.drawn_railways(geography))
    avenues = [(place.line(a["points"]), place.year(a["from"])) for a in geography["avenues"]]
    woods = shared_trees.Woods()
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), dry, fields, shapely.union_all([shape for shape, _, _ in taken]), woods)
    tiles = write(folder / "tiles", houses, planted, heights, woods.stands())

    parts = {
        "names": NAMES, "sea": False, "shores": earlier,
        "tiles": tiles, "fields": farmed, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Hillerød", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(old):,} along the streets, {len(before):,} in the villages, {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _forests(geography: dict, features: list) -> shapely.Geometry:
    """The kings' forests with their outlines from OpenStreetMap (`osm`) as `shape`, and all of them as one."""
    ids = {i for f in geography["forests"] for i in f.get("osm", [])}
    found: dict[str, list] = {}
    for f in features:
        if f.id in ids and f.shape.geom_type.endswith("Polygon"):
            found.setdefault(f.id, []).append(place.plane(f.shape))
    for forest in geography["forests"]:
        if "osm" in forest:
            missing = [i for i in forest["osm"] if i not in found]
            if missing:
                raise ValueError(f"{forest['name']}: {missing} not in OpenStreetMap")
            forest["shape"] = shapely.union_all([shape for i in forest["osm"] for shape in found[i]])
        else:
            forest["shape"] = place.area(forest["area"])
    return shapely.union_all([f["shape"] for f in geography["forests"]])


def _today() -> list:
    rows = modern.outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["features"], SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _villages() -> list:
    return fabric.villages(SHARED["geography"], SHARED["features"], SHARED["closed"], SHARED["dry"])


STEPS = {"city": hillerod}
