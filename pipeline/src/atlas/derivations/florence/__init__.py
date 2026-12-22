"""The city of Florence, from huts at a ford to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the edge of the city through time, the quarter cleared from 1885 and the
villages around are written by hand in content/florence. Today's houses come from OpenStreetMap with years from Istat's
census of 2011 and the houses before them on the same lots, which in the middle keep the grid of the Roman colony
(modern.py). The first village, Faesulae, the Old Market and the villages are laid out by rule (fabric.py).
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
from atlas.derivations.city import ground, landmarks, place, quarters, today
from atlas.derivations.city.buildings import write
from atlas.derivations.florence import churches, fabric, modern, trees
from atlas.derivations.rome import rasters
from atlas.derivations.rome.modern import Census
from atlas.fetch import raw_path
from atlas.importers import ghsl_height, istat_2011, istat_2011_toscana, osm_rome, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_rome.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_toscana.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Florentia", "until": 1000}]
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Few have a year, so they share out over the periods in which Istat's census "
    "of 2011 counted the homes of their census section as built. Those the census puts before 1919 take a year between the time the city reached their "
    "place, drawn by hand for eleven dates, and 1918. Houses before today's stand on today's lots from that time, so that in the middle they keep the grid "
    "of the Roman colony, with an estimated share of the lots built on in each century. Some houses of the 11th to the 13th century are drawn as towers, which "
    "lose their tops in 1250. The first village, Faesulae, the Old Market that was cleared from 1885 and the villages are laid out by rule."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place, and the years of nearly all of today's houses are estimates: the census dates "
    "homes, not every building, and lumps all before 1919 together. More than a hundred towers are known from documents, but the towers here stand on lots "
    "drawn by chance. The walls of the colony, of 1078 and of 1175 are placed to within tens of metres. The river keeps today's banks, although it was wider "
    "and had islands before it was walled in, and the ground is today's, some metres above that of the Roman town."
)
ATTRIBUTION = "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"


def florence(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.FLORENCE):
        return [_florence(record, data_dir, data_dir / "web" / release)]


def census(data_dir: Path) -> Census:
    """The census sections around the city, of every commune."""
    lock = city.lock(istat_2011_toscana.SOURCE_ID)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    east, north = transform("EPSG:4326", istat_2011.CRS, [lon[0] - 0.02, lon[1] + 0.02], [lat[0] - 0.02, lat[1] + 0.02])
    window = shapely.box(east[0], north[0], east[1], north[1])
    sections = istat_2011.read(raw_path(data_dir, lock.get(istat_2011.COUNTS).sha256), raw_path(data_dir, lock.get(istat_2011_toscana.BOUNDS).sha256),
                               None, istat_2011_toscana.REGION)
    return Census([s for s in sections if s.shape.intersects(window)])


def _florence(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_rome.SOURCE_ID, osm_rome.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    heights = ground.heights(rasters(data_dir, tinitaly.FLORENCE))
    water, green, fields = city.land(features)
    river = shapely.union_all([s for s in water if s.area > 2500])
    ground.write_land(folder / "land.webp", water, [s for s, _ in green], fields)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, river)
    walls = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    # Houses stand on the lines of the walls only before they were built and after they were gone.
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, census(data_dir)), [*taken, *squares, *walls])

    closed = river.buffer(4)
    made = [*fabric.early(geography, closed), *fabric.lost(geography, closed)]
    spots = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1919 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 2000])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1855 for a in g["areas"]])
    around = fabric.villages(geography["villages"], spots, shapely.union_all([river.buffer(10), town]), house=fabric.village)
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(river.buffer(15), near, fabric.FARMS)
    before = landmarks.replaced(landmarks.cleared([*made, *around, *countryside], [*taken, *squares, *walls]), standing)
    houses = [*standing, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    inside = shapely.prepared.prep(old.buffer(-60))
    roads = today.ways(features, inside, cKDTree(middles), starts, rail_from=1848, old_from=1330, motorways_from=1960, water=river.buffer(-3), tolerance=1.4, earliest=1870)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000 and r["from"] > 1500]
    planted = trees.plant(green, avenues, geography, river, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], river.buffer(-3)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Florence", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today and on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": florence}
