"""New York, from Mannahatta of the Lenape to today, for the map close up (atlas/derivations/city).

Today's buildings in the five boroughs are the city's own outlines with their years and heights, and across the Hudson
OpenStreetMap's (modern.py). The ground is USGS 3DEP's (ground_3dep.py). The landmarks, the land won from the rivers,
the waters that were dug and filled, the growth of the town, the fires, the villages and the quarters that were cleared
are written by hand in content/new_york. The water through time is drawn as Tokyo's (tokyo/waters.py), the houses before
today's in fabric.py, and the trees in trees.py.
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
from atlas.derivations.city import ground, landmarks, place, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.quarters import farms
from atlas.derivations.new_york import fabric, ground_3dep, modern, trees
from atlas.derivations.new_york.growth import Growth
from atlas.derivations.tokyo import waters
from atlas.importers import ghsl_built, ghsl_height, nyc_buildings, osm_new_york, usgs_3dep_new_york
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_new_york.SOURCE_ID, nyc_buildings.SOURCE_ID, usgs_3dep_new_york.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Mannahatta", "until": 1625}, {"name": "New Amsterdam", "until": 1664}, {"name": "New York", "until": 1673},
         {"name": "New Orange", "until": 1674}, {"name": "New York", "until": place.NOW}]
# The pictures of the water until each of these years. The last is today's, because 3DEP's ground over the water of the
# harbour lies above the sea in places, where the map would draw land.
AGES = (1626, 1677, 1700, 1790, 1795, 1811, 1815, 1842, 1850, 1858, 1862, 1870, 1880, 1885, 1895, 1900, 1912,
        1931, 1940, 1976, place.NOW + 1)
# Houses that began before this year belong to the older cover.
LATER = 1800

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings in the five boroughs have the city's own outlines, with the year each was finished and the height of "
    "its roof; across the Hudson they are OpenStreetMap's, with their year from the growth of the towns or from satellites. Houses before today's "
    "stand on today's outlines, cut into lots where a later building took several, from the year the town reached the place, which is drawn by hand "
    "for 13 dates. Between two dates the town reached a place first along the old roads and avenues, and later towards its new edge and in blocks "
    "that stayed open for a while (growth.py). Each lot is rebuilt every 50 to 110 years in the style of its time, and the fires of 1776, 1835 "
    "and 1845 end the houses in their areas. The villages, the Lenape's settlements, the farms and the quarters that were cleared are laid out by rule. The shores, the land won from "
    "the water, the ponds and the canals are drawn by hand for each year in which they changed. The ground is USGS 3DEP's."
)
UNCERTAINTY = (
    "No house before today's is evidence of a house in that place: their sizes, looks and years are estimates, and the edges of the town before 1850 "
    "can be wrong by a hundred metres. The city's years for buildings before 2002 come from the tax roll and are accurate to a decade at best; many "
    "are round, and old houses often carry 1899 or 1900, which the map spreads over the decades before, or over the years after the town reached "
    "the place where it came after 1895. The shores before 1850 can be wrong by fifty to a few hundred metres, and the villages, the Lenape's settlements and the forest are placed and sized by guess. The ground is today's: the "
    "hills of Lower Manhattan were cut down and its valleys filled from the 18th century on."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings of the five boroughs: City of New York, Office of Technology and Innovation (NYC Open Data); "
    "ground: U.S. Geological Survey, 3D Elevation Program; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def new_york(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    collecting = gc.isenabled()
    gc.disable()
    try:
        with place.visit(place.NEW_YORK):
            return [_new_york(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.unfreeze()
        if collecting:
            gc.enable()


def _features(data_dir: Path) -> tuple[list, list]:
    """All of OpenStreetMap around the city once, and the buildings of New Jersey, which the city's register leaves out."""
    york, jersey = (city.osm(data_dir, osm_new_york.SOURCE_ID, name) for name in osm_new_york.FILES)
    seen = {f.id for f in york}
    extra = [f for f in jersey if f.id not in seen]
    return [*york, *extra], [f for f in extra if "building" in f.tags]


