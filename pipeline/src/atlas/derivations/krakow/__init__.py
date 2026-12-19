"""The city of Kraków, from the first farmers on the loess of Nowa Huta to today, for the map close up (atlas/derivations/city).

The ground is GUGiK's terrain model NMT. The landmarks' dates and sizes, the walls, the edge of the towns through time,
the fires, the Vistula's old arm and the lakes dug later, the settlements before the town and the villages are written
by hand in content/krakow. Today's houses come from OpenStreetMap with their years from the map, from rules or from
satellites (modern.py), and the houses before them stand along today's streets (fabric.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.merge import merge
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.krakow import fabric, modern, trees, waters
from atlas.derivations.moscow import _walls
from atlas.derivations.moscow.fabric import villages
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg.modern import outlines
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.vienna import _bridges, _squares
from atlas.fetch import raw_path
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, gugik_nmt, osm_malopolska
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_malopolska.SOURCE_ID, gugik_nmt.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The Vistula valley", "until": 850}]
# Houses from before this year pave the ground from their first year to their last: the farmers' villages and the
# settlements before the town.
LATER = 1000

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The mounds of Krakus, Wanda, Kościuszko and Piłsudski are taken out of today's ground "
    "and drawn as landmarks from their years. Today's buildings have their outlines, and many their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from its part of the town, from the growth of the built-up ground that satellites saw since "
    "1975, or from rules for its floors and its use. Houses before today's stand along today's streets from the year that the town reached "
    "a place, which is drawn by hand for several dates with an edge made ragged by chance, with wings, sheds and gardens in the yards. They "
    "are of timber until brick and stone were usual in each part of the town. Fires end some of them. The settlements before the charter "
    "of 1257, the farmers' villages of the Neolithic and the villages around the town are laid out by rule. The Vistula's old arm, the moat "
    "and the walls are drawn by hand from published plans."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas "
    "of the fires. Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "Streets that are gone are missing, and the wings, sheds and gardens behind the houses are made up. The settlements before the town and "
    "the villages are placed where finds and later names put them, and their sizes are estimates. The lines of the demolished walls, of the "
    "old arm and of the moat follow today's streets and parks and can be wrong by tens of metres. The ground is today's, with its "
    "embankments and cuttings, apart from the four mounds."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground: GUGiK, NMT (CC BY 4.0), opracowano na podstawie materiałów państwowego zasobu "
    "geodezyjnego i kartograficznego; heights at the edge produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def krakow(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.KRAKOW):
        return [_krakow(record, data_dir, data_dir / "web" / release)]


def _measured(data_dir: Path) -> ground.Ground:
    """GUGiK's sheets as one grid, with NaN where none lies."""
    files = [rasterio.open(raw_path(data_dir, f.sha256)) for f in city.lock(gugik_nmt.SOURCE_ID).files]
    data, transform = merge(files, nodata=np.nan)
    for f in files:
        f.close()
    return ground.heights([ground.Raster(data[0].astype(float), transform, gugik_nmt.CRS, gugik_nmt.STEP)], gaps=True)


def _heights(data_dir: Path) -> ground.Ground:
    """GUGiK's bare ground, and beyond its sheets the bare ground estimated from Copernicus, moved to meet it."""
    measured = _measured(data_dir)
    estimated = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for have, fill in ((measured.all, estimated.all), (measured.inner, estimated.inner)):
        missing = np.isnan(have)
        if not missing.any():
            grids.append(have)
            continue
        near = ndimage.binary_dilation(missing, iterations=8) & ~missing
        shift = float(np.median(have[near] - fill[near])) if near.any() else 0.0
        part = np.clip(ndimage.distance_transform_edt(~missing) / 10, 0, 1)
        grids.append(np.where(missing, fill + shift, np.nan_to_num(have) * part + (fill + shift) * (1 - part)))
    return ground.Ground(*grids)


def _without_mounds(heights: ground.Ground, entries: list[dict]) -> ground.Ground:
    """The mounds are in today's ground, but each stands only from its year, so the ground under a landmark that is
    `flatten`ed is filled from the ring around it, and the landmark draws the mound."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        out = grid.copy()
        x, y = ground.centres(half, grid.shape[0])
        for entry in entries:
            if not entry.get("flatten"):
                continue
            mx, my = place.spot(entry["at"])
            reach = entry["flatten"]
            distance = np.hypot(x - mx, y - my)
            inside, ring = distance < reach, (distance >= reach) & (distance < reach + 25)
            if inside.any() and ring.any():
                # A plane through the ring, so that a mound on a slope leaves the slope.
                a = np.column_stack([x[ring] - mx, y[ring] - my, np.ones(ring.sum())])
                coefficients, *_ = np.linalg.lstsq(a, grid[ring], rcond=None)
                out[inside] = (x[inside] - mx) * coefficients[0] + (y[inside] - my) * coefficients[1] + coefficients[2]
        grids.append(out)
    return ground.Ground(*grids)


def _krakow(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_malopolska.SOURCE_ID, osm_malopolska.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    lakes, green, fields = city.land(features)
    river, ages = waters.waters(geography, features, lakes)
    water = ages.today
    dry = Dry(ages)
    closed = shapely.union_all([water.buffer(4), *waters.banks(geography)])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    # Today's houses and the houses before them take a minute or two each, so forked copies of this process make them beside
    # the rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed, open_=open_,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_lined = making.submit(_today), making.submit(_lined)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    measured = _without_mounds(_heights(data_dir), entries)
    heights = level(measured, measured, river)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    _bridges(geography, features)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    standing = landmarks.cleared(made_today.result(), [*taken, *squares, *strips])
    cut = new_streets(geography["opened"], features)
    old_houses, yards = made_lined.result()
    making.shutdown()
    SHARED.clear()
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    early = fabric.early(geography, closed, dry)
    around = villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, gaps=GAPS)

    # A street takes its year from the houses along it, those before today's too.
    along = [*standing, *old_houses]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    old = shapely.prepared.prep(place.area(geography["old"]))
    roads = today.ways(features, old, cKDTree(middles), starts, rail_from=1847, old_from=1257, motorways_from=1990,
                       water=water.buffer(-3), tolerance=2.0, earliest=1300)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Kraków", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 4

SHARED: dict = {}


def _today() -> list:
    rows = outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


STEPS = {"city": krakow}
