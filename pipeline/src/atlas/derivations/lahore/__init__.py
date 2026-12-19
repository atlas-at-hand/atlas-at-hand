"""Lahore, from the walled town of the Hindu Shahis to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the Ravi's old courses, the walls and gates and the quarters through time are written
by hand in content/lahore. The river is in river.py, the houses before ours in fabric.py, today's houses in modern.py
and the trees in trees.py. The houses, mosques and trees are drawn as Delhi's.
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
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.delhi import fabric as delhi_fabric
from atlas.derivations.delhi import mosques
from atlas.derivations.delhi import river as delhi_river
from atlas.derivations.lahore import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_pakistan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_pakistan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses that began before this year belong to the older cover. The walled city's houses of today were mostly built
# after it.
LATER = 1800
# The codes of the older cover start in 990 and have steps of 5 years, to reach today.
OLD_YEARS = (990, 5)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The walls, gates and the Ravi's earlier courses are drawn by hand, after what stands, "
    "a map of 1911 and the cited articles. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those "
    "that computers drew from satellite pictures. They take their height from the mean of their hectare, as satellites measured it in "
    "2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. Earlier "
    "houses are laid out by rule between today's lanes, as many in each century as a quarter is thought to have had."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "No open plan of Lahore before the British was found, so the lost walls, the outlines of the old city, the Mughal suburbs and how full they were "
    "are drawn by hand and can be wrong by a hundred metres or more. The places of the gates that are lost are estimates. "
    "That the Ravi flowed under the north wall of the fort is known, but its course and width then are estimates. "
    "Its courses of 1750 to 1960 follow a map of 1911 and can be wrong by about 100 metres. "
    "The ground is today's, estimated from a model of roofs, and can be wrong by several metres. "
    "Lesser mosques have their true place and size but an estimated year and look. The villages stand where quarters of the same name "
    "are today, but which there were in each century, when each began and how large it was are guesses."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def lahore(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LAHORE):
        return [_lahore(record, data_dir, data_dir / "web" / release)]


def _lahore(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_pakistan.SOURCE_ID, osm_pakistan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    ravi, water = river.today(features, inland)
    waters = delhi_river.waters(geography, ravi, water)
    dry = Dry(waters)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, ravi), ravi, shapely.Polygon())
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, ravi)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    built = modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography)
    standing = landmarks.cleared(built, [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed)
    villages = delhi_fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(window, water, standing))

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1862, old_from=1900, motorways_from=1990, water=water.buffer(-3), tolerance=1.5)
    # The Mall was planted with trees along its whole length.
    mall = place.line(next(s for s in geography["streets"] if s["name"] == "The Mall")["points"])
    avenues = [(mall, 1860)]
    planted = trees.plant(green, avenues, geography, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Lahore", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": lahore}
