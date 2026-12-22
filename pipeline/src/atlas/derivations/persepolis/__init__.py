"""Persepolis and its plain, from the potters of Tol-e Bakun to Marvdasht and the site of today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls of Istakhr and the quarters of each age are written by hand in content/persepolis. The rivers and canals
come from damascus/river.py. The houses before ours are in fabric.py, today's in modern.py, and the trees in trees.py. The terrace is a landmark of
its own on an estimate of the slope it was built on, so that the ground before 518 BCE has no terrace, and what stands on it takes its height
from `level` in landmarks.yaml.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.interpolate import griddata
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.damascus import river
from atlas.derivations.persepolis import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iran
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iran.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's towns.
LATER = 1900
# The codes of the older cover start before the first houses and have steps of 28 years, so that they reach the 20th century.
OLD_YEARS = (-5020, 28)
# The water lies this many metres below its banks.
BELOW = 1.2
# The plain ends where the ground is this high in metres above the sea or steeper than this, as rise over run.
FOOT, STEEP = 1660.0, 0.07
# How far around the terrace a satellite's heights are blurred by its walls, in metres, and how far the rock stays below its top.
BLUR, UNDER = 34.0, 1.2
# The name of the place in each age. Nobody knows the name of the first village, today's Tol-e Bakun.
NAMES = [{"name": "Tol-e Bakun", "until": -518}, {"name": "Parsa", "until": -200}, {"name": "Istakhr", "until": 1044}, {"name": "Chehel Minar", "until": 1800}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: halls of columns under flat roofs of timber between walls of "
    "mud brick, stairs, gates with bulls, tombs cut into the cliff. The halls stand on the terrace at the places of their ruins on OpenStreetMap. "
    "Where only the place or a description is known, the rest is a plain reconstruction. The terrace is drawn as a building on an estimate of the "
    "slope that was there before it, between the plain and the hill. Today's buildings are the outlines of OpenStreetMap, which "
    "has only a part of them. The rest are laid out by rule on lots between today's streets, as dense and as high as satellites measured. In Marvdasht they take their years from the growth of the population "
    "since 1935, those by the first streets first, and in the villages from chance. Earlier houses are laid out by rule in quarters drawn by hand, "
    "as many in each century as each quarter is thought to have had. The villages of the plain are houses along a few lanes with walled gardens. "
    "The rivers and canals are today's at all dates, the rivers drawn as wide as their beds. Orchards are laid out by chance over the plain, and "
    "wild pistachios and almonds over the hills."
)
UNCERTAINTY = (
    "Every house before about 1950 is an estimate: no single one is evidence of a house in that place. So is every house of today that is not on OpenStreetMap. The town below the terrace is known from "
    "surveys and a few digs, so where its quarters and gardens lay and how full they were are estimates. How the halls were roofed and how high "
    "their walls stood is reconstructed from their bases, doors and columns, and from the tombs, which copy a palace front. How fast the walls of "
    "mud brick fell after the fire of 330 BCE, and when each column fell, is known only from a few travellers. The wall of Istakhr is drawn from its "
    "length and width, not from a plan of its line. Which kings lie in the tombs without a name is a tradition of scholars. The rivers have moved in "
    "their beds, and not each of today's canals is old. The years of most houses of today are estimates. The ground is today's, estimated from a "
    "model of the surface, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def persepolis(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PERSEPOLIS):
        return [_persepolis(record, data_dir, data_dir / "web" / release)]


def ravine(feature) -> bool:
    """A stream bed in the hills that is dry most of the year."""
    return feature.tags.get("intermittent") == "yes" and feature.tags.get("waterway") in ("stream", "ditch", "drain")


def before_terrace(grid: np.ndarray, half: float, outline: BaseGeometry, top: float) -> np.ndarray:
    """The ground as it may have sloped before the terrace: straight from the plain to the hill between the edges of what the terrace blurs."""
    x, y = ground.centres(half, grid.shape[0])
    west, south, east, north = outline.buffer(4 * BLUR).bounds
    near = (x > west) & (x < east) & (y > south) & (y < north)
    px, py, z = x[near], y[near], grid[near]
    away = shapely.distance(outline, shapely.points(px, py))
    # The hill east of the terrace is rock that nobody built, so its heights count close to the terrace.
    hill = px > outline.bounds[2] - 60
    known = (away > BLUR) | (hill & (away > 8))
    slope = griddata(np.column_stack([px[known], py[known]]), z[known], np.column_stack([px, py]), method="linear")
    slope = np.where(np.isnan(slope), z, slope)
    inside = away < 5
    out = np.where(known, z, np.minimum(z, slope))
    out = np.where(inside, np.minimum(slope, top - UNDER), out)
    grid = grid.copy()
    grid[near] = out
    return grid


def cleared_ground(grid: np.ndarray, half: float, cuts: list[tuple[BaseGeometry, float]]) -> np.ndarray:
    """The ground dug or cut down to a level before the cliffs, where a satellite's heights run the rock into the plain. Its edges rise one in two."""
    x, y = ground.centres(half, grid.shape[0])
    grid = grid.copy()
    for area, level in cuts:
        west, south, east, north = area.buffer(60).bounds
        near = (x > west) & (x < east) & (y > south) & (y < north)
        away = shapely.distance(area, shapely.points(x[near], y[near]))
        grid[near] = np.where(away < 60, np.minimum(grid[near], level + away / 2), grid[near])
    return grid


