"""Carthage and Tunis, from the Phoenician colony on the Byrsa to today's city around the Lake of Tunis, for the map
close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the aqueduct, the shores won from the lake and the sea, the harbours of
Carthage, the Roman grid and the quarters through time are written by hand in content/tunis. The water of each age is in
waters.py, the houses before ours in fabric.py, today's in modern.py and the trees in trees.py. The lesser mosques of
today come from fez/mosques.py, under flat roofs.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.fez import mosques
from atlas.derivations.fez.modern import wings
from atlas.derivations.tunis import fabric, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_tunisia
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_tunisia.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Carthage", "until": 698}]
# Houses from before this year belong to the older cover: Carthage, the medina and the villages. The ville nouvelle and
# all that came after it belong to the later one.
LATER = 1881
# The codes of the older cover start before Carthage and have steps of 12 years, so that they reach today: the medina
# has been lived in all the time.
OLD_YEARS = (-860, 12)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, the rest "
    "is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that the programs "
    "of Microsoft and Google drew from satellite pictures, with pieces of one house joined and rows cut into lots. They take their height from "
    "the mean of their hectare, as satellites measured it in 2018, and their year from hand-drawn outlines of the growing city or from the "
    "growth of the built-up ground since 1975. Inside the medina only outlines with a name or a use are kept, and the houses there are laid "
    "out by rule between today's lanes, wall to wall around their courts. Punic Carthage, Roman Carthage on its grid of blocks 35 by 141 "
    "metres, the medina before today and the villages are laid out by rule too, as many in each century as a quarter is thought to have had. "
    "Walls that stand follow today's map, and the lost ones are drawn by hand. Earlier shores are today's with the land won from the lake and "
    "the sea since, and without the harbours of Carthage before they were dug, drawn by hand. Gardens, palm groves and olive groves are laid "
    "out by chance in areas drawn by hand."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place. How large Punic and Roman Carthage were in each century, and how "
    "many of their lots were built on, are estimates, and so are the lines of the Punic walls, of the wall of 425 and of the medina's walls "
    "where they are gone. The shores of the Lake of Tunis before the land was won, the lagoon of Ariana before the Medjerda's silt closed it, "
    "and the years of both are estimates that can be wrong by hundreds of metres and by centuries. Most of today's buildings have no year in "
    "the map, so theirs come from rules and satellites and can be wrong by decades. The ground is today's, estimated from a model of roofs and "
    "treetops, so the Byrsa keeps the terrace the Romans cut on it in every age."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def tunis(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TUNIS):
        return [_tunis(record, data_dir, data_dir / "web" / release)]


def roman(geography: dict, water: shapely.Geometry) -> tuple[shapely.Geometry, list[dict]]:
    """The ground of the Roman grid's streets on land, and the streets for the index."""
    entry = geography["grid"]
    lines = [line.difference(water) for line in fabric.grid(entry)]
    start, end = place.year(entry["from"]), place.year(entry["to"])
    ground_ = shapely.union_all([line.buffer(entry["street"] / 2 + 0.5, cap_style="flat") for line in lines])
    ways = [{"from": start, "to": end, "width": entry["street"], "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
            for line in lines for piece in shapely.get_parts(line) if piece.length > 20]
    return ground_, ways


def _tunis(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_tunisia.SOURCE_ID, osm_tunisia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    _, water = waters.today(features, inland, surface)
    # Parks and woods that the map draws over the sebkhas and the lake shore: only their land is green.
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    ages = waters.ages(geography, water)
    dry = Dry(ages)
    heights = terrain.bare(surface, water)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    harbours = waters.harbours(geography, water)
    grid, grid_ways = roman(geography, water)

    medina = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] in fabric.MEDINA])
    old = shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]])
    ville = shapely.union_all([place.area(points) for points in geography["ville"]])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, medina, old)
    wet = shapely.prepared.prep(water.buffer(-1.5))
    rows = wings([r for r in rows if not wet.contains(r.middle)], ville)
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    for mosque in small:
        # Most mosques of Tunis are whitewashed under flat roofs, with a square minaret.
        mosque["shape"].update(roofs="flat", colour="white")
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips, *harbours])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]]) if geography["streets"] else shapely.Polygon()
    # Today's water was water in every age, but for the harbours dug later.
    closed = shapely.union_all([closed, water.buffer(3).difference(shapely.union_all([shape for shape, _, _ in harbours]))])
    towns = fabric.towns(geography, features, dry, closed, grid)
    near = shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"] if t["layer"] == "tunis")])
    villages = fabric.villages(geography["villages"], dry, near)
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips, *harbours])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(medina), cKDTree(middles), starts, rail_from=1872, old_from=1700, motorways_from=1985,
                       water=water.buffer(-3), tolerance=1.6)
    for road in roads:
        # A road on land won from the lake came after the land.
        if won := dry.since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 2)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 6) for r in roads if r["width"] in (13, 11) and r["from"] < 1960]
    planted = trees.plant(green, avenues, geography, ages, houses + city.taken_land(taken), standing)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *grid_ways, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Tunis and Carthage", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": tunis}
