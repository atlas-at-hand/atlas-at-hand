"""The city of Bruges, from the creek of the Romans to today, for the map close up (atlas/derivations/city).

Today's buildings come from OpenStreetMap, with years from the Flemish inventory of built heritage and heights from the
height model of Flanders (modern.py), which also gives the ground (ground_dhmv.py). The landmarks, the edge of the town in
each age, the walls and the waters that were dug, silted up and filled are written by hand in content/bruges. The water
through time is in waters.py, the houses before today's in fabric.py, and the trees in trees.py.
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
from atlas.derivations.amsterdam import bridges, strips
from atlas.derivations.amsterdam.fabric import farms
from atlas.derivations.bruges import fabric, ground_dhmv, modern, roads, trees, waters
from atlas.derivations.city import ground, landmarks, place, today
from atlas.derivations.city.buildings import write
from atlas.derivations.london import _along_names
from atlas.derivations.paris.fabric import villages
from atlas.derivations.tokyo import waters as tokyo_waters
from atlas.importers import dhmv, ghsl_built, onroerend_erfgoed, osm_belgium, osm_zeeland
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_belgium.SOURCE_ID, osm_zeeland.SOURCE_ID, dhmv.SOURCE_ID, onroerend_erfgoed.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "Bryggia", "until": 1100}, {"name": "Brugge", "until": 1385}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines from OpenStreetMap and their height and the slope of their roof from the height model of "
    "Flanders. Listed buildings take their years from the inventory of built heritage, which gives centuries or parts of them, often for a core and a later "
    "front. Other houses in the old town take a year by rule, and those outside it from satellites or from hand-drawn outlines of the first suburbs. Houses "
    "before today's stand on today's outlines from the year the town reached the place, of wood at first and later of brick. The creeks, the Zwin, the "
    "canals and the moats are drawn by hand for each year in which they changed. The ground is the height model's."
)
UNCERTAINTY = (
    "No house before today's is evidence of a house in that place: their sizes, looks and years are estimates, and the edges of the town before 1300 "
    "can be wrong by a hundred metres. The years of houses that are not listed are estimates too. The creeks before 1300 follow traces in today's ground "
    "and can be wrong by several hundred metres, and the width of the Zwin in each century is an estimate. The course of the first wall between the "
    "Smedenrei and the church of Our Lady is not known. The canals of the old town are drawn a few metres wider than they are."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights: Digitaal Hoogtemodel Vlaanderen II, Digitaal Vlaanderen (Gratis Open Data Licentie Vlaanderen); "
    "years of listed buildings: Inventaris Onroerend Erfgoed, agentschap Onroerend Erfgoed (Gratis Open Data Licentie Vlaanderen); "
    "GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)
# Canals with a row of poplars on each side.
POPLARS = ("Damse Vaart", "Kanaal van Brugge naar Sluis", "Leopoldkanaal", "Schipdonkkanaal")


def bruges(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    collecting = gc.isenabled()
    gc.disable()
    try:
        with place.visit(place.BRUGES):
            return [_bruges(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.unfreeze()
        if collecting:
            gc.enable()


def _bruges(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_belgium.SOURCE_ID, osm_belgium.FILE)
    # The extracts end at the border, which crosses the square. What crosses it is in both.
    known = {f.id for f in features}
    features = [*features, *(f for f in city.osm(data_dir, osm_zeeland.SOURCE_ID, osm_zeeland.FILE) if f.id not in known)]
    geography, entries = place.content("geography"), place.content("landmarks")
    country_roads = roads.country(features, geography)
    lanes = [*_along_names(geography["streets"], features), *roads.town(features, geography), *country_roads]
    inland, green, fields = city.land(features)
    heights = ground_dhmv.heights(data_dir)
    water, narrow = waters.today(features, inland, geography, heights)
    water_ages = waters.waters(features, geography, water)
    earlier = tokyo_waters.write(folder, water_ages)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = [*landmarks.lines({**geography, "bridges": []}, features, heights, water), *bridges.lines(geography, features, heights, water_ages)]
    walls = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    found = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    modern.measure(found, data_dir)
    modern.date(found, data_dir, geography)
    standing = landmarks.cleared(modern.buildings(found, geography), [*taken, *squares])
    closed = shapely.union_all([water, *(place.area(a) for a in geography["closed"])])
    old = [*fabric.before(found, geography, closed), *fabric.lost(geography, water)]
    old = landmarks.cleared(old, [*taken, *squares, *walls])
    spots = np.array([[h.x, h.y] for h in found if h.start < 1900])
    around = villages(geography["villages"], spots, water)
    farm_lines = [(place.line(r["points"]), max(place.year(r["from"]) + 40, geography["farms_from"]), place.NOW) for r in country_roads]
    near = [shapely.Point(place.spot(v["at"])).buffer(v["radius"]) for v in geography["villages"]]
    town = shapely.union_all([place.area(a) for g in geography["growth"][:6] for a in g["areas"]]).buffer(120)
    country = farms(farm_lines, shapely.union_all([water, town, *near]))
    before = landmarks.replaced(landmarks.cleared([*around, *country], [*taken, *squares, *walls]), [*old, *standing])
    # Nothing stands in the water of its time.
    houses = tokyo_waters.on_land(water_ages, [*standing, *old, *before])
    ground.write_cover(folder / "cover.webp", houses, squares, later=1000)
    cut = strips.strips(fields, strips.ditches(features, narrow))
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields, strips=cut)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    ways = today.ways(features, shapely.prepared.prep(town), cKDTree(middles), starts, rail_from=1838, old_from=1700, motorways_from=1956,
                       water=water.buffer(-3), tolerance=2.0, earliest=1780)
    burg = place.spot(waters.BURG)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 6) for r in ways if r["width"] in (13, 11) and np.hypot(*np.subtract(r["points"][0], burg)) < 5000]
    canals = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "canal" and f.tags.get("name") in POPLARS]
    planted = tokyo_waters.trees_on_land(water_ages, trees.plant(green, avenues, canals, geography, water_ages, houses + city.taken_land(taken)))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "shores": earlier(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(lanes, water_ages.before(1700)), *ways],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Bruges", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} in villages and farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


# Water on ground higher than this many metres stays at its own height, as the Reie above the town and its canals do.
SEA_BELOW = 1.2

STEPS = {"city": bruges}
