"""The city of Ravenna with its port of Classe, from a village on piles in a lagoon to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the coasts, rivers, canals and marshes of each age, the walls and the growth of the town are
written by hand in content/ravenna. waters.py makes the sea and the rivers of each time. Today's houses come from OpenStreetMap
with years from Istat's census of 2011, and the houses before them stand on the same lots (modern.py). Classe, the village on
piles, the villages and the farms are laid out by rule (fabric.py), and trees.py plants the pinewoods band by band as the sea left.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from rasterio.warp import transform
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.amsterdam import bridges
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.trees import Woods
from atlas.derivations.genoa.modern import outlines
from atlas.derivations.london import _along_names
from atlas.derivations.milan import churches, single
from atlas.derivations.ravenna import fabric, modern, trees, waters
from atlas.derivations.rome import rasters
from atlas.derivations.rome.modern import Census
from atlas.derivations.tokyo import waters as tokyo_waters
from atlas.fetch import raw_path
from atlas.importers import ghsl_height, istat_2011, istat_2011_emilia_romagna, osm_nord_est, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_nord_est.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_emilia_romagna.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Rabenna", "until": -191}]
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5
# The land lies at least this many metres above the sea, as OpenStreetMap draws the coast, and ground that was ever water no higher than
# BED: the dikes of later rivers would stand in it.
SHORE, BED = 1.0, 1.6
# The years in which the streets change with the rivers they cross.
CROSSINGS = (430, 760, 1184, 1300, 1456, 1739, 1868)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a plain "
    "reconstruction. The coasts, rivers and canals follow the maps in Abballe and Cirelli, set on today's map by the walls and river beds that can still be seen, and "
    "between two known coasts the shore moves in a straight line. Today's buildings are OpenStreetMap's outlines. Few have a year, so they share out over the "
    "periods in which Istat's census of 2011 counted the homes of their census section as built, and those before 1919 take a year between the time the town "
    "reached their place, drawn by hand, and 1918. Houses before today's stand on today's lots, with an estimated share of the lots built on in each century. "
    "The village on piles, Classe, the villages and the farms are laid out by rule, and the pinewoods are planted as the sea leaves their ground."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place. The coasts of 540 and 1000 are placed to within some hundred metres, and those of antiquity "
    "and the Middle Ages north of the town to within a kilometre or more. Where the pools of the marshes lay is drawn by rule: only their extent is known, "
    "roughly. Where the first harbour of the fleet lay is debated, and the lagoon south of the town follows the reconstruction of Enrico Cirelli. Rivers are drawn at "
    "one width from end to end. Which houses the bombs of 1944 hit is drawn by chance. Ponds without a known year appear in 1960."
)
ATTRIBUTION = ("© OpenStreetMap contributors (ODbL); heights of the ground TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); "
               "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)")


def ravenna(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.RAVENNA):
        return [_ravenna(record, data_dir, data_dir / "web" / release)]


def census(data_dir: Path) -> Census:
    """The census sections around the city, of every commune."""
    lock = city.lock(istat_2011_emilia_romagna.SOURCE_ID)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    east, north = transform("EPSG:4326", istat_2011.CRS, [lon[0] - 0.02, lon[1] + 0.02], [lat[0] - 0.02, lat[1] + 0.02])
    window = shapely.box(east[0], north[0], east[1], north[1])
    sections = istat_2011.read(raw_path(data_dir, lock.get(istat_2011.COUNTS).sha256), raw_path(data_dir, lock.get(istat_2011_emilia_romagna.BOUNDS).sha256),
                               None, istat_2011_emilia_romagna.REGION)
    return Census([s for s in sections if s.shape.intersects(window)])


def _flat(heights: ground.Ground, water_ages: shores.Waters) -> ground.Ground:
    """The land just above the sea, and without later dikes where water once lay."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = np.zeros(grid.size, bool)
        for shape in (water_ages.today, *(s for _, s in water_ages.ages)):
            wet |= shapely.contains_xy(shape, x.ravel(), y.ravel())
        low = np.maximum(np.nan_to_num(grid, nan=0.0), SHORE)
        grids.append(np.where(wet.reshape(x.shape), np.minimum(low, BED), low))
    return ground.Ground(*grids)


def _streets(lanes: list[dict], water_ages: shores.Waters) -> list[dict]:
    """The old streets, each time cut where the rivers of that time cross them, so that only a bridge carries them over."""
    out = []
    for since, until in zip((-9999, *CROSSINGS), (*CROSSINGS, place.NOW), strict=True):
        water = water_ages.before(until).buffer(-3) if until < place.NOW else water_ages.today.buffer(-3)
        for lane in lanes:
            first, last = max(place.year(lane["from"]), since), min(place.year(lane["to"]), until)
            if first < last:
                out += city.streets([{**lane, "from": first, "to": last}], water)
    return out


def _ravenna(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_nord_est.SOURCE_ID, osm_nord_est.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    measured = ground.heights(rasters(data_dir, tinitaly.RAVENNA), gaps=True)
    inland, green, fields = city.land(features)
    lanes = single(_along_names(geography["streets"], features))
    sea, water = waters.today(features, inland, geography, measured)
    water_ages, coast = waters.waters(features, sea, water, geography, waters.dry_ground(geography, lanes))
    earlier = tokyo_waters.write(folder, water_ages)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(sea)) if part.area > 300]
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    heights = _flat(measured, water_ages)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    # Each bridge lies where the geography puts it. `landmarks.lines` would move it to the nearest water of today.
    spans = [{**b, "shape": place.along(*place.spot(b["at"]), b["bearing"], b["length"])} for b in geography["bridges"]]
    lines = [*landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water), *bridges.lines({**geography, "bridges": spans}, features, heights, water_ages)]
    walls = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    roads = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, roads)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, census(data_dir)), [*taken, *squares, *walls])

    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1870 for a in g["areas"]])
    first = fabric.early(geography, shapely.Polygon())
    spots = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1919 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 2500])
    around = fabric.villages(geography["villages"], spots, town, house=fabric.village)
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(sea, near, fabric.FARMS)
    before = landmarks.replaced(landmarks.cleared([*first, *around, *countryside], [*taken, *squares, *walls]), standing)
    # Nothing stands in the water of its time.
    houses = tokyo_waters.on_land(water_ages, [*standing, *before])
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    # Not the streets along the outside of the wall, which are of our time.
    ways = today.ways(features, shapely.prepared.prep(old.buffer(-25)), cKDTree(middles), starts, rail_from=1863, old_from=1500, motorways_from=1975, water=water.buffer(-3), tolerance=1.6, earliest=1870)
    # The rule for the old town would lay the rails beside the station with its lanes.
    ways = [{**r, "from": max(r["from"], 1863)} if r["surface"] == "rail" else r for r in ways]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1900) + 6) for r in ways if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 3500 and r["from"] > 1500]
    woods = Woods(60.0)
    planted = trees.plant(green, avenues, geography, water_ages, coast, houses + city.taken_land(taken), woods)
    tiles = write(folder / "tiles", houses, planted, heights, woods.stands())

    parts = {
        "names": NAMES, "minor": small, "sea": True, "shores": earlier(), "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*_streets(lanes, water_ages), *ways], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Ravenna", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today and on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(woods.rows):,} stands of pines, "
          f"{len(marks)} landmarks, {len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": ravenna}
