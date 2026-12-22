"""Knossos with Heraklion, from the first farmers on the hill of Kephala to the city of today, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shore and the towns of each age are written by hand in content/knossos.
The sea is in water.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria import waters
from atlas.derivations.athens import gaps
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.knossos import fabric, modern, trees, water
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year belong to the city of the ages before the modern one.
LATER = 1500
# The codes of the older cover start before the first village and have steps of 34 years, so that they reach LATER.
OLD_YEARS = (-7010, 34)
# Square metres per tree on the grounds of the excavations.
DIG = 800
# Water lies at the sea's height below this many metres, and a stream above it on the ground it runs through.
SEA_BELOW = 3.0
# What the place was called over time, for the search.
NAMES = [{"name": "Knossos", "until": 828}, {"name": "Chandax", "until": 1204}, {"name": "Candia", "until": 1669},
         {"name": "Kandiye", "until": 1898}, {"name": "Heraklion", "until": place.NOW + 1}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The rooms of the palace are set out from the plan that OpenStreetMap's mappers drew "
    "over the excavation, which gives the court within a few metres of its published size; the parts Arthur Evans rebuilt in concrete are "
    "drawn as rebuilt from the year he did it, and the rest as footings. The bastions, curtains, churches, arsenals and the pieces "
    "of the aqueduct of Candia are the map's own outlines and lines, and the wall of Arab and Byzantine Chandax, the Minoan roads "
    "and the fort of Saint Demetrius are drawn by hand. Today's buildings are OpenStreetMap's outlines, and where it has none, "
    "outlines that programs found in pictures from the air (Overture Maps); their years come from hand-drawn outlines of the "
    "growing city and from the built-up ground that satellites have seen since 1975, and their heights from the floors the map gives "
    "them, or from how near the middle of the city they stand. Houses before them are laid out by rule in areas drawn by hand, as "
    "many in each century as each is thought to have had. The houses that a fire or an earthquake ended become heaps, and the "
    "Bronze Age houses on the ground the excavators cleared keep their footings. Trees are laid out by chance."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. The dates of the Bronze Age "
    "are known to some decades at best, and the end of the palace, about 1350 BCE here, is debated by more than a century. How many "
    "people lived in the Minoan town is debated by a factor of ten, from about 10,000 to 100,000, and population.yaml gives the "
    "range and who gives what. No Minoan building stands to its old height, so every height of one is a guess, and so are the "
    "upper floors Evans rebuilt. The wall of Chandax, the fort of Saint Demetrius, the Sabbionara bastion and the Minoan roads "
    "can be wrong by tens of metres or more. The older coast is a strip of land 70 to 120 metres wide along today's shore, a "
    "token of a sea that stood some metres lower, not a measurement; the model of the ground holds nothing below the water. The "
    "rivers keep today's courses in every age, and most of them hold water only in winter. The ground is estimated from a model "
    "of the surface, which in the old town is the height of its roofs."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); more buildings from Overture Maps Foundation (ODbL), with data from OpenStreetMap and "
    "Microsoft; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 "
    "provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A (European Commission, JRC, "
    "CC BY 4.0)"
)


def knossos(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.KNOSSOS):
        return [_knossos(record, data_dir, data_dir / "web" / release)]


def _knossos(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    digs = modern.digs(features)
    sea = shores.sea(features, inland, surface)
    lakes, water_today = waters.today(features, inland, sea)
    streams = water.beds(features, geography["rivers"])
    water_today = shapely.union_all([water_today, *streams.values()]).buffer(2).buffer(-2)
    ages, sunk = water.ages(geography, water_today, sea)
    wet = waters.Wet(ages)
    green = [(part, dense) for shape, dense in [*green, *((s, DIG) for s in digs)]
             for part in place.polygons(shape.difference(water_today)) if part.area > 300]
    heights = waters.raised(terrain.bare(surface, sea), sunk)
    earlier = waters.write(folder, ages, ([water_today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water_today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    closed = shapely.union_all([*digs, place.area(geography["site"])])
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, closed)
    rows += gaps.missing(rows, data_dir, shapely.union_all([closed, water_today]), modern.SOURCE_ID)
    standing = waters.on_land(landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips]), wet)
    made = fabric.towns(geography, heights)
    made = waters.on_land(landmarks.cleared(made, [*taken, *squares, *strips]), wet)
    before = landmarks.replaced(made, standing)
    houses = [*standing, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    walled = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    roads = today.ways(features, walled, cKDTree(middles), starts, rail_from=1922, old_from=1300, motorways_from=1970,
                       water=water_today.buffer(-3), tolerance=1.6)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    grown = shapely.union_all([town, lots.outlines(geography["later"])[-1][1]])
    beds = shapely.union_all(list(streams.values()))
    planted = trees.plant(green, trees.groves(features), ages, houses + city.taken_land(taken), standing, grown, beds, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Knossos", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(before):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": knossos}
