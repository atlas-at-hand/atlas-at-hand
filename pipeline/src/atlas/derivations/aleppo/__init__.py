"""The city of Aleppo, from the town around the temple of the storm god in 2500 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the aqueduct, the quarters through time and the damage of the war are written by hand in
content/aleppo. The Quwayq comes from damascus/river.py. The houses before ours are in fabric.py, today's in modern.py, what the war of
2012 to 2016 destroyed in war.py, and the orchards and groves in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.aleppo import fabric, modern, trees, war
from atlas.derivations.baghdad import mosques
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.damascus import fabric as damascus_fabric
from atlas.derivations.damascus import river
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_syria
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_syria.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into
# today's city.
LATER = 1900
# From this year on no grass grows between the houses of the old quarters, a guess.
BARE = 1880
# The codes of the older cover start before the city's first year and have steps of 18 years, so that they reach today.
OLD_YEARS = (-2510, 18)
# The water lies this many metres below its banks.
BELOW = 1.5
# The flat top of the citadel's hill and the bottom of its moat, in metres above the sea. The streets around it lie at 391 to 406.
CITADEL, MOAT = 436.0, 382.0
# How wide the steep outer side of the moat is, and from where to where beyond it the model of roofs, which blurs the hill, gives way to
# a plane through the streets around.
BANK, BLUR = 8.0, (70.0, 170.0)
# Mecca lies almost to the south, so the front of a mosque looks this way.
FRONT = 350.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, many on their outlines in OpenStreetMap. Where only the place "
    "or a description is known, the rest is a plain reconstruction. Today's houses are OpenStreetMap's outlines, which cover nearly the whole city. Their years come "
    "from hand-drawn outlines of the older city, and outside them from the growth of the population: houses near the town and the villages, and those that "
    "satellites saw early, come first. Their heights are the mean of each hectare. Earlier houses are laid out by rule, as many in each century as a quarter is thought to "
    "have had, wall to wall around courts in blocks between today's lanes. The walls of the Middle Ages run between the gates, whose places are known, and those of "
    "Hellenistic Beroea on the oldest part of that line. The hill of the citadel, with its moat, has today's shape at all dates: its "
    "outlines come from OpenStreetMap, and its top is made level at 436 metres above the sea. The aqueduct from Hailan follows the slope of today's ground "
    "with an even fall. What the war of 2012 to 2016 destroyed is laid out by chance: in areas drawn by hand along the front line and in the east a share of the houses "
    "falls and leaves broken walls or rubble, until a new house comes. The orchards along the Quwayq and the groves on the plain are laid out by chance, with the trees "
    "further apart and larger than in a real orchard, so that there are fewer to draw."
)
UNCERTAINTY = (
    "How much of the city was built on in each century is an estimate. Nobody has excavated the town of the Bronze Age under the houses of today, so its outline and all its houses are guesses, and "
    "so is the east side of Beroea. The hill of the citadel was lower and less steep in the first ages than it is drawn here, as its slope was cut and paved in the Middle Ages. The walls "
    "can be wrong by some tens of metres, and by more where nothing of them is left. The course of the aqueduct is an estimate, and the bed of the Quwayq is today's at all dates, although it was made "
    "straight in places. The quarters outside the walls are drawn from descriptions. Which houses the earthquakes and the war destroyed is not taken from any "
    "record but for the few that the map shows as ruins, and neither are the years in which ruins were cleared. No ordinary house or orchard here is evidence of one in that place, and the years and "
    "heights of most houses are estimates. Lesser mosques have their true place and size but an estimated year and look. The ground is today's, estimated from a model of roofs, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def aleppo(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ALEPPO):
        return [_aleppo(record, data_dir, data_dir / "web" / release)]


def dry_bed(feature) -> bool:
    """A stream bed that holds water only after rain."""
    return feature.tags.get("waterway") in ("stream", "ditch", "drain") and feature.tags.get("intermittent") == "yes"


def new_canal(feature, names: list[str]) -> bool:
    """A canal or ditch without a name, which are those of the irrigation works of the late 20th century."""
    return feature.tags.get("waterway") in ("canal", "ditch", "drain") and not {feature.tags.get("name"), feature.tags.get("name:en")} & set(names)


def hill(features: list, geography: dict) -> tuple[shapely.Polygon, shapely.Polygon, shapely.Polygon]:
    """The top of the citadel's hill, the foot of its slope, and the outer edge of its moat."""
    ids = {k: v for k, v in geography["hill"].items() if k in ("top", "foot")}
    shapes = {f.id: shapely.Polygon(shapely.get_parts(place.plane(f.shape))[0].exterior) for f in features
              if f.id in ids.values() and f.shape.geom_type.endswith("Polygon")}
    foot = shapes[ids["foot"]]
    return shapes[ids["top"]], foot, foot.buffer(geography["hill"]["moat"])


def street_before(gate: dict, by: float = 14.0) -> tuple[float, float]:
    """A place in the street, `by` metres before the outer tower of the citadel's entrance."""
    turn = np.radians(gate["turn"])
    return gate["at"][0] + np.sin(turn) * by, gate["at"][1] + np.cos(turn) * by