def _across(jersey: list, registered: list) -> list:
    """New Jersey's buildings without those that the extract holds across the state line, in the city's register."""
    tree = shapely.STRtree([r.shape for r in registered])
    out = []
    for f in jersey:
        middle = place.plane(f.shape).centroid
        if not len(tree.query(middle, predicate="intersects")):
            out.append(f)
    return out


def _outlined(entries: list[dict], features: list) -> None:
    """Gives entries that name an outline of OpenStreetMap (`osm`) its area, in latitude and longitude."""
    wanted = {e["osm"] for e in entries if "osm" in e}
    found = {f.id: f.shape for f in features if f.id in wanted}
    for entry in entries:
        if "osm" in entry:
            shape = max(place.polygons(found[entry["osm"]]), key=lambda p: p.area)
            entry["area"] = [[y, x] for x, y in shape.exterior.coords[:-1]]


def _dry(roads: list[dict], water_ages) -> list[dict]:
    """Streets begin only once the water of their time has left their line, as across the Collect until 1811."""
    lines = np.array([shapely.LineString(r["points"]) for r in roads], dtype=object)
    starts = np.array([r["from"] for r in roads])
    open_ = np.ones(len(roads), bool)
    for until, water in water_ages.ages:
        shapely.prepare(water)
        ask = np.flatnonzero(open_ & (starts < until))
        wet = ask[shapely.intersects(water, lines[ask])]
        wet = wet[shapely.length(shapely.intersection(lines[wet], water)) > 15]
        starts[wet] = until
        open_[np.setdiff1d(ask, wet)] = False
    for road, start in zip(roads, starts.tolist(), strict=True):
        road["from"] = start
    return [r for r in roads if r["from"] < r.get("to", place.NOW + 1)]


def _new_york(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features, jersey = _features(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    heights = ground_3dep.heights(data_dir)
    _, water = waters.today(features, inland, heights)
    water_ages = waters.waters(features, geography, water, AGES)
    earlier = waters.write(folder, water_ages)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    strips += [(place.area(k["area"]), place.year(k["from"]), place.year(k["to"])) for k in geography["kept"]]

    # The first houses of New Amsterdam went up in 1624 and 1625.
    growth = Growth(geography["growth"], geography["streets"], features, before=2)
    found = modern.houses(data_dir, _across(jersey, modern.registered(data_dir)), growth)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    _outlined(geography["lost"], features)
    lost = shapely.union_all([place.area(q["area"]) for q in geography["lost"]])
    fires = fabric.Fires.read(geography["burned"])
    commerce = [(place.year(c["from"]), place.area(c["area"])) for c in geography["commerce"]]
    closed = shapely.union_all([water, *(place.area(a) for a in geography["closed"])])
    # The lots of cleared quarters hold their own houses, so today's buildings there have none before them.
    old = fabric.before(found, growth, fires, closed.union(lost), commerce)
    old += fabric.lost(geography, closed, commerce)
    old = landmarks.cleared(old, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1767 for a in g.get("areas", [])])
    country = fabric.villages(geography["villages"], closed)
    country += farms(water_ages.before(1700), town, (((1640, 1700, 1780, 1860), 520, (8, 14)), ((1700, 1800, 1840, 1910), 420, (9, 16))), seed=1640)
    before = landmarks.replaced(landmarks.cleared(country, [*taken, *squares, *strips]), [*old, *standing])
    # Nothing stands in the water of its time.
    houses = waters.on_land(water_ages, [*standing, *old, *before])
    # Only narrow gaps are paved, so that the ground between the scattered houses at the edge of the town stays green.
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, gaps=6)
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)

    middles = shapely.get_coordinates(shapely.centroid([b.shape for b in standing]))
    starts = np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1800 for a in g.get("areas", [])]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1835, old_from=1800, motorways_from=1940, water=water.buffer(-3),
                       tolerance=2.0, earliest=1811)
    roads = _dry(roads, water_ages)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 5) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, avenues, growth, geography["gardens"], water_ages, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="New York", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} in villages and farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": new_york}
