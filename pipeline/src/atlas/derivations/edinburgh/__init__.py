"""The city of Edinburgh, from the huts on the Castle Rock to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the places before the burgh, the edge of the town through time, the walls, the lochs that
were drained, the land won from the Firth of Forth and the villages are written by hand in content/edinburgh. Today's
houses come from OpenStreetMap with their years from the map, from rules or from satellites (modern.py), and the houses
before them stand along today's streets and closes (fabric.py). The ground is the Scottish Government's LiDAR in the
middle and OS Terrain 50 around it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.budapest import trees
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.edinburgh import fabric, modern, waters
from atlas.derivations.lisbon import quays
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, os_terrain50, osm_scotland, scottish_lidar
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_scotland.SOURCE_ID, scottish_lidar.SOURCE_ID, os_terrain50.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The crags above the Firth of Forth", "until": 400}, {"name": "Din Eidyn", "until": 1100}]
# The LiDAR read every 2 metres, the cells of OS Terrain 50, and the lowest land above the sea.
FINE, SHORE = 2.0, 0.4
# Land won from the sea since this year ends in quays.
QUAYS = 1800
# Metres around a drained loch whose ground lies level with it, so that no slope shows through its water's edge, and
# the metres beyond over which the bank rises smoothly to today's ground.
LEVEL, BANK = 20, 80
# Metres above the sea above which water is a loch that lies at its own height: the Nor' Loch and the Burgh Loch.
LOCHS = 20
# Metres beyond the drawn outlines of the town that a street block it reached may reach.
SPILL = 150

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines, and some their floors and years, from OpenStreetMap. Where it gives no year, a building "
    "takes one by rule from its part of the city, from the year the town reached its ground, from the growth of the built-up ground that satellites saw "
    "since 1975, or from its floors and use. Before the burgh the huts on the Castle Rock, the forts on Arthur's Seat and the Roman forts are laid out by "
    "rule, with an estimated share of their lots built on in each age. From the 12th century houses stand along today's streets and the closes of the "
    "Old Town from the year the town reached a place, which is drawn by hand for eleven dates, and end when today's buildings take their ground. "
    "The Nor' Loch, the Burgh Loch and the shores before the docks of Leith and Granton are drawn by hand from general knowledge of published maps."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of the "
    "places before the burgh and the areas burned in 1385, 1544, 1700 and 1824. Most of today's buildings have no year in the map, so theirs come from "
    "rules and satellites and can be wrong by decades. Streets and closes that are gone are missing, and so are the yards and gardens behind the houses. "
    "The Flodden Wall where it is gone, the King's Wall, the walls of Leith, the gates and the forts are placed from general knowledge to within tens of "
    "metres, and so are the old shores and the lochs. The ground is today's: the valley of the Nor' Loch lay lower before it was filled, and the Mound "
    "was not there before 1781."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground: LiDAR for Scotland Phase 5, Crown copyright Scottish Government and Fugro (2021), and OS Terrain 50, "
    "contains OS data © Crown copyright and database right 2026, both under the Open Government Licence v3.0; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def edinburgh(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.EDINBURGH):
        return [_edinburgh(record, data_dir, data_dir / "web" / release)]


def _rasters(data_dir: Path) -> tuple[ground.Raster, list[ground.Raster]]:
    path = raw_path(data_dir, city.lock(os_terrain50.SOURCE_ID).get(os_terrain50.FILE).sha256)
    grid, transform = os_terrain50.mosaic(path, east=range(1, 4), north=range(6, 9), square="nt")
    coarse = ground.Raster(grid, transform, os_terrain50.CRS, os_terrain50.STEP)
    fine = [ground.Raster(*scottish_lidar.read(raw_path(data_dir, f.sha256), FINE), scottish_lidar.CRS, FINE) for f in city.lock(scottish_lidar.SOURCE_ID).files]
    return coarse, fine


def _heights(data_dir: Path, sea: BaseGeometry, flat: list[BaseGeometry]) -> ground.Ground:
    """The LiDAR where it reaches, OS Terrain 50 elsewhere, and the sea at 0. The ground of a drained loch that is flat
    today, such as the Meadows, lies level, so that its water does too."""
    coarse, fine = _rasters(data_dir)
    surface = ground.Ground(ground.heights([coarse]).all, ground.heights([*fine, coarse]).inner)
    grids = []
    for grid, half in ((surface.all, place.HALF), (surface.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        out = np.where(wet, 0.0, np.maximum(np.nan_to_num(grid), SHORE))
        grids.append(levelled(out, half, flat))
    return ground.Ground(*grids)


def levelled(grid: np.ndarray, half: float, lochs: list[BaseGeometry], low: float = 20, margin: float = LEVEL, bank: float = BANK) -> np.ndarray:
    """The ground of each drained loch at one level, low in today's ground there, rising smoothly to today's ground over
    `bank` metres around it, so that the old water's edge shows no step. `low` is the share of its ground below that level,
    in hundredths."""
    x, y = ground.centres(half, grid.shape[0])
    step = 2 * half / grid.shape[0]
    out = grid.copy()
    for loch in lochs:
        inside = shapely.contains_xy(loch.buffer(margin), x.ravel(), y.ravel()).reshape(x.shape)
        if not inside.any():
            continue
        level = np.percentile(out[inside], low)
        rise = np.clip(ndimage.distance_transform_edt(~inside) * step / bank, 0, 1)
        out = level + (out - level) * rise * rise * (3 - 2 * rise)
    return out


def trees_on_land(planted: np.ndarray, dry: moscow_waters.Dry) -> np.ndarray:
    """Trees, as rows of x, y, height, kind, first and last year, that wait until the loch or the sea over their ground
    is gone."""
    since = np.full(len(planted), -100_000)
    for until, shape in dry.ages:
        wet = shapely.contains_xy(shape, planted[:, 0], planted[:, 1])
        since = np.where(wet, np.maximum(since, until), since)
    out = planted.copy()
    out[:, 4] = np.maximum(out[:, 4], since + 5)
    return out[out[:, 5] - out[:, 4] >= 6]


def valley_bridges(geography: dict, features: list[Feature]) -> list[dict]:
    """The bridges over the valleys of the Old Town and the Water of Leith, with today's lines and their years."""
    found: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("bridge") and f.tags.get("highway") and (name := f.tags.get("name")):
            found.setdefault(name, []).append(place.plane(f.shape))
    out = []
    for entry in geography["valley_bridges"]:
        pieces = [s for s in found.get(entry["osm_name"], []) if s.distance(shapely.Point(place.spot(entry["near"]) if "near" in entry else (0, 0))) < (300 if "near" in entry else 4000)]
        if not pieces:
            raise ValueError(f"OpenStreetMap has no bridge {entry['osm_name']}")
        for whole in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if whole.length < 8:
                continue
            spans = [(place.year(entry["from"]), entry.get("rebuilt", place.year(entry["to"]))), *([(entry["rebuilt"], place.year(entry["to"]))] if "rebuilt" in entry else [])]
            for start, end in spans:
                out.append({"name": entry["name"], "from": start, "to": end, "width": entry["width"], "shape": whole, "span": entry["span"],
                            "surface": "concrete" if start > 1880 else "quartzite"})
    return out