def raised(grid: np.ndarray, x: np.ndarray, y: np.ndarray, shapes: tuple[shapely.Polygon, shapely.Polygon, shapely.Polygon]) -> np.ndarray:
    """The ground with the hill of the citadel and its moat in the shape they have today."""
    top, foot, edge = shapes
    near = shapely.contains_xy(shapely.box(*edge.buffer(BLUR[1] + 60).bounds), x, y)
    points = shapely.points(x[near], y[near])
    beyond = shapely.distance(edge, points)
    # The streets around the moat, as a plane.
    ring = beyond > BLUR[1] - 60
    basis = np.column_stack([x[near], y[near], np.ones(near.sum())])
    plane = basis @ np.linalg.lstsq(basis[ring], grid[near][ring], rcond=None)[0]
    part = np.clip((beyond - BLUR[0]) / (BLUR[1] - BLUR[0]), 0, 1)
    height = plane * (1 - part) + grid[near] * part
    moat = shapely.contains(edge, points)
    height = np.where(moat, np.maximum(MOAT, plane - (plane - MOAT) * shapely.distance(edge.exterior, points) / BANK), height)
    up, down = shapely.distance(foot.exterior, points), shapely.distance(top, points)
    slope = shapely.contains(foot, points)
    height = np.where(slope, MOAT + (CITADEL - MOAT) * up / np.maximum(up + down, 1e-6), height)
    out = grid.copy()
    # The walls hold the hill, so the ground drops behind them.
    out[near] = np.where(shapely.contains(top.buffer(-3), points), CITADEL, height)
    return out


def _heights(data_dir: Path, water: shapely.Geometry, shapes: tuple) -> ground.Ground:
    """The bare ground, with the Quwayq a little below its banks, and the citadel's hill.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    bare = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(raised(np.where(wet, grid - BELOW, grid), x, y, shapes))
    return ground.Ground(*grids)


def _aleppo(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    geography, entries = place.content("geography"), place.content("landmarks")
    every = [f for f in city.osm(data_dir, osm_syria.SOURCE_ID, osm_syria.FILE) if not dry_bed(f)]
    names = geography["river"]["barada"]["names"]
    features = [f for f in every if not new_canal(f, names)]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    inland, green, _ = city.land(features)
    running, piped, water = river.today(features, inland, geography["river"])
    # The canals of our time come with the reservoirs (`ponds_from`).
    canals = river.today([f for f in every if new_canal(f, names)], [], geography["river"])[0]
    water = water.union(canals)
    waters, valley = river.waters(geography, running, piped, water), river.valley(geography).intersection(window)
    dry = Dry(waters)
    shapes = hill(features, geography)
    heights = _heights(data_dir, running, shapes)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    # The entrance of the citadel begins at the street, and its bridge crosses the moat, which is lower.
    gate = next(m for m in marks if m["id"] == "citadel-gate")
    gate["at"][2] = round(float(heights.at(*street_before(gate))[0]), 1)
    # No house leans on the walls of the citadel, inside or outside.
    taken.append((shapes[0].buffer(9).difference(shapes[0].buffer(-5)), place.here().first, place.NOW))
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    # Nobody builds on the slope of the citadel or in its moat. The slope is grass until it is cased with stone.
    slope = shapes[2].difference(shapes[0])
    paved = [*squares, (slope, place.year(geography["hill"]["cased"]), place.NOW)]
    squares.append((slope, place.here().first, place.NOW))
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    wet = shapely.prepared.prep(running.buffer(-2))
    rows, fallen = modern.mapped(features, {e["osm"] for e in entries if "osm" in e})
    rows = [r for r in rows if not wet.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites, front=FRONT, minaret="mamluk", oldest=1400, tiled=0.08)
    taken += small_land
    kept = [*taken, *squares, *strips]
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), kept)

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed, [s for s, _ in green])
    villages = damascus_fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    before = landmarks.cleared([*towns, *villages, *damascus_fabric.farms(valley, near, dry)], kept)
    houses = war.struck([*standing, *landmarks.replaced(before, standing)], geography, fallen)
    # Nothing grows between the houses of the old quarters, nor where the war's rubble lies.
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] == "old"])
    quarters = quarters.difference(shapely.union_all([shapes[2], *(place.area(g["area"]) for g in geography["gardens"])]))
    rubble = shapely.union_all([b.shape.buffer(8) for b in houses if 2012 <= b.end < 2017])
    paved += [(shapes[0], place.here().first, place.NOW), (quarters, BARE, place.NOW), (rubble, 2012, place.NOW)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(window, water, standing), valley=[window])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1906, old_from=1955, motorways_from=1975,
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
    product = city.publish(root, records, parts, title="Aleppo", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    ruined = {(round(x), round(y)) for x, y in (b.shape.centroid.coords[0] for b in houses if b.end in range(2012, 2017))}
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(ruined):,} fallen in the war), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": aleppo}
