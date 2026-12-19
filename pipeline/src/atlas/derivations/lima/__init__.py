"""Lima and Callao, from the first temples of the Rímac valley to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the land won from the sea, the quarters, villages and walls through time, the canals and
the watered valley are written by hand in content/lima. The sea and the Rímac are in water.py, the houses before ours in
fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.lima import fabric, modern, trees, water
from atlas.derivations.mexico_city.modern import fields
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_peru
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_peru.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Rímac valley", "until": 1535}, {"name": "Ciudad de los Reyes", "until": 1560}]
# Houses from before the Spanish belong to the villages of the valley. What was built later still stands or grew into
# today's city.
LATER = 1535
# The codes of the older cover start in 1810 BCE and have steps of 14 years, to reach 1760.
OLD_YEARS = (-1810, 14)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest "
    "is a plain reconstruction. The ground is estimated from Copernicus's model of the surface at 30 metres, with the sea at 0. Today's buildings "
    "are the outlines of Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite pictures. They take their height "
    "from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from "
    "hand-drawn outlines of the older city. Earlier houses are laid out by rule between today's streets, as many in each age as a quarter is "
    "thought to have had: compounds of adobe in the villages before the Spanish, and houses around patios after them. The old coast, the walls, "
    "the canals and the land the canals watered are drawn by hand."
)
UNCERTAINTY = (
    "No single house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The villages of the valley before the Spanish are known from the huacas, a few excavations and the chroniclers, so their places, sizes "
    "and years are guesses. The huacas are drawn as stepped platforms of adobe; most have lost their shape, and many were levelled before "
    "anyone measured them. How full each quarter of the Spanish city was in each century is an estimate, as are the trace of the wall of 1687, "
    "the wider bed of the Rímac before it was walled, and the years in which the port and the beaches were won from the sea. The ground is "
    "today's, estimated from a model of roofs, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def lima(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LIMA):
        return [_lima(record, data_dir, data_dir / "web" / release)]


def _lima(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_peru.SOURCE_ID, osm_peru.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    sea = shores.sea(features, inland, surface)
    rimac = water.river(features)
    waters = water.waters(sea, rimac, geography["fills"])
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(waters.today)) if part.area > 300]
    heights = water.sea_level(terrain.bare(surface, sea), sea)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    outlined = _outlines(features, geography)
    squares = [(outlined(s), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, rimac)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, waters), [*taken, *squares, *strips])

    wet = waters.before(waters.years[0]).buffer(4)
    closed = shapely.union_all([wet, *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    towns = fabric.towns(geography, features, closed, [{**g, "area": g.get("area") or _corners(outlined(g))} for g in geography["gardens"]])
    villages = fabric.villages(geography, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    valley = water.irrigated(heights, place.area(geography["valley"]["area"]), waters.today, *geography["valley"]["limits"])
    near = shapely.union_all([*(place.area(t["area"]) for t in geography["towns"]), *(shapely.Point(place.spot(v["at"])).buffer(max(v["size"]) / 2) for v in geography["villages"])])
    farms = fabric.countryside(valley, near, geography["farms"])
    before = landmarks.cleared([*towns, *villages, *farms], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [waters.today], [s for s, _ in green], fields(valley, waters.today, standing), valley=[valley.intersection(window)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1870, old_from=1550, motorways_from=1965,
                       water=waters.today.buffer(-3), tolerance=2.0)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := waters.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 2)
    avenues = [(place.line(a["points"]), place.year(a["from"])) for a in geography["avenues"]]
    gardens = [{**g, "shape": outlined(g)} for g in geography["gardens"]]
    planted = trees.plant(green, avenues, gardens, geography["canals"], valley, wet, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], waters.today), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Lima", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _outlines(features: list, geography: dict):
    """The shape of an entry: OpenStreetMap's outline where it names one with `osm`, else its hand-drawn `area`."""
    wanted = {e["osm"] for key in ("squares", "gardens") for e in geography[key] if "osm" in e}
    found = {f.id: shapely.make_valid(place.plane(f.shape)) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - found.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    return lambda entry: found[entry["osm"]] if "osm" in entry else place.area(entry["area"])


def _corners(shape) -> list[list[float]]:
    """An outline as hand-written [latitude, longitude] corners."""
    part = max(place.polygons(shape), key=lambda p: p.area)
    lon, lat = place.to_globe(*np.array(part.exterior.coords)[:-1].T)
    return [[float(a), float(b)] for a, b in zip(lat, lon, strict=True)]


STEPS = {"city": lima}
