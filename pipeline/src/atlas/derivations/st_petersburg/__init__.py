"""The city of St Petersburg, from the Neva delta before the Swedish fort to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the edge of the town through time, the fires, the waters that were dug,
filled or won from the Gulf, Nyen and the villages are written by hand in content/st_petersburg. Today's houses come
from OpenStreetMap with their years from the map, from rules or from satellites (modern.py), and the houses before
them stand along today's streets (fabric.py).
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
from atlas.derivations.moscow import _walls
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg import bridges, churches, fabric, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_st_petersburg
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_st_petersburg.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The Neva delta", "until": 1611}, {"name": "Nyen", "until": 1703}, {"name": "St Petersburg", "until": 1914},
         {"name": "Petrograd", "until": 1924}, {"name": "Leningrad", "until": 1991}]
# The Neva lies about at the level of the Gulf, and lakes on higher ground keep their own level.
TIDE = 0.5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and many their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since 1975, or from rules for its "
    "floors, its use and its part of the town. Houses before today's stand along today's streets from the year that the town reached a place, "
    "which is drawn by hand for eight dates, with gardens and sheds in the yards. They are of logs until brick and plaster were required in "
    "each part of the town. The fires, the flood of 1824 and the firewood of the siege end some of them. Nyen and the villages are laid out by rule. "
    "Today's water is OpenStreetMap's. Earlier water adds the land won from the Gulf and the river, with the year by which each piece was land, "
    "and the canals and moats that are gone, and leaves out the canals dug later. These are drawn by hand from general knowledge of published maps."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas of the fires. "
    "Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "Streets that are gone are missing, and the outbuildings and gardens behind the houses are made up. "
    "Nyen, the Swedish fort and the villages before 1703 are placed where later maps and names put them, and their sizes are estimates. "
    "The old shores, the land won from the Gulf and the lost canals are drawn by hand and can be wrong by a hundred metres, the years of the fills by a decade. "
    "Lesser churches have their true place and size, but an estimated year and look, and keep their domes in the Soviet years, when many lost them or were pulled down. "
    "The ground is today's, estimated from a model of roofs and treetops. The delta was lower and wetter before the city raised it."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def st_petersburg(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ST_PETERSBURG):
        return [_st_petersburg(record, data_dir, data_dir / "web" / release)]


def _st_petersburg(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_st_petersburg.SOURCE_ID, osm_st_petersburg.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lakes, green, fields = city.land(features)
    sea = shores.sea(features, lakes, surface)
    water = waters.today(features, lakes, sea)
    ages = waters.waters(geography, features, water, lakes)
    dry = waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)

    heights = level(surface, terrain.bare(surface, water), water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water)
    lines += bridges.lines(geography, features, heights, water, ages)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    # Sheds on piers and pontoons that the map draws in the water.
    wet = shapely.prepared.prep(water.buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = churches.minor(rows, heights, old, sites)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, dry), [*taken, *squares, *strips])

    closed = water.buffer(4)
    cut = new_streets(geography["opened"], features)
    late = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["from"]) > 1900])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000]).difference(late)
    old_houses, yards = fabric.lined(features, geography, closed, open_, dry)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    early = fabric.towns(geography, closed, dry)
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    fabric.firewood([*old_houses, *before], place.area(geography["eras"][0]["area"]))
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1837, old_from=1800, motorways_from=1975, water=water.buffer(-3), tolerance=2.0)
    for road in roads:
        # A road on land that was water came after the land.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if won := dry.since(middle):
            road["from"] = max(road["from"], won + 2)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards, dry)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "tide": TIDE, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="St Petersburg", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": st_petersburg}
