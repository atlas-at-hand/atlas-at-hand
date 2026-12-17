"""The city of Fez, from the valley before its founding in 789 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the river's channels and the quarters through time are written by hand in
content/fez. The river is in river.py, the houses before ours in fabric.py, today's in modern.py, the lesser mosques in
mosques.py, and the gardens, olive groves and the trees in the courts in trees.py.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.river import Dry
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
from atlas.derivations.damascus import river as damascus_river
from atlas.derivations.fez import fabric, modern, mosques, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_morocco
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_morocco.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came
# later grew into today's city, which spread over the gardens and the plain from the 1910s on.
LATER = 1912
# The codes of the older cover start before the city's first year and have steps of 6 years, so that they reach today:
# the medina has been lived in all the time.
OLD_YEARS = (740, 6)
# The water lies this many metres below its banks.
BELOW = 1.5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures, with pieces of one house joined and rows cut into lots. They take their height from the "
    "mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from "
    "hand-drawn outlines of the older city, whose edges are made ragged. Inside the walls of the medina, only outlines with a name or a use "
    "are kept, and the houses there are laid out by rule between today's lanes, wall to wall around their courts. In the ville nouvelle, "
    "outlines larger than 1,500 square metres are cut into the wings of a block of flats around its court. Earlier houses are laid out by "
    "rule too, as many in each century as a quarter is thought to have had, whole patches filling or emptying together, and towards the walls "
    "more and more of their lots are gardens. The walls "
    "that stand follow today's map, and the lost ones are drawn by hand. The river and its branches are today's where the map has them, open "
    "until the middle of the 20th century where they now run under streets. The channels inside the medina are drawn by hand. The gardens of "
    "the valley and the olive groves of the hills are laid out by chance in areas drawn by hand, with the trees further apart and larger than "
    "in a real grove, so that there are fewer to draw."
)
UNCERTAINTY = (
    "Almost nothing of the Idrisid towns has been dug, so their size, their walls and their houses are estimates. The lines of the lost walls "
    "of the 9th to 12th centuries are drawn from descriptions and can be wrong by a hundred metres or more. The edges of the quarters outside "
    "the walls, the number of houses in each century and which lots were gardens are estimates. The river's channels inside the medina are "
    "only sketched: the real ones were many more and narrower, and most of their courses are not known to this atlas. When each stretch of "
    "the river was covered is a guess. The gardens and groves are not evidence of one in any single place. The houses of today's medina "
    "are laid out by rule too, so they show its grain, and no single one is evidence of a house in its place. The years and heights of most "
    "houses since 1950 are estimates. The ground is today's, estimated from a model of roofs, and can be wrong by several metres. Lesser "
    "mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


# The streets of the ville nouvelle that trees line.
STREETS = {"tertiary", "residential", "unclassified", "living_street"}


def fez(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.FEZ):
        return [_fez(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    """The bare ground, with the river a little below its banks.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    bare = terrain.bare(surface, shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return ground.Ground(*grids)


def walls(geography: dict, features: list) -> dict:
    """The geography with the walls of the map given to the entries whose `within` holds them, each to the first."""
    lines = [place.plane(f.shape) for f in features if f.tags.get("barrier") == "city_wall" and f.shape.geom_type == "LineString"]
    out = []
    for entry in geography["walls"]:
        if "within" in entry:
            area = place.area(entry["within"])
            shapely.prepare(area)
            held = [area.contains(line.interpolate(0.5, normalized=True)) for line in lines]
            entry = {**entry, "lines": [line for line, inside in zip(lines, held, strict=True) if inside]}
            lines = [line for line, inside in zip(lines, held, strict=True) if not inside]
        out.append(entry)
    return {**geography, "walls": out}


def _fez(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_morocco.SOURCE_ID, osm_morocco.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    running, piped, water = river.today(features, inland, geography["river"])
    waters, valley = damascus_river.waters(geography, running, piped, water), river.valley(geography)
    dry = Dry(waters)
    heights = _heights(data_dir, running)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(walls(geography, features), features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    medina = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t.get("walled") and t["style"] in fabric.MEDINA])
    ville = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] == "modern"])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, old, medina)
    # Some outlines lie over today's water.
    wet = shapely.prepared.prep(running.buffer(-1.5))
    rows = modern.wings([r for r in rows if not wet.contains(r.middle)], ville)
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])
    # An old house of today on a lot that was a garden came only when the medina filled up after 1912.
    late = np.random.default_rng(1912)
    fray = fabric.Fray(geography, features)
    gardens = fray.gardens(standing)
    standing = [dataclasses.replace(b, start=int(late.integers(1915, 1970))) if garden and b.start < fabric.LATE else b
                for b, garden in zip(standing, gardens, strict=True)]

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]]) if geography["streets"] else shapely.Polygon()
    towns = fabric.towns(geography, features, dry, closed, [s for s, _ in green])
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    fields = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.tags.get("landuse") in ("farmland", "orchard", "vineyard", "meadow") and f.shape.geom_type.endswith("Polygon")]
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], [p for f in fields for p in place.polygons(f)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1923, old_from=1900, motorways_from=1990,
                       water=running.buffer(-2), tolerance=1.5)
    # Trees line the avenues and the streets of the ville nouvelle.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1920) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1965 and np.hypot(*r["points"][0]) < 6000]
    shapely.prepare(ville)
    avenues += [(line, 1935) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in STREETS
                for line in [place.plane(f.shape)] if ville.contains(line.interpolate(0.5, normalized=True))]
    planted = trees.plant(green, avenues, geography, valley, waters, houses + city.taken_land(taken), standing, fray)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Fez", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": fez}
