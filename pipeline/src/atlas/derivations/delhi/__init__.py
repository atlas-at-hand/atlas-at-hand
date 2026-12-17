"""The cities of Delhi, from the first settlement at Indraprastha to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the Yamuna's old courses, the tanks and the quarters through time are written by hand
in content/delhi. The river is in river.py, the houses before ours in fabric.py, the palace in the Red Fort in
palace.py, and today's houses in modern.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry, relief
from atlas.derivations.city import (
    ground,
    landmarks,
    lots,
    place,
    shores,
    terrain,
    today,
)
from atlas.derivations.city.buildings import write
from atlas.derivations.delhi import fabric, modern, mosques, palace, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_india
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_india.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Delhi's cities were left one after another, so nearly all houses before today's keep the year they ended in, with
# the codes of the older cover. Those from this year on still stand.
LATER = 1800
# The codes of the older cover start in 1010 BCE and have steps of 12 years, to reach today.
OLD_YEARS = (-1010, 12)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Walls that stand are OpenStreetMap's, and the lost ones are drawn by hand. Today's buildings are "
    "the outlines of Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite pictures. They take their height "
    "from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or "
    "from hand-drawn outlines of the older city. Earlier houses are laid out by rule between today's lanes, as many in each century as a quarter "
    "is thought to have had. The Yamuna's earlier courses and the old tanks are drawn by hand."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "No open map of Delhi's old cities was found, so the walls that are lost, the outlines of the towns and how full they were are drawn by hand "
    "and can be wrong by hundreds of metres. That the Yamuna flowed along the walls of Firozabad, Purana Qila and the Red Fort is known, "
    "and a map of 1911 still shows its bed below the Red Fort. Its courses before then, and their widths, are guesses. The tanks' sizes and the years they dried up are estimates. "
    "The palace in the Red Fort before 1857 follows a plan of the palace in a handbook of 1911, fitted to the halls that stand, so its "
    "courts, gardens and channels can be wrong by about 15 metres. The rooms around its courts and the houses of the household are laid out by rule. "
    "The ground is today's, estimated from a model of roofs, and can be wrong by several metres. "
    "Lesser mosques have their true place and size but an estimated year and look. The villages stand where urban villages of the same "
    "name are today, but which there were in each century, when each began and how large it was are guesses, and there were more."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def delhi(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.DELHI):
        return [_delhi(record, data_dir, data_dir / "web" / release)]


def _delhi(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_india.SOURCE_ID, osm_india.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    yamuna, water = river.today(features, inland)
    waters = river.waters(geography, yamuna, water)
    dry = Dry(waters)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = river.beds(relief(surface, terrain.bare(surface, yamuna), yamuna, shapely.Polygon()), geography)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, yamuna)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    built = palace.british(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), geography)
    standing = landmarks.cleared(built, [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed)
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips, *palace.land(geography)])
    rooms = landmarks.cleared(palace.ranges(geography), [*taken, *strips])
    houses = [*standing, *landmarks.replaced([*before, *rooms], standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ridge = shapely.union_all([place.area(points) for points in geography["ridge"]])
    # The British cleared the palace for a parade ground, not for fields.
    plain = window.difference(ridge).difference(palace.fort_of(geography))
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(plain, water, standing))

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1867, old_from=1900, motorways_from=1990, water=water.buffer(-3), tolerance=1.5)
    # New Delhi was laid out with its avenues before most of its houses, and they were planted with trees.
    capital = place.area(geography["later"][2]["areas"][0])
    for road in roads:
        if road["from"] > 1931 and road["surface"] != "rail" and capital.contains(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = 1931
    avenues = [(shapely.LineString(r["points"]), 1934) for r in roads if r["from"] == 1931 and r["width"] >= 11]
    planted = trees.plant(green, avenues, geography, ridge, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Delhi", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": delhi}
