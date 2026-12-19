"""The city of Venice and its lagoon, from Roman Altinum to today, for the map close up (atlas/derivations/city).

Today's buildings, water and marshes come from OpenStreetMap, the ground from TINITALY. The landmarks, the stages, the
growth of the islands, the land made in the lagoon, the eras of today's houses, the fires, the lost quarters, the
villages and the bridges before today's are written by hand in content/venice. The water of each age is in waters.py,
today's houses in modern.py, the houses before them in fabric.py and the bridges in bridges.py.
"""

from __future__ import annotations

import gc
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import rasterio
import shapely
import shapely.prepared
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.tokyo import waters as tokyo_waters
from atlas.derivations.venice import bridges, fabric, modern, waters
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, osm_nord_est, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_nord_est.SOURCE_ID, tinitaly.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "The Venetian Lagoon", "until": 811}]
# The ground under the water, and on the salt marshes where the model has no heights, in metres above the sea.
BED, MARSH = -0.6, 0.25
# Farms on the mainland and on the larger islands: the years in which they began and ended, how many, and their sides.
FARMS = (((-99, 100, 400, 600), 60, (12, 22)), ((900, 1300, 1700, 1950), 160, (10, 20)), ((1500, 1700, 1950, 2026), 90, (12, 24)))
MIXED = {"round": 0.75, "pine": 0.15, "cypress": 0.1}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings have their outlines, and some their floors and years, from OpenStreetMap. Where "
    "it gives no year, a house takes one from rules for its part of the city, or on the mainland from the growth of the built-up ground "
    "that satellites saw since 1975. Houses before today's stand on today's outlines, cut into lots where a later building took several, "
    "from the year the town reached the place, which is drawn as circles around the first churches for five dates. They are of wood at "
    "first and of brick later, and the fires of 976 and 1514 end some of them. The Roman town of Altinum, the islands that emptied, the "
    "quarter that Napoleon cleared for his gardens and the villages of the mainland are laid out by rule. Today's water and salt marshes "
    "are OpenStreetMap's. Before the town reached a place on the islands of the city it was lagoon, and the land made later, such as "
    "Sant'Elena, the Tronchetto and Porto Marghera, is lagoon before its year. The ground is TINITALY's."
)
UNCERTAINTY = (
    "No house before today's is evidence of a house in that place: their sizes, looks and years are estimates. The circles of the town's "
    "growth are a rule, and the first islands of the city can be wrong by a few hundred metres and by a century. The years of today's "
    "houses in the old city are drawn by chance from the share of each century, and can be wrong by centuries for a single house. "
    "The salt marshes and the channels of the lagoon are today's: the marshes were larger before the 20th century and moved with the "
    "tides and the rivers. The years and outlines of the land made in the lagoon are estimates from the dates of its works. The "
    "ground is today's, and the city has sunk by about a metre since its first centuries."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground: TINITALY 1.1, Tarquini et al. 2023, INGV (CC BY 4.0); "
    "GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def venice(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    collecting = gc.isenabled()
    gc.disable()
    try:
        with place.visit(place.VENICE):
            return [_venice(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.unfreeze()
        if collecting:
            gc.enable()


def _rasters(data_dir: Path) -> Iterator[ground.Raster]:
    for file in tinitaly.of(city.lock(tinitaly.SOURCE_ID).files, tinitaly.VENICE):
        with rasterio.open(tinitaly.tile(raw_path(data_dir, file.sha256), file.name)) as source:
            data = source.read(1).astype(float)
            yield ground.Raster(np.where(data == source.nodata, np.nan, data), source.transform, tinitaly.CRS, 10)


def _wet(shape, half: float, cells: int) -> np.ndarray:
    step = 2 * half / cells
    return rasterize([shape], (cells, cells), transform=Affine(step, 0, -half, 0, -step, half)).astype(bool)


def _heights(raw: ground.Ground, water, marshes) -> ground.Ground:
    """TINITALY has no heights over the water and over most of the salt marshes. The water's bed lies a little under the
    sea, the marshes a little above it, and other holes take the heights around them."""
    grids = []
    for grid, half in ((raw.all, place.HALF), (raw.inner, place.INNER)):
        cells = grid.shape[0]
        wet, marsh = _wet(water, half, cells), _wet(marshes, half, cells)
        grid = np.where(wet, BED, grid)
        grid = np.where(np.isnan(grid) & marsh, MARSH, grid)
        missing = np.isnan(grid)
        if missing.any():
            _, (rows, columns) = ndimage.distance_transform_edt(missing, return_indices=True)
            grid = np.where(missing, ndimage.gaussian_filter(grid[rows, columns], 2), grid)
        grids.append(grid)
    return ground.Ground(*grids)


def _venice(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_nord_est.SOURCE_ID, osm_nord_est.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    by_id = waters.polygons(features, waters.wanted(geography))

    def areas(entry: dict):
        return waters.areas(entry, by_id)

    inland, green, fields = city.land(features)
    raw = ground.heights(_rasters(data_dir), gaps=True)
    level = ground.Ground(np.nan_to_num(raw.all, nan=0.0), np.nan_to_num(raw.inner, nan=0.0))
    sea = shores.sea(features, inland, level)
    marshes = waters.marsh(features)
    water, _narrow = waters.today(sea, inland, marshes)
    ages = waters.waters(geography, water, by_id)
    earlier = tokyo_waters.write(folder, ages)
    heights = _heights(raw, water, marshes)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(areas(s), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = [*landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water), *bridges.lines(geography, features, heights, ages)]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    core = place.area(geography["core"])
    rows = modern.outlines(today.outlines(features, {e["osm"] for e in entries if "osm" in e}))
    wet = shapely.prepared.prep(water.buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    eras = [(areas(e), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    found = modern.buildings(rows, data_dir, eras, core)
    starts = {r.name: b.start for r, b in zip(rows, found, strict=True)}
    standing = landmarks.cleared(found, [*taken, *squares])
    growth = Growth(geography["growth"], np.random.default_rng(811), before=60)
    fires = fabric.Fires(geography["burned"], areas)
    old = fabric.before(rows, starts, growth, fires, water)
    old = landmarks.cleared(old, [*taken, *squares, *strips])
    gone = fabric.lost(geography["lost"], areas, water)
    spots = np.array([[b.shape.centroid.x, b.shape.centroid.y] for b in found if b.start < 1900] or [[0.0, 0.0]])
    around = fabric.villages(geography["villages"], spots, water)
    towns = shapely.union_all([core, *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.5) for v in geography["villages"]),
                               *(areas(e) for e in geography["lost"])])
    countryside = quarters.farms(shapely.union_all([water, marshes]), towns, FARMS)
    before = landmarks.replaced(landmarks.cleared([*gone, *around, *countryside], [*taken, *squares, *strips]), [*old, *standing])
    # Nothing stands in the water of its time.
    houses = tokyo_waters.on_land(ages, [*standing, *old, *before])
    ground.write_cover(folder / "cover.webp", houses, squares, later=900)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    begun = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(core), cKDTree(middles), begun, rail_from=1846, old_from=1500, motorways_from=1970,
                       water=water.buffer(-3), tolerance=2.0, earliest=1900)
    planted = tokyo_waters.trees_on_land(ages, _trees(green, geography, areas, water, houses + city.taken_land(taken)))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": roads,
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Venice", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} before them, {len(before):,} by rule), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(lines)} lines, {len(tiles)} tiles")
    return product


def _trees(green: list, geography: dict, areas, water, buildings: list) -> np.ndarray:
    """Today's parks and gardens, Napoleon's gardens and the groves of the islands and the mainland."""
    trees = Planting(water, buildings, seed=1807)
    rng = trees.rng
    trees.parks(green, MIXED)
    for garden in geography["gardens"]:
        shape = areas(garden)
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / 220), rng):
            trees.add(x, y, rng.uniform(8, 16), "round", first + int(rng.integers(3, 20)), last)
    trees.country(1400, MIXED)
    return trees.all()


STEPS = {"city": venice}
