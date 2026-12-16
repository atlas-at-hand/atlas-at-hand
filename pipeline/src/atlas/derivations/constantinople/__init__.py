"""The city of Constantinople, from a Greek colony to today's Istanbul, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores and the city's outlines are written by hand in
content/constantinople. Houses of today are OpenStreetMap's (modern.py), and the Byzantine ones are laid out by rule
(fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import (
    ground,
    landmarks,
    lots,
    place,
    quarters,
    shores,
    terrain,
    today,
)
from atlas.derivations.city.buildings import write
from atlas.derivations.constantinople import fabric, modern, mosques, trees
from atlas.importers import copernicus_dem, ghsl_built, osm_turkey
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkey.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# What the city was called, each name until a year.
NAMES = [{"name": "Byzantium", "until": 330}, {"name": "Constantinople", "until": 1930}]
# Houses from before the Ottoman conquest belong to the city that ended with it.
LATER = 1453

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Outside the old towns they share "
    "out over the years as the built ground that satellites saw grew there since 1975. In the old towns most are taken to be from "
    "1950 to 1990, with wooden houses on the same lots before, from the year that hand-drawn outlines of the town reach them. The "
    "houses of the Greek and the Byzantine city are laid out by rule between the known streets, as many in each century as its "
    "quarters are thought to have had. Earlier shores are today's without the land that was won from the sea, drawn by hand."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years of most houses since then are estimates. "
    "How full the city was between 600 and 1100 is debated. The old shores and harbours can be wrong by a hundred metres. The ground "
    "is today's, estimated from a model of roofs and treetops, and can be wrong by several metres. Lesser mosques have their true "
    "place and size but an estimated year."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def constantinople(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CONSTANTINOPLE):
        return [_constantinople(record, data_dir, data_dir / "web" / release)]


def _constantinople(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkey.SOURCE_ID, osm_turkey.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    water = shores.sea(features, inland, surface)
    shore = shores.shores(water, geography["fills"])
    first_sea = shore.before(shore.years[0])
    heights = terrain.bare(surface, water)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, shore)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    walls = shapely.union_all([shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 5) for w in lines if w["kind"] == "wall"])

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    walled = place.area(geography["later"][3]["areas"][0])
    towns = lots.outlines(geography["later"])[4][1]
    shapely.prepare([walled, towns])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    shapely.prepare(sites)
    small, drawn, small_land = mosques.minor(rows, heights, walled, towns, shore, sites)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, shore), [*taken, *squares])
    # What stands today keeps its ground free of the quarters that are gone.
    closed = shapely.union_all([walls, first_sea.buffer(6), *(shape.buffer(4) for shape, _, end in [*taken, *squares] if end > 1700)])
    gone = landmarks.cleared(modern.lost(rows, geography, closed), taken)
    standing += gone
    old = landmarks.cleared(fabric.byzantine(geography, first_sea, walls), [*taken, *squares])
    near = shapely.union_all([lots.outlines(geography["later"])[-1][1], *(place.area(e["area"]) for e in geography["byzantine"])])
    old = landmarks.replaced([*old, *landmarks.cleared(quarters.farms(first_sea, near, fabric.FARMS), taken)], standing)
    houses = [*standing, *old]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    roads = today.ways(features, shapely.prepared.prep(walled), cKDTree(middles), starts, rail_from=1872, old_from=1957, motorways_from=1973, water=water.buffer(-3))
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, avenues, geography, first_sea, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first_sea.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Istanbul", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses, {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": constantinople}
