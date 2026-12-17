"""The city of Baghdad, from the round city of the caliphs in 762 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the canals, the walls and the quarters through time are written by hand in
content/baghdad. The river and the canals are in river.py, the houses before ours in fabric.py, and today's in modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.baghdad import fabric, modern, mosques, river, trees
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry, relief
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iraq
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iraq.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came
# later grew into today's city. The caliphs' quarters emptied and the old towns lasted until the 20th century.
LATER = 1900
# The codes of the older cover have steps of 6 years, so that they reach past 1900. They start in 602, so that 766,
# when the round city was finished, is a step of its own.
OLD_YEARS = (602, 6)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures, with pieces of one house joined. They take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. "
    "Earlier houses are laid out by rule, as many in each century as a quarter is thought to have had. The round city, the canals and the quarters "
    "of the caliphs' city are drawn by hand from descriptions of medieval writers and the plans that historians drew from them."
)
UNCERTAINTY = (
    "Little of medieval Baghdad survives above ground and little has been dug, so most of the caliphs' city is an estimate. Where the round city "
    "stood is debated. It is drawn where most historians put it, and it may have lain a kilometre or more away. Its size follows the medieval "
    "accounts, which do not agree. They tell of two rings of houses inside its walls, around an open court with the palace and the mosque, "
    "but not how wide the rings were. The canals and the quarters around it are drawn from the same accounts and can be wrong by hundreds of "
    "metres. The widths of the canals are not known, and the smaller ones are left out. "
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The Tigris is drawn in today's bed at all dates, though its banks moved in places. The ground is today's, estimated from a model of roofs, "
    "and can be wrong by several metres. The medieval city lies under metres of later rubble and silt. Lesser mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def baghdad(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BAGHDAD):
        return [_baghdad(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    return relief(surface, terrain.bare(surface, water), water, shapely.Polygon())


def _shores(folder: Path, waters: shores.Waters) -> list[dict]:
    """As shores.write, a file to each worker, since the canals and the lakes change the water many times."""
    years = waters.years
    groups = [years[first:first + 3] for first in range(0, len(years), 3)]
    with ProcessPoolExecutor(len(groups), mp_context=multiprocessing.get_context("fork")) as pool:
        list(pool.map(ground.write_shores, [folder / f"shores-{i}.webp" for i in range(len(groups))],
                      [[waters.before(year) for year in group] for group in groups]))
    return [{"until": year, "path": f"{folder.name}/shores-{i}.webp", "channel": channel}
            for i, group in enumerate(groups) for channel, year in enumerate(group)]


def rounded(geography: dict) -> dict:
    """The walls of the round city as lines around its middle."""
    entry = geography["round"]
    walls = []
    for wall in geography["walls"]:
        if radius := wall.get("circle"):
            ring = river.circle(entry["at"], radius).exterior
            lon, lat = place.to_globe(*np.array(ring.coords).T)
            wall = {**wall, "points": np.column_stack([lat, lon]).tolist(), "around": entry["at"]}
        walls.append(wall)
    return {**geography, "walls": walls}


def _baghdad(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iraq.SOURCE_ID, osm_iraq.FILE)
    geography, entries = rounded(place.content("geography")), place.content("landmarks")
    inland, green, _ = city.land(features)
    tigris, water = river.today(features, inland)
    waters, valley = river.waters(geography, tigris, water), river.valley(geography)
    dry = Dry(waters)
    heights = _heights(data_dir, tigris)
    earlier = _shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    # The court in the middle of the round city was open ground around the palace and the mosque.
    entry = geography["round"]
    squares.append((river.circle(entry["at"], entry["court"]), place.year(entry["from"]) + 4, place.year(entry["ditch_until"])))
    paved = [square for square, s in zip(squares, [*geography["squares"], {}]) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, tigris)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed, [s for s, _ in green])
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"] if "area" in t)]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"] if "area" in t),
                              river.circle(geography["round"]["at"], geography["round"]["moat"] + 300),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves dust behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if 750 < start < LATER and end < 1400]
    ground.write_cover(folder / "cover.webp", houses, [*paved, *palaces], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1914, old_from=1916, motorways_from=1980, water=water.buffer(-3), tolerance=1.5)
    # Trees line some of the wide streets of the quarters from before 1960.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1930) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1965 and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, avenues, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Baghdad", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": baghdad}
