"""Chan Chan and Trujillo, from the first fishing villages of the Moche valley to today, for the map close up
(atlas/derivations/city).

The palaces, huacas, churches and houses with their dates and sizes, the quarters, villages, fields and walls through time
are written by hand in content/chan_chan. The sea and the river are in water.py, the houses before ours in fabric.py, and
today's in modern.py. The watered valley and the trees are made as Lima's are.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.chan_chan import fabric, modern, water
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.lima import trees
from atlas.derivations.mexico_city.modern import fields
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_peru
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_peru.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Moche valley", "until": 900}, {"name": "Chan Chan", "until": 1535}, {"name": "Trujillo", "until": 1986}, {"name": "Trujillo and Chan Chan", "until": place.NOW}]
# Houses from before the Spanish belong to Chan Chan and the villages of the valley. What was built later still stands or
# grew into today's city.
LATER = 1535
# Around when the streets got asphalt; before that they were earth.
ASPHALT = 1930
# The codes of the older cover start in 1560 BCE and have steps of 14 years.
OLD_YEARS = (-1560, 14)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest "
    "is a plain reconstruction. The palaces of Chan Chan stand on their outlines in OpenStreetMap or on a published plan, and have the parts that all of "
    "them share: courts, small rooms in the shape of a U, rows of stores, a burial platform and a walk-in well, laid out by rule and not as each was dug. "
    "The ground is estimated from Copernicus's model of the surface at 30 metres, with the sea at 0. Today's buildings are the outlines of Overture Maps, "
    "which joins OpenStreetMap's with those that computers drew from pictures taken from the air. They take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. "
    "Earlier houses are laid out by rule, as many in each age as a quarter is thought to have had. The old course of the river, the quarters, the walls, "
    "the canals, the sunken fields and the land that the canals watered are drawn by hand."
)
UNCERTAINTY = (
    "The order and the years of the palaces of Chan Chan are debated. The older reckoning, by the shapes of their bricks, has them follow one another from "
    "about 850 or 900 to 1470, and is drawn here. Newer datings put the first of them after 1100 and have several in use at once. No single house before "
    "1950 is evidence of a house in that place. The quarters of craftspeople between the palaces are known from small digs and pictures from the air, so "
    "how far they reached and how full they were in each century is a guess, as are the places and sizes of the villages. The huacas have lost their shape, "
    "and the heights of many are guesses. How full Spanish Trujillo was in each century is an estimate, as are the trace of its oval wall, with its "
    "bastions, and the course of the river before 1605. The watered valley is drawn as wide in every age, though it grew with the canals and shrank "
    "after them. The ground is today's, estimated from a model of roofs, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def chan_chan(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CHAN_CHAN):
        return [_chan_chan(record, data_dir, data_dir / "web" / release)]


def surfaced(way: dict) -> list[dict]:
    """A street of today that is older than asphalt, as earth until then."""
    if way["surface"] != "asphalt" or way["from"] >= ASPHALT:
        return [way]
    return [{**way, "to": ASPHALT, "surface": "earth"}, {**way, "from": ASPHALT}]


def _chan_chan(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_peru.SOURCE_ID, osm_peru.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    sea = shores.sea(features, inland, surface)
    moche = water.river(features)
    waters = water.waters(sea, moche, geography["courses"])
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
    lines = landmarks.lines(geography, features, heights, moche)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography["ruins"])
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, waters), [*taken, *squares, *strips])

    wet = waters.before(waters.years[0]).union(waters.before(place.NOW)).buffer(4)
    roads_ = [place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]]
    sunken = [place.area(f["area"]) for f in geography["sunken"]]
    closed = shapely.union_all([wet, *roads_, *sunken])
    towns = fabric.towns(geography, features, closed, [{**g, "area": g.get("area") or _corners(outlined(g))} for g in geography["gardens"]])
    barrios = fabric.barrios(geography, closed)
    settled = [place.area(t["area"]) for key in ("towns", "barrios") for t in geography[key]]
    villages = fabric.villages(geography, shapely.union_all([closed, *settled]))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    valley = water.irrigated(heights, place.area(geography["valley"]["area"]), waters.today, *geography["valley"]["limits"])
    valley = shapely.union_all([valley.difference(shapely.union_all([place.area(d) for d in geography["valley"]["dry"]])), *sunken])
    near = shapely.union_all([*settled, *(shapely.Point(place.spot(v["at"])).buffer(max(v["size"]) / 2) for v in geography["villages"])])
    farms = fabric.countryside(valley, near, geography["farms"])
    before = landmarks.cleared([*towns, *barrios, *villages, *farms], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [waters.today], [s for s, _ in green], fields(valley, waters.today, standing), valley=[valley.intersection(window)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1875, old_from=1540, motorways_from=1965,
                       water=waters.today.buffer(-3), tolerance=2.0)
    roads = [part for way in roads for part in surfaced(way)]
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
    product = city.publish(root, records, parts, title="Chan Chan", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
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


STEPS = {"city": chan_chan}
