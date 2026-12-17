"""The city of Amsterdam, from the peat bog by the IJ to today, for the map close up (atlas/derivations/city).

Today's buildings come from OpenStreetMap with their years from the national register of buildings and their heights
from the 3D BAG (modern.py), the ground from AHN, the national height model. The landmarks, the edge of the town in each
age, the land won from the IJ, the lakes that were drained and the canals that were dug and filled are written by hand in
content/amsterdam. The water through time is in waters.py, the houses before today's in fabric.py, and the strips of the
polders in strips.py.
"""

from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.amsterdam import (
    bridges,
    fabric,
    ground_ahn,
    modern,
    strips,
    trees,
    waters,
)
from atlas.derivations.city import ground, landmarks, place, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.london import _along_names
from atlas.derivations.paris.fabric import villages
from atlas.derivations.tokyo import waters as tokyo_waters
from atlas.importers import ahn, bag3d, osm_netherlands
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_netherlands.SOURCE_ID, bag3d.SOURCE_ID, ahn.SOURCE_ID)
NAMES = [{"name": "Amstelredam", "until": 1500}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines from OpenStreetMap, their year of construction from the national register of "
    "buildings (BAG) and their height and kind of roof from the 3D BAG. Houses before today's stand on today's outlines, cut into lots where a later "
    "building took several, from the year the town reached the place, which is drawn by hand for about fifteen dates. Until the 15th century they are "
    "of wood, later of brick. The fires of 1421 and 1452 end the houses in their areas. Quarters that were cleared and the farms along the dikes are laid "
    "out by rule. The shore of the IJ, the lakes, the canals and the land won from the water are drawn by hand for each year in which they changed. "
    "Today's ditches cut the polders into strips. The ground is AHN's."
)
UNCERTAINTY = (
    "No house before today's is evidence of a house in that place: their sizes, looks and years are estimates, and the edges of the town before 1600 "
    "can be wrong by a hundred metres. The register's years of old houses are often round, and some are guesses. The shores of the IJ and of the lakes "
    "before 1850, and the canals that were filled, can be wrong by fifty to a few hundred metres. The ditches are today's, and older ones ran "
    "differently in places. The ground is today's: the old town has been raised by several metres since the 13th century, and the peat around it has sunk."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); years of buildings: Basisregistratie Adressen en Gebouwen (Kadaster, CC0); heights: © 3DBAG by "
    "tudelft3d and 3DGI (CC BY 4.0), changed; ground: Actueel Hoogtebestand Nederland (AHN5, CC0)"
)


def amsterdam(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    collecting = gc.isenabled()
    gc.disable()
    try:
        with place.visit(place.AMSTERDAM):
            return [_amsterdam(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.unfreeze()
        if collecting:
            gc.enable()


def _amsterdam(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_netherlands.SOURCE_ID, osm_netherlands.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["streets"] = _along_names(geography["streets"], features)
    inland, green, fields = city.land(features)
    water, narrow = waters.today(inland)
    water_ages = waters.waters(features, geography, water)
    earlier = tokyo_waters.write(folder, water_ages)
    heights = ground_ahn.heights(data_dir)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = [*landmarks.lines({**geography, "bridges": []}, features, heights, water), *bridges.lines(geography, features, heights, water_ages)]
    strips_ = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, bag3d.measured(data_dir))
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    growth = Growth(geography["growth"], np.random.default_rng(1275), before=40)
    fires = fabric.Fires.read(geography["burned"])
    first = water_ages.before(water_ages.years[0])
    closed = shapely.union_all([water, *(place.area(a) for a in geography.get("closed", []))])
    old = fabric.before(found, growth, fires, closed)
    old += fabric.lost(geography, closed)
    old = landmarks.cleared(old, [*taken, *squares, *strips_])
    spots = np.array([[h.x, h.y] for h in found if h.start < 1900])
    around = villages(geography["villages"], spots, water)
    farm_lines = [(place.line(f["points"]), place.year(f["from"]), place.year(f["to"])) for f in _along_names(geography["farms"], features)]
    farms = fabric.farms(farm_lines, shapely.union_all([water, *(shapely.Point(place.spot(v["at"])).buffer(v["radius"]) for v in geography["villages"])]))
    before = landmarks.replaced(landmarks.cleared([*around, *farms], [*taken, *squares, *strips_]), [*old, *standing])
    # Nothing stands in the water of its time.
    houses = tokyo_waters.on_land(water_ages, [*standing, *old, *before])
    ground.write_cover(folder / "cover.webp", houses, squares, later=1000)
    cut = strips.strips(fields, strips.ditches(features, narrow))
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields, strips=cut)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1700 for a in g.get("areas", [])]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1843, old_from=1700, motorways_from=1965, water=water.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = tokyo_waters.trees_on_land(water_ages, trees.plant(green, avenues, geography, water_ages, houses + city.taken_land(taken)))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Amsterdam", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} in villages and farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": amsterdam}
