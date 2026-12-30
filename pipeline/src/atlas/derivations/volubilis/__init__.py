"""Volubilis, from the Mauretanian town to the ruins, with Moulay Idriss Zerhoun beside it, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the streets and the quarters of each age are written by hand in
content/volubilis. The streams are in river.py, the houses before ours in fabric.py, today's in modern.py, and the olive
groves and woods in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.volubilis import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_morocco
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_morocco.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later is
# the growth of Moulay Idriss and the villages.
LATER = 1912
# The codes of the older cover start before the first town and have steps of 10 years, so that they reach today, when the
# old quarters of Moulay Idriss still stand.
OLD_YEARS = (-310, 10)
# The streams lie this many metres below their banks.
BELOW = 0.8
# The years in which the houses of each age stand between the streets of their time.
AGES = {"mauretanian": (-298, 55), "roman": (60, 420), "walila": (570, 1000), "merinid": (1300, 1480), "idriss": (800, 1900)}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: the basilica, the Capitol, the arch, the arcades of the main "
    "street, the houses with their courts, the gates and the baths, whole, as ruins, and as the digs left them. Where only the place or a "
    "description is known, the rest is a plain reconstruction. Places, outlines and walls were read by eye off the plans that the archaeologists and "
    "Wikimedia Commons have published, and set on the ground by the ruins that OpenStreetMap has too. The other houses are laid out by rule in "
    "quarters, as many in each century as each quarter is thought to have had. When the town fell they become low heaps, and in the blocks that were "
    "dug the feet of walls come back, room by room, from the year of the dig. The houses of Moulay Idriss stand by rule between today's lanes. "
    "Around it, today's buildings are Overture Maps' outlines; they take their height from the mean of their hectare, as satellites measured it in "
    "2018, and their year from the growth of the built-up ground since 1975. The olive groves lie where OpenStreetMap has orchards today, and more "
    "or fewer of them were planted in other ages."
)
UNCERTAINTY = (
    "Every house before our time that has no name is an estimate: no single one is evidence of a house in that place. Less than half of the ruins have been "
    "dug, and hardly anything of the western quarter, so its streets are guesses. Of the Mauretanian wall 77 metres are known, and the "
    "rest of its line is a guess. The heights of nearly all buildings, how many columns stood in each century, and the years in which single "
    "houses were built, left and dug are estimates. The great earthquake is only dated to the late 4th or early 5th century, and the wall of "
    "Walila to the 5th or 6th. Whose court it was by the river, and whether Arab soldiers lived by the west gate, are the archaeologists' "
    "interpretations. The size of Moulay Idriss before 1936, its older shrines, the villages, the country roads and the size of the olive groves in "
    "each age are estimates. The ground is today's at all dates, estimated from a model of the surface, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def volubilis(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.VOLUBILIS):
        return [_volubilis(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    """The bare ground, with the streams a little below their banks.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    bare = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return ground.Ground(*grids)


def _closed(geography: dict) -> dict[str, shapely.Geometry]:
    """The ground of the streets of each age, where no house stands."""
    out = {}
    for age, (first, last) in AGES.items():
        rows = [s for s in geography["streets"] if place.year(s["from"]) < last and place.year(s["to"]) > first]
        out[age] = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 0.8, cap_style="flat") for s in rows])
    return out


def _volubilis(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_morocco.SOURCE_ID, osm_morocco.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    running, waters = river.waters(features, inland, geography["river"])
    dry = Dry(waters)
    heights = _heights(data_dir, running)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors, margin=10)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    closed = _closed(geography)
    standing = landmarks.cleared(modern.buildings(modern.outlines(data_dir, features, set(), geography), data_dir, geography), [*taken, *squares, *strips])
    now = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2) for s in geography["streets"] if place.year(s["to"]) >= place.NOW])
    towns = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([towns.buffer(120), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 80) for v in geography["villages"])])
    fields = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("landuse") in ("farmland", "orchard", "vineyard", "meadow") and f.shape.geom_type.endswith("Polygon")]
    land = shapely.union_all(fields)
    before = [*fabric.towns(geography, features, closed), *fabric.laid_open(geography, now), *fabric.villages(geography, dry, towns), *fabric.farms(land, near, dry)]
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # Neither heaps nor the feet of walls pave the ground around them.
    paved = [b for b in houses if b.paved]
    ground.write_cover(folder / "cover.webp", paved, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [waters.today], [s for s, _ in green], [p for f in fields for p in place.polygons(f)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1923, old_from=1900, motorways_from=1990,
                       water=running.buffer(-1), tolerance=1.5, earliest=1912)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 10) for r in roads if r["width"] in (13, 11) and _in_town(r, middles)]
    planted, stands = trees.plant(features, [s for s, dense in green if dense == city.WOODS["forest"]], [f for f in fields if f.geom_type.endswith("Polygon")], avenues, geography, waters.today,
                                  houses + city.taken_land(taken), towns)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    # The lengths of one arcade have their name only once.
    minor = {e["id"] for e in entries if e.get("minor")}
    small = [{key: m[key] for key in ("at", "turn", "shape", "phases")} for m in marks if m["id"] in minor]
    marks = [m for m in marks if m["id"] not in minor]
    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], running, every=20), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Volubilis", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(before):,} older), {len(planted):,} trees and {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _in_town(road: dict, houses: np.ndarray) -> bool:
    """Whether houses stand along the whole road."""
    near = cKDTree(houses).query_ball_point([p[:2] for p in road["points"]], 110, return_length=True)
    return bool((near >= 8).all())


STEPS = {"city": volubilis}
