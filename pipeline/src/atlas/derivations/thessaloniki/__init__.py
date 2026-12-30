"""Thessaloniki from the village on the mound of Toumba to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, streets and shores and the quarters of each age are written in
content/thessaloniki. The bay in the west, which the rivers filled, the dug harbour that silted up and the quays built into
the sea are its `shores` (alexandria/waters.py). The houses before ours are in fabric.py, today's in modern.py, and the
trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Changes, Wet, on_land, raised, today as todays_water, write as write_waters
from atlas.derivations.city import ground, landmarks, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.corinth.trees import orchards
from atlas.derivations.thessaloniki import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1870
# The codes of the older cover start before the first village and have steps of 16 years, so that they reach today.
OLD_YEARS = (-2010, 16)
# Water lies at the sea's height below this many metres of ground.
SEA_BELOW = 2.5
# How many metres the quay lies over the sea.
QUAY = 3.0
# The middle of the mound of Toumba, and how far it reaches in metres.
TOUMBA, MOUND = (40.6184, 22.9715), 90
# Country houses: when they began and ended, how many, and the length of their sides.
FARMS = (((-560, -330, -200, -60), 90, (10, 17)), ((-60, 200, 270, 590), 150, (12, 26)), ((900, 1100, 1190, 1400), 60, (8, 14)), ((1500, 1750, 1880, 1925), 110, (9, 20)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the "
    "rest is a plain reconstruction. The walls that stand follow OpenStreetMap. The parts that were pulled down, the sea walls and the dug "
    "harbour follow the published plans of Georgios Velenis and of Adolf Struck, and the shore before the quay Antonio Vitali's plan of 1871. "
    "The Roman streets are laid out by rule in blocks of 102 by 58.5 metres. The streets of the lower town before 1917 are traced from "
    "Struck's plan of 1905, and the ground that burned in 1917 from the plan of the commission of that year. The older shores of the bay in "
    "the west are drawn by hand after the borings of Matthieu Ghilardi and others. Today's buildings are OpenStreetMap's outlines. They take their year "
    "from hand-drawn outlines of the growing city and from the growth of the built-up ground since 1975, and their height from their floors "
    "where the map has them. Earlier houses are laid out by rule in areas drawn by hand, as many in each century as each is thought to have "
    "had. Trees before today are laid out by chance."
)
UNCERTAINTY = (
    "Every house before about 1920 is an estimate, and so is the year of most later ones: no single one is evidence of a house in that place. Where Therma lay is not known. How "
    "large Cassander's city was is debated: an older view gives it the whole ground of the later walls, and this one, after walls found since "
    "1989, a walled upper town that grew down to the sea in two centuries. The shape of Constantine's harbour, when it silted up, the sea walls and the shores before 1850 "
    "are estimates, and the shore in the west can be wrong by a kilometre or more. The sea stands at today's height in every age. The "
    "hippodrome, the harbour side of the palace and many churches and synagogues that are gone stand only roughly in their places. The "
    "Hellenistic walls and the first Roman ones are drawn on the line of those that stand. The ground is "
    "estimated from a model of the surface."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space "
    "GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A (European Commission, "
    "JRC, CC BY 4.0)"
)


def thessaloniki(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.THESSALONIKI):
        return [_thessaloniki(record, data_dir, data_dir / "web" / release)]


def mound(bare: ground.Ground, surface: ground.Ground) -> ground.Ground:
    """The bare ground with the mound of Toumba as high as it is. The model of bare ground takes it for a large building."""
    middle = place.spot(TOUMBA)
    grids = []
    for grid, seen, half in ((bare.all, surface.all, place.HALF), (bare.inner, surface.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        share = np.clip((MOUND + 40 - np.hypot(x - middle[0], y - middle[1])) / 40, 0, 1)
        grids.append(np.where(share > 0, grid + share * np.maximum(np.nan_to_num(seen) - grid, 0), grid))
    return ground.Ground(*grids, bare.fine)


def quay(heights: ground.Ground, streets: list[dict], water: BaseGeometry) -> ground.Ground:
    """The ground with the land along the quay level, which the model of heights lets slope into the sea."""
    strip = shapely.union_all([place.line(s["points"]) for s in streets if s["name"] == "Quay"]).buffer(22, cap_style="flat").difference(water.buffer(-3))
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        inside = shapely.contains_xy(strip, x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(inside, QUAY, grid))
    return ground.Ground(*grids, heights.fine)


def sea_of(waters: shores.Waters, year: int) -> BaseGeometry:
    """The water of a year."""
    return next((water for until, water in waters.ages if year < until), waters.today)


def dry(streets: list[dict], waters: shores.Waters) -> list[dict]:
    """The streets of the past for the index, without what lay in the sea in the middle of their time."""
    out = []
    for street in streets:
        first, last = place.year(street["from"]), place.year(street["to"])
        out += city.streets([street], waters.today if last >= place.NOW else sea_of(waters, (first + last) // 2).union(waters.today))
    return out


def _thessaloniki(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, surface)
    lakes, whole = todays_water(features, inland, sea)
    changes = Changes(whole, geography["shores"])
    waters = changes.waters()
    wet = Wet(waters)
    heights = raised(mound(terrain.bare(surface, shapely.union_all([sea, *lakes])), surface), changes.sunk())
    heights = quay(heights, geography["streets"], waters.today)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(waters.today)) if part.area > 300]
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    lines = landmarks.lines(geography, features, heights, waters.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    # The Roman streets stop at the large buildings of their time.
    large = shapely.union_all([shape for shape, a, b in taken if a <= 310 < b and shape.area > 250]).buffer(1)
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    grids, lanes = fabric.grids(geography), fabric.lanes(features, geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, waters), [*taken, *strips])
    old = fabric.towns(geography, [*geography["streets"], *grids, *lanes], heights)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    sunk = shapely.union_all([water for _, water in waters.ages] + [waters.today])
    countryside = quarters.farms(sunk, town, FARMS)
    graves = fabric.graves(geography, [*geography["streets"], *lanes])
    made = on_land(landmarks.cleared([*old, *countryside, *graves, *fabric.villages(standing, geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    bare = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["bare"]]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *bare], later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    walled = shapely.prepared.prep(place.area(geography["walled"]))
    # The railway came in 1871, and the ring road in the 1980s. In the middle most wide streets are of the plan made after the fire.
    roads = today.ways(features, walled, cKDTree(middles), starts, rail_from=1871, old_from=1922, motorways_from=1985, water=sea.buffer(-3), tolerance=1.5, earliest=1900)
    drawn = dry([*geography["streets"], *lanes], waters) + city.streets(grids, large)
    planted = trees.plant(green, orchards(features), waters, houses + city.taken_land(taken), standing, town, geography, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*drawn, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Thessaloniki", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": thessaloniki}
