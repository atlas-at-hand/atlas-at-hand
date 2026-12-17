"""The city of Hanoi, from Cổ Loa in about 300 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the dikes, the ramparts, the lakes and the towns and villages through time are written
by hand in content/hanoi. The Red River and the lakes are in river.py, the houses before ours in fabric.py, today's in
modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hanoi import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_vietnam
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_vietnam.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's city, which spread over the villages and the fields from the French years on.
LATER = 1890
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach today.
OLD_YEARS = (-310, 10)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Google's and Microsoft's programs drew from satellite pictures, with pieces of one house joined and rows cut into lots. They take their "
    "height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, "
    "or from hand-drawn outlines of the older city. Beyond 3.5 km from the middle, low houses close together are joined into blocks. "
    "Earlier houses are laid out by rule, as many in each century as a quarter is thought to have had: tube houses on narrow lots cut along "
    "today's streets of the old quarter, halls around yards in the imperial city, and houses in gardens in the villages, which lie at the "
    "places that keep their names, each with a pond, a communal house and a hedge of bamboo. The dikes follow the streets on their tops, "
    "and Cổ Loa's ramparts the model of heights. The rice fields are drawn as small flooded beds between banks. Ponds that the city filled "
    "are placed by rule in the low ground it built over."
)
UNCERTAINTY = (
    "The lines of the walls of Đại La and of the imperial city before 1805 are estimates, drawn as a rectangle of the size the sources give "
    "around the hall of Kính Thiên. The ramparts of Cổ Loa follow rises in today's ground, and the palace there stands by the temple, as tradition has it. The rampart of La Thành follows the streets named after it and can be off by some tens of metres. "
    "The river's banks before 1900 are an estimate, as are the sandbanks in it: the Red River moved its bed many times. The heights of the "
    "dikes in each age are guesses. Which lakes were dug and when is known for some; the ponds filled as the city grew are placed by rule. "
    "The walled seat of the Tang governors, its barracks and its market are laid out by rule around the place where digging found its halls. Where the Trịnh lords' palace stood is debated. The towns, their edges and the share of their lots built on in each century are "
    "estimates, and so are the villages: their number, size and shape are guesses, though most of their names are old. No single ordinary "
    "house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. The ground is "
    "today's, estimated from a model of roofs, and can be wrong by a few metres; it holds the fill of the old quarter, which rose over the centuries."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google and Microsoft; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def hanoi(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HANOI):
        return [_hanoi(record, data_dir, data_dir / "web" / release)]


def _hanoi(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_vietnam.SOURCE_ID, osm_vietnam.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["walls"] = [*geography["walls"], *river.dikes(geography)]
    inland, green, fields = city.land(features)
    running, whole = river.today(features, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = river.relief(surface, terrain.bare(surface, shapely.Polygon()), running, whole.difference(running))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    standing = modern.buildings(rows, data_dir, geography, [*taken, *squares, *strips])

    when = fabric.reached(standing)
    river_ages = river.banks(geography, running)
    lakes = river.lakes(features, geography)
    ponds = river.ponds(heights, when, whole.buffer(40))
    every_water = shapely.union_all([*(shape for _, shape in river_ages), *(lake.shape for lake in [*lakes, *ponds])])
    closed = shapely.union_all([every_water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    village_houses, rings, village_ponds = fabric.villages(geography, closed, features)
    for pond in village_ponds:
        x, y = shapely.get_coordinates(pond.shape.centroid)[0]
        came = float(when(np.array([x]), np.array([y]))[0])
        if np.isfinite(came) and came > pond.start + 20:
            pond.end = int(came) - 2
    waters = river.waters(running, whole, river_ages, [*lakes, *ponds, *village_ponds])
    earlier = shores.write(folder, waters)
    every_water = shapely.union_all([every_water, *(pond.shape for pond in village_ponds)])

    # The towns keep off the villages, which have houses of their own.
    town_houses = fabric.towns(geography, features, shapely.union_all([closed, *(ring for _, ring in rings)]))
    before = landmarks.cleared([*town_houses, *village_houses], [*taken, *squares, *strips])
    before = fabric.settled(before, standing, np.random.default_rng(1986))
    houses = [*standing, *landmarks.replaced(before, standing)]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS, gaps=7)
    courses = shapely.union_all([running, *(shape.intersection(running.buffer(1500)) for _, shape in river_ages)])
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], fields, silt=[courses])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]])
    roads = today.ways(features, shapely.prepared.prep(old_town), cKDTree(middles), starts, rail_from=1902, old_from=LATER, motorways_from=1995,
                       water=running.buffer(-3), tolerance=1.5)
    french = shapely.prepared.prep(shapely.union_all([place.area(f["area"]) for f in geography["french"]]))
    # The French planted trees along the streets of their quarters, and the city along its wide streets since.
    avenues = [(line, 1900 if french.intersects(line) else max(r["from"], 1960) + 8) for r in roads
               if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000 for line in [shapely.LineString(r["points"])]]
    planted = trees.plant(green, avenues, geography, every_water, houses + city.taken_land(taken), rings)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*fabric.streets(geography, features, houses), *city.streets(geography["streets"], whole), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Hanoi", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": hanoi}
