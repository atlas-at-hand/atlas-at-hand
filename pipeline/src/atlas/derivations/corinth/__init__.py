"""Corinth between its two seas, from the first farmers by the springs to New Corinth and the canal, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, streets, harbours and the towns of each age are written in content/corinth. The
seas and the canal are in water.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Wet, on_land, raised, write as write_waters
from atlas.derivations.city import ground, landmarks, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.corinth import fabric, modern, trees, water
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1845
# The codes of the older cover start before the first farmers and have steps of 34 years, so that they reach today.
OLD_YEARS = (-6520, 34)
# Water lies at the sea's height below this many metres of ground.
SEA_BELOW = 3.0
# Country houses: when they began and ended, how many, and the length of their sides.
FARMS = (((-600, -320, -200, -146), 200, (10, 18)), ((-20, 180, 260, 580), 170, (12, 26)), ((980, 1150, 1210, 1400), 60, (8, 14)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the "
    "rest is a plain reconstruction. The city walls, Acrocorinth's walls, the harbour basins, many buildings, the direction and spacing of the "
    "Roman colony's streets and Hadrian's aqueduct follow the geographic data of Corinth Excavations, simplified. The village's streets of "
    "the Ottoman age are traced from the plan that Peytier and others drew in 1829. The Diolkos and the roads across the country are the "
    "easiest ways over today's ground between places that they surely joined. The ground before the canal is today's model with its cut filled "
    "from rim to rim. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs drew from "
    "satellite pictures; they take their year from hand-drawn outlines and from the growth of the built-up ground since 1975, and their height "
    "from their floors where the map has them. Earlier houses are laid out by rule in areas drawn by hand, as many in each century as each is "
    "thought to have had. Those that Mummius, the war of the 1820s and the earthquakes of 1858 and 1928 ended become heaps. Trees before today "
    "are laid out by chance."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. How many people lived in ancient "
    "Corinth is not known: 90,000 is often given for about 400 BCE, and Donald Engels reckons 72,500 to 116,000 for the Roman city with "
    "Lechaion. The quarters drawn here would hold fewer. How empty the city lay between 146 and 44 BCE is debated. The line of the city's eastern and northern walls is "
    "partly inferred, and so are most of the Hexamilion between its fort and the gulf and the wall of 480 BCE, which is drawn on the same line. "
    "Of the Diolkos about 1,100 metres are traced, near its western end; the rest of its line can be wrong by hundreds of metres. The moles of "
    "Lechaion and Kenchreai have estimated shapes, and the sea stands at today's height in every age, though parts of the coast sank or rose by "
    "a few metres. Nero's trenches are shown only by the earth beside them, not cut into the ground. The heights of buildings are mostly "
    "estimates, today's as well. The ground is estimated from a model of the surface."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; ancient "
    "remains after data of Corinth Excavations, American School of Classical Studies at Athens, by James Herbst (CC BY-SA 4.0), simplified; "
    "heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS "
    "by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def corinth(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CORINTH):
        return [_corinth(record, data_dir, data_dir / "web" / release)]


def _corinth(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, surface)
    changes = water.ages(geography, features, inland, sea)
    waters = changes.waters()
    wet = Wet(waters)
    old_ground, heights = water.cut(raised(terrain.bare(surface, sea), changes.sunk()), geography)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(waters.today)) if part.area > 300]
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))
    water.straighten(folder / "land.webp", geography)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights, old_ground = ground.levelled(heights, floors), ground.levelled(old_ground, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    ground.write_heights(folder / "ground-before.webp", old_ground.all)

    # What stood only before the canal stands on the ground of that time.
    dug = place.year(geography["canal"]["dug"])
    gone = [w for w in geography["walls"] if place.year(w["to"]) <= dug]
    lines = landmarks.lines({**geography, "walls": gone, "bridges": [], "bridge_years": {}}, features, old_ground, waters.today)
    lines += landmarks.lines({**geography, "walls": [w for w in geography["walls"] if w not in gone]}, features, heights, waters.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    # The streets of the colony stop at its large buildings.
    large = shapely.union_all([shape for shape, a, b in taken if a <= 170 < b and shape.area > 250]).buffer(1)
    streets = [*geography["streets"], *fabric.grid(geography["grid"])]
    dug_out = shapely.union_all([place.area(e["area"]) for e in geography["excavated"]] + [shape for shape, _, b in taken if b == place.NOW])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, dug_out)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    old = fabric.towns(geography, streets, heights)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    sunk = shapely.union_all([water_ for _, water_ in waters.ages] + [waters.today])
    countryside = quarters.farms(sunk, town, FARMS)
    made = on_land(landmarks.cleared([*old, *countryside, *fabric.villages(standing, geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    village = shapely.prepared.prep(place.area(geography["grid"]["area"]))
    # Roads end at the canal's rims, where the bridges begin.
    gorge = water.axis(geography).buffer(geography["canal"]["cut"], cap_style="flat")
    roads = today.ways(features, village, cKDTree(middles), starts, rail_from=1885, old_from=1860, motorways_from=1973, water=sea.buffer(-3).union(gorge), tolerance=1.5, earliest=1890)
    drawn = [s for part, wet_ in water.crossing(geography["streets"], geography, waters.today) for s in city.streets(part, wet_) if s["points"]]
    drawn += city.streets(fabric.grid(geography["grid"]), large)
    planted = trees.plant(green, trees.orchards(features), waters, houses + city.taken_land(taken), standing, town, geography, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "ground_before": {"until": dug, "path": f"{record.id}/ground-before.webp"},
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*drawn, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Corinth", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": corinth}
