"""Varanasi from the mound of Rajghat to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the ghats, the lakes and the towns through time are written by hand in content/varanasi.
The river is in river.py, the bank with its steps in ghats.py, the houses before ours in fabric.py, the lesser temples in
temples.py, and today's houses in modern.py. Much is shared with Agra and Delhi.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.agra.fabric import ways
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.fabric import on_land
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
from atlas.derivations.varanasi import fabric, ghats, modern, river, temples, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_india_central
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_india_central.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Nearly all houses before today's keep the year they ended in, with the codes of the older cover. Those from this year
# on still stand.
LATER = 1735
# The codes of the older cover start in 1022 BCE and have steps of 12 years, to reach today.
OLD_YEARS = (-1022, 12)
# The trains came in 1862, motorways after 2000.
RAIL, MOTORWAYS = 1862, 2005

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Every ghat between Assi and the mouth of the Varuna is drawn as a flight of steps along "
    "OpenStreetMap's bank, from halfway to its neighbour on one side to halfway on the other, and as high as the ground behind it. Over the ghats whose own palace is not among the landmarks a plain one stands by rule. "
    "Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite "
    "pictures. They take their height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth "
    "of the built-up ground since 1975, or from hand-drawn outlines of the older city. Earlier houses are laid out by rule between "
    "today's lanes, as many in each century as a quarter is thought to have had. Small temples stand where the map has them, and by rule "
    "between the houses near the river. The lakes behind the city before the 1820s are drawn around the parks that lie in their beds."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The outlines of the city before 1822, how full it was, and how it moved south from Rajghat are drawn by hand and can be wrong by hundreds of metres. "
    "Where the temples destroyed in 1194 and 1669 stood is known for only a few of them, and what they looked like for none, so they are plain reconstructions. "
    "The year in which many ghats were built in stone is known only to a century, and the borders between neighbouring ghats are estimates. "
    "The bank is drawn with an even slope before the steps were built. The river changes by more than ten metres between winter and the rains, "
    "and the map shows it low, as in winter. The ground is today's, estimated from a model of roofs, and can be wrong by several metres. "
    "Lesser mosques and temples have their true place and size where the map has them, but an estimated year and look. The villages stand "
    "where villages are today, but which there were in each century, when each began and how large it was are guesses."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def varanasi(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.VARANASI):
        return [_varanasi(record, data_dir, data_dir / "web" / release)]


def _varanasi(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_india_central.SOURCE_ID, osm_india_central.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    ganges, water = river.today(features, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, ganges), ganges, shapely.Polygon())
    bank = ghats.bank_of(geography, ganges, heights)
    heights = ghats.shaped(heights, bank)
    houses_above, above_land = ghats.palaces(entries, geography, bank)
    entries, steps, steps_land = ghats.placed(entries, geography, bank)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    lines = landmarks.lines(geography, features, heights, ganges)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    waters = river.waters(geography, water)
    sand = river.sandbank(geography, ganges)
    dry = Dry(waters)
    earlier = shores.write(folder, waters)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    shrines, shrine_names, shrine_land = temples.minor([r for r in rows if r.name not in drawn], heights, old, sites)
    lakes = shapely.union_all([shape for _, shape in waters.ages])
    ruled, ruled_land = temples.by_rule(geography, ganges, heights, shapely.union_all([sites, lakes, bank.land, *(shape for shape, *_ in [*taken, *small_land, *shrine_land, *above_land])]))
    taken += [*small_land, *shrine_land, *steps_land, *above_land]
    roads = ways(features, geography)
    built = on_land(modern.buildings([r for r in rows if r.name not in drawn | shrine_names], data_dir, geography, roads, ganges), dry)
    standing = landmarks.cleared(built, [*taken, *squares, *strips])

    closed = shapely.union_all([bank.land, sand, *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    towns = fabric.towns(geography, features, roads, ganges, dry, closed)
    villages = fabric.villages(geography, ganges, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *ruled_land, *squares, *strips])
    # A small temple by rule makes way for the house that stands on its ground today, except where it is thought to stand still.
    standing = landmarks.cleared(standing, [r for r in ruled_land if r[2] >= place.NOW], share=0.5)
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # What is not in the valley is drawn as sand, and only the bank across the river is.
    valley = window.difference(sand)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=RAIL, old_from=1865, motorways_from=MOTORWAYS, water=water.buffer(-3), tolerance=1.5)
    # The wide roads of the civil station, the cantonment and the university were laid out with them, and planted with trees.
    laid = [(place.area(a["area"]), a["year"]) for a in geography["avenues"]]
    avenues = []
    for road in roads:
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        year = next((year for shape, year in laid if shape.contains(middle)), None)
        if year and road["surface"] != "rail" and road["width"] >= 8:
            road["from"] = min(road["from"], year)
            avenues.append((shapely.LineString(road["points"]), year + 10))
    planted = trees.plant(green, avenues, geography, waters, sand, houses + city.taken_land([*taken, *ruled_land]))
    tiles = write(folder / "tiles", houses, planted, heights)

    lesser = [*steps, *houses_above, *small, *shrines, *ruled]
    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": lesser,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.union(lakes)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Varanasi", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(steps)} lesser ghats, {len(houses_above)} lesser palaces, "
          f"{len(small)} lesser mosques, {len(shrines)} lesser temples of the map and {len(ruled)} by rule, {len(tiles)} tiles")
    return product


STEPS = {"city": varanasi}
