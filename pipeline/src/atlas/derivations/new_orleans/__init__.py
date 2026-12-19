"""The city of New Orleans, from the portage of Bayou St. John to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the camps before the town, the edge of the town through time, the palisade and forts, the
canals that were dug and filled, the lakefront won from Lake Pontchartrain, the water of 2005 and the villages are written
by hand in content/new_orleans. Today's houses come from OpenStreetMap with their years from the map, from rules or from
satellites (modern.py), and the houses before them stand along today's streets (fabric.py). The ground is the USGS's bare
earth, which lies below the sea over much of the city.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.merge import merge
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.edinburgh import trees_on_land
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.new_orleans import fabric, modern, trees, waters
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, osm_louisiana, usgs_3dep_new_orleans
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_louisiana.SOURCE_ID, usgs_3dep_new_orleans.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The portage of Bayou St. John", "until": 1717}]
# Metres beyond the drawn outlines of the town that a street block it reached may reach.
SPILL = 120

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines, and some their floors and years, from OpenStreetMap. Where it gives no year, a building "
    "takes one by rule from its part of the city, from the year the town reached its ground, from the growth of the built-up ground that satellites saw "
    "since 1975, or from its floors and use. Before the French town the camps at the ends of the portage are laid out by rule. From 1718 houses stand "
    "along today's streets from the year the town reached a place, which is drawn by hand for fourteen dates, and end when today's buildings take their "
    "ground. Until the drainage of the 1910s the town reaches only ground above a height that falls with each date, so that it follows the natural "
    "levees and ridges. Plantations stand along the river until the town reaches them. The batture, the lake shore before the lakefront, the filled "
    "canals and the flood of 2005 are drawn by hand or from the height of the ground."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the camps before 1718, "
    "the plantations and the areas burned in 1788 and 1794. Most of today's buildings have no year in the map, so theirs come from rules and satellites "
    "and can be wrong by decades. Streets that are gone are missing. The ground is today's: the back swamp lay near the level of the lake before "
    "drainage made it sink by up to three metres, and the levees and floodwalls are those of today. The canals, the old shores and the palisade are "
    "placed from general knowledge to within tens of metres. The water of 2005 is the ground below an estimated level in each basin between the levees, "
    "drawn at the level of the sea, and stands for the first weeks after the storm."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground: USGS 3D Elevation Program, 1/3 arc-second DEM (public domain); "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def new_orleans(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.NEW_ORLEANS):
        return [_new_orleans(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """The USGS's bare ground, from the tiles around the city."""
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1]).buffer(city.MARGIN)
    tiles = [rasterio.open(raw_path(data_dir, file.sha256)) for file in city.lock(usgs_3dep_new_orleans.SOURCE_ID).files]
    tiles = [tile for tile in tiles if shapely.box(*tile.bounds).intersects(window)]
    data, transform = merge(tiles, bounds=window.bounds, nodata=np.nan, dtype="float32")
    for tile in tiles:
        tile.close()
    grid = data[0].astype(float)
    grid[(grid < -100) | (grid > 2000)] = np.nan
    return ground.heights([ground.Raster(grid, transform, usgs_3dep_new_orleans.CRS, usgs_3dep_new_orleans.STEP)])


def _new_orleans(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_louisiana.SOURCE_ID, osm_louisiana.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land(features)
    _, water = moscow_waters.today(features, lakes)
    green = [(piece, dense) for shape, dense in green for piece in place.polygons(shape.difference(water)) if piece.area > 300]

    heights = _heights(data_dir)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    ages = waters.waters(geography, water, moscow_waters.dug(geography, features))
    flooded = waters.flooded(ages, waters.flood(geography, heights, water))
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, flooded)
    zones = {name: place.area(points) for name, points in geography["zones"].items()}
    prepared = {name: prep(shape) for name, shape in zones.items()}
    growth = fabric.Reach(geography["growth"], heights, np.random.default_rng(1718), before=1)
    last = place.year(geography["growth"][-1]["year"])

    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    squares_and_open = [*squares, *((place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["open"])]
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, growth.by(1915))
    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    town = growth.by(place.NOW)
    found = fabric.street_blocks(features, town.buffer(SPILL), closed)
    standing = modern.buildings(rows, data_dir, prepared, growth, last, found)
    standing = landmarks.cleared(standing, [*taken, *squares_and_open, *strips])

    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    old_houses, yards = fabric.lined(found, geography, growth, open_, dry, zones)
    old_houses = landmarks.replaced(landmarks.cleared(old_houses, [*taken, *squares_and_open, *strips]), standing)
    early = fabric.early(geography, water.buffer(4), dry)
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    first = ages.before(-1000)
    farms = fabric.plantations(first, heights, shapely.union_all([growth.by(1760), *(place.area(e["area"]) for e in geography["early"])]), growth, dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around, *farms], [*taken, *squares_and_open, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, prepared["quarter"], cKDTree(middles), starts, rail_from=1831, old_from=1722, motorways_from=1960, water=water.buffer(-3),
                       tolerance=3.0, earliest=1722)
    won = waters.Won(geography)
    for road in roads:
        # A road on land won from the lake came after the land.
        if made := won.since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], made + 2)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees_on_land(trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards, heights, growth), dry)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="New Orleans", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": new_orleans}
