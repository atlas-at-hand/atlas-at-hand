"""The city of Milan, from the Insubres' Medhelanon to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls of four ages, the edge of the city through time, the canals and the villages around are
written by hand in content/milan. Today's houses come from OpenStreetMap with years from Istat's census of 2011 and heights from
the city's own survey of 2020, and the houses before them stand on the same lots (modern.py). The canals and moats change with
the years (waters.py). The Celtic village, the villages and the farms are laid out by rule (fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.ops
import shapely.prepared
from rasterio.warp import transform
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.amsterdam import bridges
from atlas.derivations.city import ground, landmarks, place, quarters, today
from atlas.derivations.city.buildings import write
from atlas.derivations.london import _along_names
from atlas.derivations.milan import churches, fabric, modern, trees, waters
from atlas.derivations.rome import rasters
from atlas.derivations.rome.modern import Census
from atlas.derivations.tokyo import waters as tokyo_waters
from atlas.fetch import raw_path
from atlas.importers import ghsl_height, istat_2011, istat_2011_lombardia, milan_dbt, osm_nord_ovest, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_nord_ovest.SOURCE_ID, milan_dbt.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_lombardia.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Medhelanon", "until": -221}, {"name": "Mediolanum", "until": 1000}]
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings are OpenStreetMap's outlines with the heights of the city's own survey of 2020, and outside the "
    "commune those that satellites saw. Few have a year, so they share out over the periods in which Istat's census of 2011 counted the homes of their "
    "census section as built. Those the census puts before 1919 take a year between the time the city reached their place, drawn by hand, and 1918. "
    "Houses before today's stand on today's lots from that time, with an estimated share of the lots built on in each century. They end when the Goths "
    "sacked the city in 539 and when Frederick Barbarossa had it pulled down in 1162, and some with the bombs of 1943. The Celtic village, the villages "
    "around the city and the farms are laid out by rule."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place, and the years of nearly all of today's houses are estimates: the census dates "
    "homes, not every building, and lumps all before 1919 together. Which houses the bombs of 1943 hit is drawn by chance. The Roman walls are placed to within "
    "tens of metres, and the medieval ones follow the streets on their moat. The canals are drawn at least 15 metres wide, a little wider than most were, "
    "and the streams that ran through the Roman town are too narrow to show. Ponds without a known year appear in 1950."
)
ATTRIBUTION = ("© OpenStreetMap contributors (ODbL); heights of buildings from the topographic database of the Comune di Milano, 2020 (CC BY 4.0); heights of the ground TINITALY 1.1 "
               "(INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)")


def milan(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MILAN):
        return [_milan(record, data_dir, data_dir / "web" / release)]


def census(data_dir: Path) -> Census:
    """The census sections around the city, of every commune."""
    lock = city.lock(istat_2011_lombardia.SOURCE_ID)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    east, north = transform("EPSG:4326", istat_2011.CRS, [lon[0] - 0.02, lon[1] + 0.02], [lat[0] - 0.02, lat[1] + 0.02])
    window = shapely.box(east[0], north[0], east[1], north[1])
    sections = istat_2011.read(raw_path(data_dir, lock.get(istat_2011.COUNTS).sha256), raw_path(data_dir, lock.get(istat_2011_lombardia.BOUNDS).sha256),
                               None, istat_2011_lombardia.REGION)
    return Census([s for s in sections if s.shape.intersects(window)])


def _led_on(piece: shapely.LineString, line: shapely.LineString, others: BaseGeometry, reach: float) -> shapely.LineString:
    """A piece of a line whose cut ends run on to the street they were cut from, so that no gap shows between them."""
    points = list(piece.coords)
    for end in (0, -1):
        here = shapely.Point(points[end])
        if here.distance(line.boundary) < 1 or others.is_empty or not 0 < here.distance(others) < reach:
            continue
        there = shapely.ops.nearest_points(here, others)[1].coords[0]
        points.insert(0, there) if end == 0 else points.append(there)
    return shapely.LineString(points)


def single(lanes: list[dict], apart: float = 24) -> list[dict]:
    """The old streets with one line each, where today's map has a line for every lane.

    A road given its own `apart` in `geography.yaml` is an avenue with side lanes that far from its middle.
    """
    kept: dict[str, list[shapely.LineString]] = {}
    out = []
    for lane in sorted(lanes, key=lambda lane: -place.line(lane["points"]).length):
        others = kept.setdefault(lane["name"], [])
        line, wide = place.line(lane["points"]), lane.get("apart")
        near = shapely.get_parts(line.intersection(shapely.union_all(others).buffer(wide or apart)))
        # A street that only crosses another one is near it for no more than twice that width.
        beside = [p for p in near if wide or p.length > 2.2 * apart]
        rest = line.difference(shapely.union_all(beside).buffer(0.5))
        joined = shapely.union_all(others)
        for piece in shapely.get_parts(rest):
            if piece.length > 40:
                piece = _led_on(piece, line, joined, 1.5 * (wide or apart))
                others.append(piece)
                lon, lat = place.to_globe(*np.array(piece.coords).T)
                out.append({**{k: v for k, v in lane.items() if k != "apart"}, "points": np.column_stack([lat, lon]).tolist()})
    return out


def _milan(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_nord_ovest.SOURCE_ID, osm_nord_ovest.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    heights = ground.heights(rasters(data_dir, tinitaly.MILAN))
    inland, green, fields = city.land(features)
    water_ages = waters.waters(features, inland, geography)
    water = water_ages.today
    earlier = tokyo_waters.write(folder, water_ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = [*landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water), *bridges.lines(geography, features, heights, water_ages)]
    walls = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(today.outlines(features, {e["osm"] for e in entries if "osm" in e}))
    old = place.area(geography["old"])
    # A church of today on the line of the old walls or the canals is a house like others, which starts when they are gone.
    lost = [place.line(w["points"]).buffer(35) for w in geography["waters"] if w["name"] == "Inner ring"]
    sites = shapely.union_all([*(shape for shape, _, end in taken if end > 2020), *lost])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    rows = [r for r in rows if r.name not in drawn]
    highs = modern.measured(rows, *modern.files(data_dir, city.lock(milan_dbt.SOURCE_ID)))
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, census(data_dir), highs), [*taken, *squares, *walls])

    centre = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1860 for a in g["areas"]])
    first = fabric.early(geography, shapely.Polygon())
    spots = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1919 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 2500])
    around = fabric.villages(geography["villages"], spots, centre, house=fabric.village)
    countryside = quarters.farms(shapely.Polygon(), centre, fabric.FARMS)
    before = landmarks.replaced(landmarks.cleared([*first, *around, *countryside], [*taken, *squares, *walls]), standing)
    # Nothing stands in the water of its time.
    houses = tokyo_waters.on_land(water_ages, [*standing, *before])
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    # Streets inside the medieval ring are old. Those between it and the Spanish walls take their years from the houses, and
    # so do the ones on the field before the castle.
    ring = shapely.Polygon(place.line(next(w["points"] for w in geography["waters"] if w["name"] == "Inner ring")).coords)
    inside = shapely.prepared.prep(ring.buffer(-40).difference(squares[0][0].buffer(20)))
    ways = today.ways(features, inside, cKDTree(middles), starts, rail_from=1864, old_from=1450, motorways_from=1960, water=water.buffer(-3), tolerance=1.6, earliest=1870)
    lanes_ = single(_along_names(geography["streets"], features))
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in ways if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000 and r["from"] > 1500]
    planted = tokyo_waters.trees_on_land(water_ages, trees.plant(green, avenues, geography, water, houses + city.taken_land(taken)))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "minor": small, "sea": False, "shores": earlier(), "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(lanes_, water_ages.before(1700).buffer(-3)), *ways], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Milan", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today and on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser churches, {np.count_nonzero(highs):,} of {len(rows):,} heights measured, {len(tiles)} tiles")
    return product


STEPS = {"city": milan}