def _edinburgh(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_scotland.SOURCE_ID, osm_scotland.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land(features)
    coarse, _ = _rasters(data_dir)
    sea = shores.sea(features, lakes, ground.heights([coarse]))
    green = [(piece, dense) for shape, dense in green for piece in place.polygons(shape.difference(sea)) if piece.area > 300]
    _, inland = moscow_waters.today(features, lakes)
    water = shapely.union_all([sea, inland])
    ages = waters.waters(geography, water, moscow_waters.dug(geography, features))
    dry, won = moscow_waters.Dry(ages), waters.Won(geography)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    zones = {name: place.area(points) for name, points in geography["zones"].items()}
    prepared = {name: prep(shape) for name, shape in zones.items()}
    growth = geography["growth"]

    heights = _heights(data_dir, sea, [place.area(f["area"]) for f in geography["fills"] if f.get("flat")])
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    squares_and_open = [*squares, *((place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["open"])]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": valley_bridges(geography, features)}, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    quay_walls, quay_land = quays.quays(geography, sea, heights, first=QUAYS)
    lines += quay_walls

    town_1914 = shapely.union_all([place.area(a) for g in growth if place.year(g["year"]) <= 1914 for a in g["areas"]])
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, town_1914)
    last = place.year(growth[-1]["year"])
    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    town = shapely.union_all([place.area(a) for g in growth for a in g["areas"]])
    # The land between today's streets in and around the town of 1965: the town reached each block whole.
    found = fabric.street_blocks(features, geography, town.buffer(SPILL), closed, zones)
    standing = modern.buildings(rows, data_dir, prepared, Growth(growth, np.random.default_rng(1767), before=30), last, found)
    standing = landmarks.cleared(standing, [*taken, *squares_and_open, *strips])

    cut = new_streets(geography["opened"], features)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    old_houses, yards = fabric.lined(found, geography, growth, open_, dry, zones)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares_and_open, *strips])
    early = fabric.early(geography, water.buffer(4), dry)
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    first_sea = ages.before(-1000)
    farms = quarters.farms(first_sea, shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])]), fabric.FARMS)
    before = landmarks.replaced(landmarks.cleared([*early, *around, *farms], [*taken, *squares_and_open, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    port = [(place.area(f["area"]).difference(sea), place.year(f["year"]), place.NOW) for f in geography["fills"] if f.get("paved")]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *port, *quay_land])

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, prepared["oldtown"], cKDTree(middles), starts, rail_from=1846, old_from=1800, motorways_from=1970, water=water.buffer(-3), tolerance=2.0,
                       earliest=1780)
    for road in roads:
        # A road on land won from the water came after the land.
        if made := won.since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], made + 2)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    # Arthur's Seat and the crags are grass, gorse and rock, without the trees of a park.
    bare = shapely.union_all([place.plane(f.shape) for f in features if f.id in geography["bare"] and f.shape.geom_type.endswith("Polygon")])
    wooded = [(piece, dense) for shape, dense in green for piece in place.polygons(shape.difference(bare)) if piece.area > 300]
    planted = trees_on_land(trees.plant(wooded, avenues, geography, water, houses + city.taken_land(taken), yards), dry)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": LOCHS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first_sea.buffer(4)), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Edinburgh", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": edinburgh}
