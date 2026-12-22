"""The city of Siena, from an Etruscan village on a ridge to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls and the edge of the city through time are written by hand in content/siena.
Today's houses come from OpenStreetMap with years from Istat's census of 2011 and the houses before them on the same
lots (modern.py). The Etruscan settlements, the quarters that emptied after the plague of 1348 and the villages are laid
out by rule (fabric.py). The lesser churches are drawn as for Florence.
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
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.florence import churches
from atlas.derivations.florence.modern import outlines
from atlas.derivations.rome import rasters
from atlas.derivations.rome.modern import Census
from atlas.derivations.siena import fabric, modern, trees
from atlas.fetch import raw_path
from atlas.importers import ghsl_height, istat_2011, istat_2011_toscana, osm_rome, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_rome.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_toscana.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Saena Iulia", "until": 700}]
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 4
# The ponds of farms in the hills have no years on the map. They are drawn from this one, an estimate, and only streams before it.
PONDS = 1955

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Few have a year, so they share out over the periods in which Istat's census "
    "of 2011 counted the homes of their census section as built. Those the census puts before 1919 take a year between the time the city reached their "
    "place, drawn by hand for ten dates, and 1918, and most of those inside the walls one of the 13th to the 16th century. Houses before today's stand on "
    "today's lots from that time, with an estimated share of the lots built on in each century. Some houses of the 12th and 13th centuries are drawn as "
    "towers, which lose their tops around 1549. The Etruscan settlements, the quarters that emptied after 1348 and the villages are laid out by rule."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place, and the years of nearly all of today's houses are estimates: the census dates "
    "homes, not every building, and lumps all before 1919 together. The towers of the great families stand on lots drawn by chance. Where the wall of the "
    "Roman colony ran is disputed, so none is drawn. The walls before those that stand are placed to within tens of metres from the streets and gates that articles "
    "name. How far the settlements before the 12th century reached is a guess. The ground is today's, and the ponds in the hills are drawn from about 1955, which is an estimate."
)
ATTRIBUTION = "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"


def siena(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SIENA):
        return [_siena(record, data_dir, data_dir / "web" / release)]


def census(data_dir: Path) -> Census:
    """The census sections around the city, of every commune."""
    lock = city.lock(istat_2011_toscana.SOURCE_ID)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    east, north = transform("EPSG:4326", istat_2011.CRS, [lon[0] - 0.02, lon[1] + 0.02], [lat[0] - 0.02, lat[1] + 0.02])
    window = shapely.box(east[0], north[0], east[1], north[1])
    sections = istat_2011.read(raw_path(data_dir, lock.get(istat_2011.COUNTS).sha256), raw_path(data_dir, lock.get(istat_2011_toscana.BOUNDS).sha256),
                               None, istat_2011_toscana.REGION)
    return Census([s for s in sections if s.shape.intersects(window)])


def settle(mark: dict, heights: ground.Ground) -> None:
    """The floor of the Campo lies on the ground: the height of every point of its rays, from the landmark's own."""
    for shape in (mark["shape"], *(p["shape"] for p in mark["phases"] if "shape" in p)):
        if shape["kind"] != "conca":
            continue
        x, y, z = mark["at"]
        for ray in shape["rays"]:
            for point in ray:
                point[2] = round(float(heights.at(x + point[0], y + point[1])[0]) - z, 2)


def _siena(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_rome.SOURCE_ID, osm_rome.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    heights = ground.heights(rasters(data_dir, tinitaly.SIENA))
    water, green, fields = city.land(features)
    # Siena has no river: only streams run in the valleys around it.
    river = shapely.union_all([s for s in water if s.area > 2500])
    ground.write_land(folder / "land.webp", water, [s for s, _ in green], fields)
    streams = shapely.union_all([shapely.make_valid(place.plane(f.shape)) for f in features
                                 if f.shape.geom_type.endswith("Polygon") and f.tags.get("natural") == "water" and f.tags.get("water") in ("stream", "river")])
    earlier = shores.write(folder, Waters(shapely.union_all(water), [(PONDS, streams)]))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    for mark in marks:
        settle(mark, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, river)
    walls = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = outlines(features, {*geography["drawn"], *(e["osm"] for e in entries if "osm" in e)})
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    # Houses stand on the lines of the walls only before they were built and after they were gone.
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, census(data_dir)), [*taken, *squares, *walls])

    closed = river.buffer(4)
    made = [*fabric.early(geography, closed), *fabric.emptied(geography, closed)]
    spots = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1919 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 2000])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1833 for a in g["areas"]])
    around = fabric.villages(geography["villages"], spots, shapely.union_all([river.buffer(10), town]), house=fabric.village)
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(river.buffer(15), near, fabric.FARMS)
    before = landmarks.replaced(landmarks.cleared([*made, *around, *countryside], [*taken, *squares, *walls]), standing)
    houses = [*standing, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    inside = shapely.prepared.prep(old.buffer(-60))
    roads = today.ways(features, inside, cKDTree(middles), starts, rail_from=1850, old_from=1200, motorways_from=1965, water=river.buffer(-3), tolerance=1.4, earliest=1870)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000 and r["from"] > 1500]
    planted = trees.plant(green, avenues, geography, river, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], river.buffer(-3)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Siena", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today and on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": siena}