def _heights(data_dir: Path, water: BaseGeometry, terrace: BaseGeometry, top: float, cuts: list[tuple[BaseGeometry, float]]) -> ground.Ground:
    """The bare ground, with the rivers a little below their banks, without the terrace and with the courts before the tombs.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    bare = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(cleared_ground(before_terrace(np.where(wet, grid - BELOW, grid), half, terrace, top), half, cuts))
    return ground.Ground(*grids)


def plain(heights: ground.Ground) -> BaseGeometry:
    """The flat land between the hills, which the rivers and canals water."""
    from affine import Affine
    from rasterio.features import shapes

    grid = ndimage.gaussian_filter(heights.all, 3)
    step = 2 * place.HALF / grid.shape[0]
    flat = (np.hypot(*np.gradient(grid, step)) < STEEP) & (grid < FOOT)
    flat = ndimage.binary_opening(flat, iterations=4)
    found = [shapely.geometry.shape(s) for s, v in shapes(flat.astype(np.uint8), transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if v == 1]
    return shapely.make_valid(shapely.union_all([s.simplify(step) for s in found if s.area > 300_000])).buffer(0)


def _canals(features: list, valley: BaseGeometry) -> list:
    """The rivers and canals of the plain as lines, for the trees along them."""
    out = []
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("canal", "ditch", "stream", "river") and not f.tags.get("tunnel"):
            line = place.plane(f.shape)
            if line.length > 150 and valley.intersects(line):
                out.append(line)
    return out


def _persepolis(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = [f for f in city.osm(data_dir, osm_iran.SOURCE_ID, osm_iran.FILE) if not ravine(f)]
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The protected ground around the ruins is bare earth, not a park.
    reserve = shapely.union_all([place.area(a) for a in geography["bare"]])
    green = [(shape, dense) for shape, dense in green if shape.intersection(reserve).area < 0.5 * shape.area]
    running, piped, water = river.today(features, inland, geography["river"])
    waters = river.waters(geography, running, piped, water)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    dry = Dry(waters)
    raised = next(e for e in entries if e["id"] == "terrace")
    terrace = place.area(raised["shape"]["trace"])
    heights = _heights(data_dir, running, terrace, raised["level"], [(place.area(c["area"]), c["level"]) for c in geography["cuts"]])
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks([e for e in entries if "level" not in e], features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    # What stands on the terrace, or is cut into the cliff, says itself how high it lies.
    for mark, entry in zip(marks, entries, strict=True):
        if "level" in entry:
            mark["at"][2] = float(entry["level"])
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    valley = plain(heights).intersection(window)
    # Mappers draw the outlines of ruins as buildings, and satellites take bare ground for built-up ground.
    kept = shapely.union_all([running.buffer(5), reserve, *(place.area(a) for a in geography["digs"]), *(shape for shape, _, end in taken if end >= place.NOW)])
    # Bare rock looks built up from space, and nobody lives in the park below the terrace.
    empty = window.difference(valley).union(shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["to"]) >= place.NOW]).buffer(120))
    houses_now = modern.buildings(features, {e["osm"] for e in entries if "osm" in e}, kept, empty, data_dir, geography)
    standing = landmarks.cleared(houses_now, [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, dry, closed, heights)
    areas = [place.area(t["area"]) for t in geography["towns"]]
    village = fabric.villages(geography, dry, shapely.union_all([closed, *areas]))
    near = shapely.union_all([*(a.buffer(150) for a in areas), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    # The hamlets of the farmers have no garden walls, and the gardens of the kings no hamlets.
    parks = shapely.union_all([place.area(g["area"]) for g in geography["gardens"]])
    before = landmarks.cleared([*towns, *village.houses, *village.walls, *fabric.farms(valley, near.union(parks), dry)], [*taken, *squares, *strips])
    before += fabric.ruins(geography, [*before, *standing], dry)
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley.difference(reserve), water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=2009, old_from=1935, motorways_from=1971,
                       water=running.buffer(-3), tolerance=1.5, earliest=1930)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 10) for r in roads if r["width"] >= 11 and r["from"] < 1990]
    walls = {id(h) for h in houses if h.kind == "mudbrick" and h.height < 2.5 and h.shape.interiors}
    planted = trees.plant(green, geography, valley.difference(reserve), waters, [h for h in houses if id(h) not in walls] + city.taken_land(taken),
                          _canals(features, valley), avenues, village.gardens, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], water), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Persepolis", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} of the towns), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": persepolis}
