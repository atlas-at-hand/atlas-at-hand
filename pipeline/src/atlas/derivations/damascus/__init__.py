"""The city of Damascus, from the Aramaean town of about 1000 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the canals, the walls and the quarters through time are written by hand in
content/damascus. The river and the canals are in river.py, the houses before ours in fabric.py, today's in modern.py,
and the orchards of the Ghouta in trees.py.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.baghdad import mosques
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.damascus import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_syria
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_syria.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came
# later grew into today's city, which spread over the orchards from the 1920s on.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 12 years, so that they reach today:
# the walled city has been lived in all the time.
OLD_YEARS = (-1010, 12)
# The water lies this many metres below its banks.
BELOW = 2.0
# Mecca lies to the south-southeast, so the front of a mosque looks this way.
FRONT = 341.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures, with pieces of one house joined. They take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. "
    "In the old quarters, outlines larger than 1,200 square metres that cover a whole block of houses are left out, and the houses there are "
    "laid out by rule. Earlier houses are laid out by rule, as many in each century as a quarter is thought to have had. The walls follow today's map and the "
    "district of the old city. The Barada and the canals are today's where the map has them, and drawn by hand where it does not. Canals that run in pipes today are open until 1930. The orchards "
    "of the Ghouta are laid out by chance over the land the canals water, with the trees further apart and larger than in a real orchard, "
    "so that there are fewer to draw. Towards the edge of the old town more and more lots are gardens, fewer along the main roads, and "
    "houses stand in broken rows along the roads out of the gates."
)
UNCERTAINTY = (
    "The walled city keeps the outline and the main streets of the Roman town, but almost nothing of the Aramaean and Hellenistic towns under it "
    "has been dug, so their size and their houses are estimates. Where the medieval walls are gone, their line is drawn from the district of the "
    "old city and can be wrong by some tens of metres. The quarters outside the walls are drawn from descriptions and from the oldest maps, and "
    "their edges and the number of their houses in each century are estimates, and so is which of their lots were gardens. The canals of the Ghouta are today's where OpenStreetMap maps them, "
    "and elsewhere drawn by hand from descriptions; their widths are guesses. No single orchard or ordinary house before 1950 is evidence of one in "
    "that place, and the years and heights of most houses since then are estimates. Many houses of the Ghouta and of the quarters around the city were "
    "damaged or destroyed in the war after 2011, and the outlines show those that were mapped before or after. The ground is today's, estimated from a "
    "model of roofs, and can be wrong by several metres. Lesser mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def damascus(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.DAMASCUS):
        return [_damascus(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    """The bare ground, with the Barada and the canals a little below their banks.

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


def _damascus(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_syria.SOURCE_ID, osm_syria.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    running, piped, water = river.today(features, inland, geography["river"])
    waters, valley = river.waters(geography, running, piped, water), river.valley(geography)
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
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, old)
    # Some outlines lie over today's water, where the river runs under a street.
    wet = shapely.prepared.prep(running.buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites, front=FRONT, minaret="mamluk", oldest=1400, tiled=0.08)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])
    # An old house of today on a lot that was a garden came only when the town filled up in the late 19th century.
    late = np.random.default_rng(1870)
    gardens = fabric.Fray(geography, features).gardens(standing)
    standing = [dataclasses.replace(b, start=int(late.integers(1870, 1930))) if garden and b.start < fabric.LATE else b
                for b, garden in zip(standing, gardens, strict=True)]

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed, [s for s, _ in green])
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [*(s for s, _ in green), *_orchards(features)], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1895, old_from=1900, motorways_from=1975,
                       water=running.buffer(-3), tolerance=1.5)
    # Trees line the wide streets of the quarters of the French years and after.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1925) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1965 and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, valley, waters, houses + city.taken_land(taken), standing)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Damascus", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


def _orchards(features: list) -> list[shapely.Polygon]:
    """Today's orchards on the map, which read as wood from far away."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    shapes = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features
              if f.tags.get("landuse") == "orchard" and f.shape.geom_type.endswith("Polygon")]
    return [part for shape in shapes for part in place.polygons(shape) if part.area > 2000]


STEPS = {"city": damascus}
