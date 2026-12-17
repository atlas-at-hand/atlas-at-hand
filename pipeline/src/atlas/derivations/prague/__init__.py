"""The city of Prague, from the hamlets of the first Slavs to today, for the map close up (atlas/derivations/city).

The open data of IPR Praha give most of it: the floors and the age of today's buildings (modern.py), the land that was
built on in 1840 and the houses that stood on the stable cadastre of 1842 (fabric.py), and the old roads. The ground is
the Czech terrain model DMR 5G. The landmarks, the stages, the towns with their years, the river's old banks and what
the data leave open are written by hand in content/prague.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.paris.fabric import until, villages
from atlas.derivations.prague import fabric, modern, trees, waters
from atlas.derivations.prague.ipr import Ipr
from atlas.derivations.moscow import _walls
from atlas.derivations.vienna import _along_names, _bridges, _squares
from atlas.fetch import raw_path
from atlas.importers import cuzk_ground, ghsl_built, ipr_praha, osm_czechia
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_czechia.SOURCE_ID, ipr_praha.SOURCE_ID, cuzk_ground.SOURCE_ID, ghsl_built.SOURCE_ID)
# Before the castle there was no Prague, only hamlets and hillforts along the river.
NAMES = [{"name": "The Vltava valley", "until": 885}]
# Houses from before this year pave the ground from their first year to their last: the hamlets, hillforts and the
# settlements below the castle.
LATER = 1000
FARMS = (((600, 800, 900, 1100), 40, (10, 18)), ((1100, 1300, 1700, 1900), 140, (10, 22)))
STREETS = {"residential", "pedestrian", "living_street", "unclassified", "tertiary", "secondary", "primary", "service", "footway"}
# The old roads of IPR Praha by their kind (typ_id): from when they ran, until when, and how wide they were.
ROADS = {1: (900, 9999, 7), 2: (1150, 9999, 7), 3: (1348, 9999, 10), 4: (1350, 9999, 8), 5: (900, 1850, 6), 6: (1650, 1900, 5), 7: (1750, 1900, 9)}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap and their floors and the period of the "
    "oldest map that shows them from IPR Praha. A year within the period is drawn at random, unless OpenStreetMap gives one. Outside the "
    "city the years come from satellites. A building that shows on the stable cadastre of 1842 stands from the year its town is thought to "
    "have reached its place, as a medieval house until the Baroque rebuilt it. On the rest of the land built up in 1840, houses are laid "
    "out by rule, as many in each century as a town is thought to have had. So are the hamlets, hillforts and early settlements before "
    "the towns. The river's banks before the embankments are drawn by hand from old maps."
)
UNCERTAINTY = (
    "The periods of today's buildings are those of the oldest map that shows their outline, wrong for about one in twenty, and a "
    "building rebuilt on its old outline keeps the older period. Everything older than 1842 shares one class, so the years of the "
    "old houses are estimates from the history of their town, and so are their looks and heights. The houses laid out by rule are "
    "evidence of a built-up place, not of a house: how full each town was in each century is a guess. Houses of 1843 to 1918 that "
    "are gone are drawn only where a later house stands among houses of those years. The old banks of the Vltava follow old maps "
    "roughly. The ground is today's."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); datový podklad © IPR Praha (CC BY 4.0); ground: ČÚZK, DMR 5G (CC BY 4.0); "
    "GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def prague(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PRAGUE):
        return [_prague(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    lock = city.lock(cuzk_ground.SOURCE_ID)
    read = {name: cuzk_ground.read(raw_path(data_dir, lock.get(name).sha256)) for name in cuzk_ground.FILES}
    middle, transform, step = read["prague-middle-5m.tif"]
    # The northern and southern halves meet edge to edge, so they are read as one grid, which leaves no seam between them.
    north, top, coarse = read["prague-north-10m.tif"]
    south, _, _ = read["prague-south-10m.tif"]
    return ground.heights([ground.Raster(middle, transform, cuzk_ground.CRS, step),
                           ground.Raster(np.vstack([north, south]), top, cuzk_ground.CRS, coarse)])


def _old_roads(ipr: Ipr, water: shapely.Geometry) -> list[dict]:
    """The institute's old roads, each from when it ran, outside the towns where today's streets stand for them."""
    out = []
    for kind, _, shape in ipr.roads():
        first, last, width = ROADS[kind]
        for piece in shapely.get_parts(shape.difference(water)):
            if piece.geom_type == "LineString" and piece.length > 20:
                lon, lat = place.to_globe(*np.array(piece.simplify(2.0).coords).T)
                out.append({"from": first, "to": last, "width": width, "surface": "earth" if kind in (5, 6, 7) else "stone",
                            "points": np.column_stack([lat, lon]).tolist()})
    return out


def _town_streets(features: list[Feature], towns: fabric.Towns, early: shapely.Geometry) -> list[dict]:
    """Today's streets inside the towns of 1840, which mostly run where they ran in the Middle Ages, each paved from when
    its town was a quarter full."""
    out = []
    prepared = shapely.prepared.prep(early)
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in STREETS or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        if f.tags.get("highway") in ("footway", "service") and not f.tags.get("name"):
            continue
        line = place.plane(f.shape)
        if not prepared.intersects(line):
            continue
        for quarter in towns.quarters:
            for piece in shapely.get_parts(line.intersection(quarter.area).intersection(early)):
                if piece.geom_type == "LineString" and piece.length > 12:
                    first = int(quarter.years[np.argmax(quarter.shares >= 0.25 * quarter.shares.max())])
                    lon, lat = place.to_globe(*np.array(piece.simplify(1.0).coords).T)
                    out.append({"from": first, "to": "now", "width": 6, "surface": "stone", "points": np.column_stack([lat, lon]).tolist()})
    return out


def _prague(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_czechia.SOURCE_ID, osm_czechia.FILE)
    ipr = Ipr(data_dir)
    growth = ipr.growth()
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    wanted = {t["osm"] for t in geography["towns"] if "osm" in t}
    towns = fabric.Towns(geography, {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")})
    inland, green, fields = city.land(features)
    river, water = waters.waters(geography, features, inland)
    first = water.before(water.years[0])
    old_town_land = growth[1840].buffer(15).intersection(shapely.union_all([q.area for q in towns.quarters]))
    geography["streets"] = [*_along_names(geography["streets"], features), *_town_streets(features, towns, old_town_land), *_old_roads(ipr, first.buffer(4))]
    _bridges(geography, features)
    # Today's houses take minutes, so a forked copy of this process makes them beside the rest. It forks before any thread
    # starts, and reads what it needs from SHARED rather than having it sent.
    SHARED.update(features=features, ipr=ipr, data_dir=data_dir, growth=growth, taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("fork"))
    made_today = making.submit(_today)
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    heights = _heights(data_dir)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = _ramparts(geography, landmarks.lines(geography, features, heights, river))
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(_reach(w)), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    found = made_today.result()
    making.shutdown()
    SHARED.clear()
    wet = shapely.union_all([first, river, *waters.banks(geography)]).buffer(3)
    closed = shapely.union_all([wet, quarters.streets(geography, until=1600)])
    medieval = fabric.kept(found, towns, wet)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    gone = landmarks.cleared(fabric.lost(found, growth), [*taken, *squares])
    old = fabric.lots(growth[1840], found, towns, closed)
    old = until(old, [*standing, *gone], [])
    old = landmarks.cleared([b for b in [*old, *medieval] if b.end - b.start >= 4], [*taken, *squares, *strips])

    spots = np.array([[h.x, h.y] for h in found if h.old] or [[0.0, 0.0]])
    outside = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF).difference(growth[2010].buffer(300))
    around = villages([v for v in geography["villages"] if outside.contains(shapely.Point(place.spot(v["at"])))], spots, wet)
    early = fabric.early(geography, wet)
    countryside = quarters.farms(first, shapely.union_all([growth[1840], *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.5) for v in geography["villages"])]), FARMS)
    before = landmarks.replaced(landmarks.cleared([*early, *around, *countryside], [*taken, *squares, *strips]), [*old, *gone, *standing])
    houses = [*standing, *gone, *old, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old_town_land), cKDTree(middles), starts, rail_from=1845, old_from=1850, motorways_from=1970,
                       water=river.buffer(-3), tolerance=2.0)
    avenues = [(place.line(s["points"]), place.year(s["from"]) + 3) for s in geography["streets"] if s.get("trees")]
    planted = trees.plant(green, avenues, geography, shapely.union_all([first, *inland]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Prague", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {sum(h.old for h in found):,} of them of 1842, {len(gone):,} gone since 1842, {len(old):,} on the land of 1840, "
          f"{len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _ramparts(geography: dict, lines: list[dict]) -> list[dict]:
    """The ditch of a rampart lies on the side away from the place it guards (`around`), which a short piece cannot tell."""
    around = {w["name"]: place.spot(w["around"]) for w in geography["walls"] if w.get("surface") == "rampart" and "around" in w}
    for line in lines:
        if line["name"] in around and line["surface"] == "rampart":
            shape = shapely.LineString([p[:2] for p in line["points"]])
            line["ditch"] = [landmarks.outside(shape, around[line["name"]]), line.get("ditch", [1, 0])[1]]
    return lines


def _reach(line: dict) -> float:
    """How far a wall keeps houses away from its line: a rampart's slope runs down behind it."""
    return line["width"] / 2 + 3 + (line["height"] * 1.3 if line["surface"] == "rampart" else 0)


SHARED: dict = {}


def _today() -> list[modern.House]:
    found = modern.houses(SHARED["features"], SHARED["taken"], SHARED["ipr"], SHARED["data_dir"], SHARED["growth"])
    modern.from_neighbours(found)
    return found


STEPS = {"city": prague}
