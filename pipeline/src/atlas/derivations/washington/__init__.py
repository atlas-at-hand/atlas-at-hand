"""Washington, from the villages of the Nacotchtank to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the old banks of the Potomac and the Anacostia, the canal, the growth of the towns, the
villages and the forts of the Civil War are written by hand in content/washington. Today's houses come from
OpenStreetMap with their years from the DC Historic Preservation Office (modern.py), and the houses before them stand
along today's streets (fabric.py). The waters are in waters.py and the trees in trees.py. The ground is the bare ground
of USGS's 3D Elevation Program.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
import shapely.prepared
from rasterio.merge import merge
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.washington import fabric, forts, modern, trees, waters
from atlas.fetch import raw_path
from atlas.importers import dc_historic_buildings, ghsl_built, ghsl_height, osm_washington, usgs_3dep
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_washington.SOURCE_ID, dc_historic_buildings.SOURCE_ID, usgs_3dep.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Nacotchtank", "until": 1700}, {"name": "Georgetown and Alexandria", "until": 1791}]
# The widest gap in cells between houses that is paved too, below the default, so that gardens stay green.
GAPS = 5
# Plantations and their farmhouses: the years they began and ended, how many, and the length of their sides.
FARMS = (((1680, 1740, 1800, 1880), 90, (10, 16)), ((1740, 1800, 1860, 1920), 120, (9, 15)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a "
    "plain reconstruction. Today's buildings have their outlines from OpenStreetMap. Inside the District most have the year they were built from the "
    "DC Historic Preservation Office's records, mostly building permits of 1877 to 1949; buildings of the old city without a record are taken to be "
    "older than the permits. In Virginia and Maryland the year comes from the growth of the suburbs drawn by hand and from satellites since 1975. "
    "Houses before today's stand in rows along today's streets from the year that the town reached a place, drawn by hand for twelve dates. "
    "They stand farther apart towards the town's edge and along the roads out of it. The villages, "
    "the towns of the Nacotchtank and the farms are laid out by rule. The rivers are today's, with the flats and canals drawn by hand for each age, "
    "and the forts of the Civil War are drawn as banks of earth around their places."
)
UNCERTAINTY = (
    "A permit gives the year building began. A year from an old map stands for the first map that shows a building, so it is spread over the years "
    "before it, and the years of buildings of the old city without a record are estimates. In Virginia and Maryland most years before 1975 are "
    "estimates from hand-drawn outlines that can be wrong by a decade and a few hundred metres. A house that is gone is evidence of a built-up place, "
    "not of that house: its size, look and years are estimates. Streets that are gone are missing, except where streets by rule stand for a cleared "
    "quarter. The shores of the Potomac flats, the Anacostia before its flats were filled, and the line of the Washington City Canal are drawn by hand "
    "and can be wrong by 50 to 100 metres. Where the villages of the Nacotchtank stood is known only roughly. The forts' outlines are estimates."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); years of buildings: DC Office of Planning, Historic Preservation Office, Historic Data on DC Buildings, "
    "from Open Data DC (CC BY 4.0); ground: U.S. Geological Survey, 3D Elevation Program; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def washington(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.WASHINGTON):
        return [_washington(record, data_dir, data_dir / "web" / release)]


def features_of(data_dir: Path) -> list[Feature]:
    """The features of the three extracts, each once. A closed way can come twice in one extract, as a line and as an area."""
    seen, out = set(), []
    for name in osm_washington.FILES:
        for f in city.osm(data_dir, osm_washington.SOURCE_ID, name):
            key = (f.id, f.shape.geom_type)
            if key not in seen:
                seen.add(key)
                out.append(f)
    return out


def _heights(data_dir: Path) -> ground.Ground:
    """USGS's bare ground, from the tiles around the city."""
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1]).buffer(city.MARGIN)
    tiles = [rasterio.open(raw_path(data_dir, file.sha256)) for file in city.lock(usgs_3dep.SOURCE_ID).files]
    tiles = [tile for tile in tiles if shapely.box(*tile.bounds).intersects(window)]
    data, transform = merge(tiles, bounds=window.bounds, nodata=np.nan, dtype="float32")
    for tile in tiles:
        tile.close()
    grid = data[0].astype(float)
    grid[(grid < -100) | (grid > 2000)] = np.nan
    return ground.heights([ground.Raster(grid, transform, usgs_3dep.CRS, usgs_3dep.STEP)])


def _washington(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = features_of(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land(features)
    river = waters.rivers(features)
    others = [p for p in [*lakes, *waters.basins(features)] if not p.within(river.buffer(5))]
    water = waters.waters(features, geography, river, others)
    ground.write_land(folder / "land.webp", [river, *others], [s for s, _ in green], fields)
    earlier = shores.write(folder, water)

    heights = waters.floored(_heights(data_dir), river)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    geography["walls"] = [*geography["walls"], *forts.walls(geography["forts"])]
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    found, records = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, geography, data_dir, geography["building_years"])
    standing = landmarks.cleared(modern.buildings(found, records), [*taken, *squares])
    open_ = shapely.union_all([s for s, _ in green if s.area > 12_000])
    first = water.before(water.years[0])
    old = fabric.lined(features, geography, shapely.union_all([first, river.buffer(4)]), open_, standing)
    old = fabric.burned(old, geography)
    # What stood where the river still was came after it.
    late = waters.london.dry_since(water, np.array([b.shape.centroid.coords[0] for b in old]))
    for house, wet in zip(old, late.tolist(), strict=True):
        house.start = max(house.start, wet)
    old = landmarks.cleared([b for b in old if b.end - b.start >= 4], [*taken, *squares, *strips])

    towns = fabric.towns(geography, shapely.union_all([first, *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])]))
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    countryside = quarters.farms(first, town, FARMS)
    before = landmarks.replaced(landmarks.cleared([*towns, *countryside], [*taken, *squares, *strips]), [*old, *standing])
    houses = [*standing, *old, *before]
    ground.write_cover(folder / "cover.webp", fabric.paving(houses), squares, later=1700, gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1835, old_from=1800, motorways_from=1960, water=river.buffer(-3), tolerance=2.4, earliest=1800)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1872) + 6) for r in roads if r["width"] in (13, 11, 8.5) and np.hypot(*r["points"][0]) < 9000]
    avenues += [(place.line(a["points"]), place.year(a["from"])) for a in geography["avenues"]]
    planted = trees.plant(green, avenues, geography, shapely.union_all([first, *others]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "tide": waters.TIDE, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records_ = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records_, parts, title="Washington", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(old):,} along the streets, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": washington}
