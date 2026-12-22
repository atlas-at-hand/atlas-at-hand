"""Susa, from the first town and its high terrace to the capital of Elam, the palace of Darius, the city of silk and sugar and today's Shush,
for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the streets and the quarters of each age are written by hand in content/susa. The rivers are in
river.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py. The mounds are today's at all dates, but the
pits of the excavators are filled, and the mound of the palace is made level (`mended`).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.susa import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iran
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iran.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's town.
LATER = 1900
# The codes of the older cover start before the first houses and have steps of 26 years, so that they reach the 20th century.
OLD_YEARS = (-4600, 26)
# The water lies this many metres below its banks.
BELOW = 1.5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: temples of mud brick, columned halls under flat roofs, the "
    "tomb of Daniel, the castle of the archaeologists. The palaces of the Persian kings stand at the places of their ruins on OpenStreetMap, and the "
    "temples and digs follow plans by Zunkir (Wikimedia Commons, CC BY-SA 4.0). Where only the place or a description is known, the rest is a plain "
    "reconstruction. Today's buildings are the outlines of OpenStreetMap, which has only a few hundred of them. The rest are laid out by rule on lots "
    "between today's streets, as dense and as high as satellites measured, and take their years from the growth of the population, those by the tomb of "
    "Daniel and the first streets first. Earlier houses are laid out by rule in quarters drawn by hand, as many in each century as each quarter is "
    "thought to have had. Houses that ended when the city was sacked become heaps. The rivers are today's at all dates. Trees are laid out by chance, "
    "thickest near the water."
)
UNCERTAINTY = (
    "Every house before about 1950 is an estimate: no single one is evidence of a house in that place. So is every house of today that is not on "
    "OpenStreetMap. Most streets of the old city are estimates, and so is how full each mound was in each century. The early excavators took down "
    "whole layers without recording them, so the temples on the Acropolis are known from bricks and objects more than from walls. The ziggurat was "
    "never found, and its place is a guess. How high the walls and columns of the palaces stood is reconstructed from their bases. Nobody has found "
    "where most people lived under the Persian kings. The ground is today's at all dates, estimated from a model of the surface, and can be wrong by "
    "several metres: the mounds were much lower when the first town stood there, the pits of the excavators are filled here, and the mound of the "
    "Apadana is drawn as level as Darius made it. The rivers have moved in their beds. Years before 1000 BCE follow the middle chronology. The years of "
    "most houses of today are estimates."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); plans of Susa after Zunkir (Wikimedia Commons, CC BY-SA 4.0); heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def susa(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SUSA):
        return [_susa(record, data_dir, data_dir / "web" / release)]


def filled(grid: np.ndarray, half: float, area: BaseGeometry, reach: float) -> np.ndarray:
    """The ground of a mound without its pits: what is narrower than `reach` metres is filled up to its rim. No ground is lowered."""
    cell = 2 * half / grid.shape[0]
    x, y = ground.centres(half, grid.shape[0])
    west, south, east, north = area.buffer(reach).bounds
    rows, columns = np.any((y > south) & (y < north), axis=1), np.any((x > west) & (x < east), axis=0)
    part = grid[np.ix_(rows, columns)]
    inside = shapely.contains_xy(area, x[np.ix_(rows, columns)], y[np.ix_(rows, columns)])
    # Outside the mound counts as low ground, so that its slopes stay as they are.
    size = max(3, round(reach / cell) // 2 * 2 + 1)
    closed = ndimage.grey_closing(np.where(inside, part, part.min()), size=size)
    out = grid.copy()
    out[np.ix_(rows, columns)] = np.where(inside, np.maximum(part, ndimage.gaussian_filter(closed, 12 / cell)), part)
    return out


def mended(heights: ground.Ground, geography: dict) -> ground.Ground:
    """The ground with the pits of the excavators filled, and flat where Darius levelled a mound."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        for pit in geography["pits"]:
            grid = filled(grid, half, place.area(pit["area"]), pit["reach"])
        grids.append(grid)
    return ground.levelled(ground.Ground(*grids), [(place.area(f["area"]), f["level"]) for f in geography["levelled"]], margin=30.0)


def with_mounds(bare: np.ndarray, surface: np.ndarray, half: float, mounds: BaseGeometry, margin: float = 40.0) -> np.ndarray:
    """The bare ground, but the surface itself on the mounds, whose steep sides terrain.bare takes for houses and cuts off. Nothing is built there today."""
    x, y = ground.centres(half, bare.shape[0])
    away = shapely.distance(mounds, shapely.points(x.ravel(), y.ravel())).reshape(x.shape)
    share = np.clip(1 - away / margin, 0, 1)
    return bare * (1 - share) + ndimage.gaussian_filter(surface, 10 / (2 * half / bare.shape[0])) * share


def _heights(data_dir: Path, rivers: BaseGeometry, geography: dict) -> ground.Ground:
    """The bare ground, with the rivers a little below their banks. terrain.bare puts water at the level of the sea, so it is given none."""
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    bare = terrain.bare(surface, shapely.Polygon())
    mounds = shapely.union_all([place.area(a) for a in geography["mounds"]])
    grids = []
    for grid, top, half in ((bare.all, surface.all, place.HALF), (bare.inner, surface.inner, place.INNER)):
        grid = with_mounds(grid, top, half, mounds)
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(rivers.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return mended(ground.Ground(*grids), geography)


def _susa(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iran.SOURCE_ID, osm_iran.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # The protected ground around the ruins is bare earth, and the reserves by the rivers are thickets, not parks.
    reserve = shapely.union_all([place.area(a) for a in geography["bare"]])
    green = [(shape, dense) for shape, dense in green if shape.area < 1_000_000 and shape.intersection(reserve).area < 0.5 * shape.area]
    rivers, waters = river.waters(features, inland, geography["river"])
    valley = place.area(geography["valley"]).intersection(window)
    heights = _heights(data_dir, rivers, geography)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, rivers)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    # Mappers draw the outlines of ruins as buildings, and satellites take bare ground for built-up ground.
    kept = shapely.union_all([waters.today.buffer(4), reserve, *(shape for shape, _, end in taken if end >= place.NOW)])
    standing = landmarks.cleared(modern.buildings(features, {e["osm"] for e in entries if "osm" in e}, kept, data_dir, geography), [*taken, *squares, *strips])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(120), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    before = [*towns, *fabric.villages(geography, waters, closed), *fabric.farms(valley, near, waters)]
    before = landmarks.cleared(before, [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [waters.today], [s for s, _ in green], cairo_modern.fields(valley.difference(reserve), waters.today, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1929, old_from=1935, motorways_from=1970,
                       water=waters.today.buffer(-3), tolerance=1.5, earliest=1905)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1955) + 10) for r in roads if r["width"] >= 9 and r["from"] < 1995]
    planted = trees.plant(green, geography, valley, rivers, river.large(features, geography["river"]), waters, houses + city.taken_land(taken), avenues)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], rivers), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Susa", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": susa}
