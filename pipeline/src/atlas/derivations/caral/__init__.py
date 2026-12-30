"""Caral and the settlements around it in the Supe valley, from before the first pyramids to the ruins, the digs and the farms of
today, for the map close up (atlas/derivations/city).

The buildings with their dates and sizes, the quarters, the neighbouring settlements and the stages are written by hand in
content/caral. The rivers and the valley's floor are in water.py, the ground under the mounds and the sunken plazas in mounds.py,
the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.caral import fabric, modern, mounds, trees, water
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.lima.fabric import countryside
from atlas.derivations.mexico_city.modern import fields
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_peru
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_peru.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before the Spanish belong to the ancient settlements. What was built later still stands or grew into today's villages.
LATER = 1535
# The codes of the older cover start before the first settlements and have steps of 19 years, so that they reach the Spanish.
OLD_YEARS = (-3210, 19)
# Before this year no road of the valley had asphalt, by estimate.
PAVED = 1960

METHOD = (
    "Landmarks are drawn from the excavators' measurements and descriptions as simple solids: platforms in terraces behind plastered walls, "
    "stairs up their fronts, rooms on top, and round plazas sunk into the ground. They stand where OpenStreetMap outlines them, and the mounds are "
    "taken out of the model of heights. Rooms and roofs on top are laid out by rule. Houses of poles and cane, and later of stone and clay, stand on lots "
    "in the quarters that the excavators describe, as many in each century as the estimates of the population allow. The valley's floor is the level ground "
    "little higher than the river. Rivers, roads and fields of today are OpenStreetMap's. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that Google's and Microsoft's programs drew from satellite pictures, with years from the growth of the built-up ground since 1975."
)
UNCERTAINTY = (
    "No single house is evidence of a house in that place. The order of building at Caral follows the excavators' periods, whose years rest on radiocarbon "
    "and differ between publications: a beginning about 3000 or about 2600 BCE, and an end between 2000 and 1800 BCE. How high each pyramid stood in "
    "each period, the colours of its walls in a given century, and what stood on top are estimates. Of the neighbouring settlements only parts are dug. Where the map has no outline "
    "of a building there, its place and shape are guesses, and its text says so. The course of the river, the fields, the woods and the huts of the centuries after "
    "Caral are estimates. The ground under the mounds is a slope drawn between the ground around them. The river is drawn as in its rainy months; for most of the year it is nearly dry. The years and heights of today's houses are estimates."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings (CC BY 4.0) and Microsoft; "
    "heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by "
    "the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def caral(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CARAL):
        return [_caral(record, data_dir, data_dir / "web" / release)]


def surfaced(way: dict) -> list[dict]:
    """A road with asphalt that is older than asphalt, as earth until then."""
    if way["surface"] != "asphalt" or way["from"] >= PAVED:
        return [way]
    return [{**way, "to": PAVED, "surface": "earth"}, {**way, "from": PAVED}]


def sealed(tags: dict[str, str]) -> bool:
    """Whether a road has asphalt. Where OpenStreetMap does not say so, only the larger roads and railways count."""
    if surface := tags.get("surface"):
        return surface in ("asphalt", "paved", "concrete")
    return tags.get("highway") != "tertiary"


def _areas(features: list[Feature], names: set[str]) -> dict:
    return {f.id: shapely.make_valid(place.plane(f.shape)) for f in features if f.id in names and f.shape.geom_type.endswith("Polygon")}


def _caral(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_peru.SOURCE_ID, osm_peru.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _, green, farmland = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    river = water.rivers(features)
    waters = water.Waters(river)
    wet = waters.before(waters.years[0])
    hills = _areas(features, set(geography["mounds"]))
    if missing := set(geography["mounds"]) - hills.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    heights = mounds.without(surface, list(hills.values()))
    valley = water.floor(heights, river)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", mounds.dug(heights, marks).inner)
    lines = landmarks.lines(geography, features, heights, river)
    earlier = shores.write(folder, waters)

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e} | set(geography["unclear"]), geography["ruins"])
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, waters), taken)
    ways = [place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]]
    closed = shapely.union_all([wet.buffer(5), *ways, *(place.area(a) for a in geography["open"])])
    settled = fabric.settlements(geography, closed)
    near = shapely.union_all([place.area(q["area"]) for q in geography["quarters_of_houses"]])
    farms = countryside(valley.difference(wet.buffer(15)), near, geography["farms"], seed=1589)
    before = landmarks.cleared([*settled, *farms], taken)
    open_walls = landmarks.cleared(fabric.laid_open(before, geography["excavated"]), taken)
    houses = [*standing, *landmarks.replaced(before, standing), *open_walls]
    ground.write_cover(folder / "cover.webp", [b for b in houses if b.kind != "roofless"], [], later=LATER, old_years=OLD_YEARS)
    # The fields on the desert plain, which pumps and a canal water in our time only, count as woods: the map shows those outside the valley in
    # our time and leaves the desert bare before.
    today_s = shapely.union_all([shapely.make_valid(f) for f in farmland])
    beyond = [p for p in place.polygons(today_s.difference(valley.buffer(5))) if p.area > 3_000]
    woods = [p for shape, _ in green for p in place.polygons(shape.difference(wet)) if p.area > 300]
    ground.write_land(folder / "land.webp", [river], [*woods, *beyond], fields(valley, river, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    def ways(which: list[Feature]) -> list[dict]:
        return today.ways(which, old, cKDTree(middles), starts, rail_from=1911, old_from=1880, motorways_from=1970, water=river.buffer(-2), tolerance=2.0, earliest=1935)

    roads = [part for way in ways([f for f in features if sealed(f.tags)]) for part in surfaced(way)]
    roads += [{**way, "surface": "earth"} for way in ways([f for f in features if not sealed(f.tags)])]
    planted = trees.plant(place.polygons(today_s.intersection(valley)), geography, valley, river, wet, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], river), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Caral", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": caral}
