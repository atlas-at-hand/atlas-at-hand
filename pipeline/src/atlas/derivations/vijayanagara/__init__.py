"""Vijayanagara at Hampi, the capital of southern India from about 1336 to 1565, from the painted rocks before it to the
ruins and villages of today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the lakes and the quarters of each age are written by hand in
content/vijayanagara. The river, the lakes, the tanks and the canals are in water.py, the fields in land.py, the houses
before ours in fabric.py, today's in modern.py, and the trees and the boulders in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import fields, ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.vijayanagara import fabric, land, modern, trees, water
from atlas.importers import copernicus_dem, osm_india_south
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_india_south.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. Those from this
# year on still stand.
LATER = 1700
# The codes of the older cover have steps of five years, so that the streets empty with the houses in 1565.
OLD_YEARS = (695, 5)
# Longhurst's readers came to Hospet by train in 1917. The year in which the line came is an estimate.
RAIL, MOTORWAYS = 1890, 2015

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: temples in walled courts with gate towers of brick "
    "and plaster, halls of granite pillars, rows of shops along chariot streets, platforms that carried palaces of wood, and stepped tanks "
    "dug into the ground. Where only the place or the ground plan is known, the rest is a plain reconstruction. Most places and outlines are "
    "OpenStreetMap's, and the others follow A. H. Longhurst's guide of 1917. The walls of the palace are the lines of OpenStreetMap. The city walls "
    "are drawn by hand between the stretches that it has. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with "
    "those that computers drew from satellite pictures, and their years are estimates from hand-drawn outlines of each town. Earlier houses are "
    "laid out by rule in quarters drawn by hand, as many in each century as each quarter is thought to have had, fewer at their edges and on steep "
    "ground. The houses of the quarters that were left in 1565 stand empty for a few years and fall to low heaps of earth. The valley under the "
    "reservoir is drawn evenly between its shores and the old river. Boulders lie by chance where the map has bare rock and on steep slopes."
)
UNCERTAINTY = (
    "Every ordinary house before our time is an estimate: no single one is evidence of a house in that place. The areas of the quarters, how full they were, "
    "and the number of people are estimates, and so are the lines of most city walls, which can be wrong by hundreds of metres. How the "
    "palaces looked above their stone platforms is not known: they were of wood, and the halls drawn here are plain guesses. Most buildings of the palace quarter "
    "have no date, and their years here are estimates within the 15th or early 16th century. How much the armies destroyed in 1565 and how much fell down "
    "later is debated. The place and outline of the great tank near Hospet follow Robert Sewell's reading of the travellers and are uncertain, as is the year "
    "in which it dried up. No satellite record of growth was used, so the years of nearly all of today's houses are estimates and can be wrong by decades. "
    "Which villages existed in each century is a guess. The ground is today's, estimated from a model of roofs and treetops, and can be wrong by several metres; "
    "single rocks and cliffs do not show in it."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved"
)


def vijayanagara(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.VIJAYANAGARA):
        return [_vijayanagara(record, data_dir, data_dir / "web" / release)]


def _vijayanagara(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_india_south.SOURCE_ID, osm_india_south.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    lines_of = water.lines_of(features)
    for wall in geography["walls"]:
        if "traced" in wall:
            wall["lines"] = [line for name in wall["traced"] for line in lines_of[name]]
    inland, green, farmland = city.land(features)
    pools = water.pools(entries)
    waters, reservoir = water.waters(geography, features, inland, pools)
    dry = Dry(waters)
    earlier = shores.write(folder, waters)

    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    lines = landmarks.lines(geography, features, heights, waters.today)
    lids = water.lids(entries, marks)
    heights = water.dug(heights, entries, marks)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    ground.write_heights(folder / "ground-before.webp", water.valley(heights, geography, lines_of, reservoir).all)

    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    canals = water.canals(geography, features, waters)
    streets = city.streets(geography["streets"], waters.today)
    ruins = shapely.union_all([place.area(e["area"]) for e in geography["excavated"]])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, ruins)
    standing = landmarks.cleared(modern.buildings(rows, geography), [*taken, *strips])
    ways_land = shapely.union_all([shapely.LineString(w["points"]).buffer(w["width"] / 2 + 1.5) for w in [*streets, *canals] if w["from"] < 1900])
    old = fabric.towns(geography, dry, ways_land, heights)
    before = landmarks.cleared([*old, *fabric.villages(geography, dry, ways_land, heights)], [*taken, *squares, *strips])
    families = landmarks.cleared(fabric.families(geography, entries, standing, dry), [t for t in taken if t[2] >= place.NOW])
    houses = [*standing, *landmarks.replaced(before, standing), *families]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    open_land = land.fields(heights, waters.today, green, standing, farmland, land.monuments(entries, ruins))
    ground.write_land(folder / "land.webp", [waters.today], [s for s, _ in green], open_land)
    tilled = fields.write(folder, land.farmed(geography), open_land)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_towns = shapely.prepared.prep(shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] == "town" and "Road" not in t["name"]]))
    roads = today.ways(features, old_towns, cKDTree(middles), starts, rail_from=RAIL, old_from=1900, motorways_from=MOTORWAYS,
                       water=waters.today.buffer(-3), tolerance=1.5, earliest=1900)
    planted = trees.plant(green, waters, houses + city.taken_land([*taken, *strips]), standing, geography, features, open_land, canals, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "fields": tilled,
        "ground_before": {"until": place.year(geography["river"]["dammed"]), "path": f"{record.id}/ground-before.webp"},
        "tiles": tiles, "landmarks": marks, "lines": [*lines, *lids], "ways": [*streets, *canals, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Vijayanagara", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    stones = int((planted[:, 3] == trees.BOULDER).sum())
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted) - stones:,} trees, {stones:,} boulders, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": vijayanagara}
