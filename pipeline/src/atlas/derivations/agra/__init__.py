"""Agra from the villages by the Yamuna to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the fuller river before 1874, the towns and the gardens through time are written by
hand in content/agra. The river is in river.py, the houses before ours in fabric.py, the barracks in Agra Fort in
fort.py, and today's houses in modern.py. Much is shared with Delhi, a city of the same rulers on the same river.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.agra import fabric, fort, modern, river, trees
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
from atlas.derivations.delhi import mosques
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_india_central
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_india_central.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Agra's towns grew and shrank, so nearly all houses before today's keep the year they ended in, with the codes of the
# older cover. Those from this year on still stand.
LATER = 1800
# The codes of the older cover start in 1010 BCE and have steps of 12 years, to reach today.
OLD_YEARS = (-1010, 12)
# The trains reached Agra Fort station in 1874, motorways came after 2000.
RAIL, MOTORWAYS = 1874, 2005

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The walls of Agra Fort are OpenStreetMap's outline, and the lost ones are drawn by hand. "
    "Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite "
    "pictures. They take their height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth "
    "of the built-up ground since 1975, or from hand-drawn outlines of the older city. Earlier houses are laid out by rule between "
    "today's lanes, as many in each century as a quarter is thought to have had. Each town reaches beyond its drawn outline along the "
    "roads and the river bank and thins out towards its edge, with gardens, tanks and fields between its quarters. "
    "The fuller Yamuna before 1874 is drawn by rule from today's."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "No open map of Mughal Agra was found, so the outlines of its towns, the mansions and gardens of the riverfront and how full they were "
    "are drawn by hand and can be wrong by hundreds of metres. The extent of the city in 1914 follows a map in Baedeker's handbook of that year. "
    "The river before 1874 is today's, made 30 metres wider on each side, which is a guess. "
    "The fort's palaces and courts before 1803, other than the halls that stand, are laid out by rule. "
    "The ground is today's, estimated from a model of roofs, and can be wrong by several metres. "
    "Lesser mosques have their true place and size but an estimated year and look. The villages stand where villages are today, "
    "but which there were in each century, when each began and how large it was are guesses."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def agra(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.AGRA):
        return [_agra(record, data_dir, data_dir / "web" / release)]


def _agra(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_india_central.SOURCE_ID, osm_india_central.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    yamuna, water = river.today(features, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, yamuna), yamuna, shapely.Polygon())

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    lines = landmarks.lines(geography, features, heights, yamuna)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    # The river before the canal ran up to the walls, the gardens and the platforms of the tombs, never over them.
    until = place.year(geography["river"]["until"])
    gardens = [(place.area(g["area"]), place.year(g["from"]), place.year(g["to"])) for g in geography["gardens"]]
    banks = shapely.union_all([shape for shape, start, _ in [*taken, *strips, *gardens] if start < until])
    waters = river.waters(geography, yamuna, water, banks)
    dry = Dry(waters)
    earlier = shores.write(folder, waters)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    roads = fabric.ways(features, geography)
    built = fort.british(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, roads), geography)
    standing = landmarks.cleared(built, [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, roads, dry, closed)
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # The British cleared the fort for barracks and parade grounds, not for fields.
    plain = window.difference(fort.fort_of(geography))
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(plain, water, standing))

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=RAIL, old_from=1900, motorways_from=MOTORWAYS, water=water.buffer(-3), tolerance=1.5)
    # The wide roads of the civil station and the cantonment were laid out with them, and planted with trees.
    laid = shapely.union_all([place.area(points) for points in geography["later"][1]["areas"][1:3]])
    avenues = []
    for road in roads:
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if road["surface"] != "rail" and road["width"] >= 9 and laid.contains(middle):
            road["from"] = min(road["from"], 1860)
            avenues.append((shapely.LineString(road["points"]), 1870))
    planted = trees.plant(green, avenues, geography, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Agra", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": agra}
