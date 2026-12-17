"""The city of Vienna, from the villages of the Bronze Age to today, for the map close up (atlas/derivations/city).

The city's own open data give most of it: today's buildings with their periods and heights (modern.py), every house of the
cadastre of 1829, the Danube of 1829 (waters.py), the Roman camp, the walls and bastions, and the settlements that the
city's archaeologists have dated (fabric.py). The landmarks, the stages and what the data leave open are written by hand
in content/vienna.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from rasterio.warp import transform_bounds
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.paris.fabric import until, villages
from atlas.derivations.vienna import fabric, modern, trees, waters
from atlas.derivations.vienna.ogd import Ogd
from atlas.fetch import raw_path
from atlas.importers import dgm_austria, ghsl_built, osm_austria, wien_ogd
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_austria.SOURCE_ID, wien_ogd.SOURCE_ID, dgm_austria.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "Vindobona", "until": 500}]
# Houses from before this year pave the ground from their first year to their last: the Roman town and the few houses
# in its ruins. The codes of their years have steps of 12 years, so that they reach back to 1000 BCE.
LATER, OLD_YEARS = 1000, (-1010, 12)
FARMS = (((-60, 150, 250, 420), 60, (12, 24)), ((1000, 1300, 1700, 1900), 140, (10, 22)))
# The parts of the bastions that were raised ground, with grass on top, and the outer wall of their ditch.
RAISED = {("Bastion", None), ("Kurtine", "Umrissfläche"), ("Erdwerk", "Umrissfläche"), ("Reduit", "Umrissfläche")}
OUTWORKS = {("Ravelin", "Umrissfläche"), ("Waffenplatz", "Umrissfläche")}
# Old roads are looked for within this many metres of the middle, and the streets of the old town are of these kinds.
REACH = 8000
STREETS = {"residential", "pedestrian", "living_street", "unclassified", "tertiary", "secondary", "primary", "service"}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap and their period, type and height from the "
    "City of Vienna. A year within the period is drawn at random, unless the city or OpenStreetMap give one. Outside the city the years come from "
    "satellites. Houses before today's stand where the cadastre of 1829 drew them, each from the year that the town or its village is known to have "
    "reached the place. Outside the walls they burn in the sieges of 1529 and 1683 and are built again. In the Roman town, in the suburbs that gave way "
    "to the field of fire before the walls, and in the villages of the Bronze and Iron Ages, houses are laid out by rule, as many in each century as a "
    "place is thought to have had. The Danube is the cadastre's until its regulation in 1875."
)
UNCERTAINTY = (
    "Periods of today's buildings are known for nine in ten in the city, and their exact years for about one in five; the others are estimates within "
    "the period. A house before 1829 is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are its heights. "
    "Houses of the 19th century that are gone are drawn only where a later house stands among older ones. How full the Roman camp, its suburbs and the "
    "early medieval town were is a guess. The Danube's arms moved with every flood, and those of 1829 stand for all earlier years. The ground is today's."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); Datenquelle: Stadt Wien – data.wien.gv.at (CC BY 4.0); ground: geoland.at, Digitales Geländemodell "
    "Österreich (CC BY 4.0); GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def vienna(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.VIENNA):
        return [_vienna(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    path = raw_path(data_dir, city.lock(dgm_austria.SOURCE_ID).get(dgm_austria.FILE).sha256)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    bounds = transform_bounds("EPSG:4326", dgm_austria.CRS, lon[0] - 0.01, lat[0] - 0.01, lon[1] + 0.01, lat[1] + 0.01)
    grid, transform = dgm_austria.window(path, *bounds)
    return ground.heights([ground.Raster(grid, transform, dgm_austria.CRS, dgm_austria.STEP)])


def _along_names(entries: list[dict], features: list[Feature]) -> list[dict]:
    """The old roads as pieces along today's streets of their names, within REACH of the middle."""
    lines: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(place.plane(f.shape))
    out = []
    for entry in entries:
        for name in entry.get("names", []):
            found = [s for s in lines.get(name, []) if s.distance(shapely.Point(0, 0)) < REACH]
            if not found:
                raise ValueError(f"OpenStreetMap has no street {name}")
            for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(found))):
                if piece.length > 25:
                    lon, lat = place.to_globe(*np.array(piece.simplify(1.5).coords).T)
                    out.append({**entry, "points": np.column_stack([lat, lon]).tolist()})
    return out


def _old_town(features: list[Feature], zones: fabric.Zones) -> list[dict]:
    """The streets inside the medieval wall, which run where they ran in the 13th century. Each is paved from when the
    town reached it: the oldest ring from 1100, the town of the 12th century from 1200, the rest of the walled town
    from 1300."""
    rings = [(zones.tenth, 1100), (zones.twelfth.difference(zones.tenth), 1200), (zones.walled.difference(zones.twelfth), 1300)]
    walled = shapely.prepared.prep(zones.walled)
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in STREETS or f.tags.get("tunnel"):
            continue
        line = place.plane(f.shape)
        if not walled.intersects(line):
            continue
        for ring, first in rings:
            for piece in shapely.get_parts(line.intersection(ring)):
                if piece.geom_type == "LineString" and piece.length > 12:
                    lon, lat = place.to_globe(*np.array(piece.simplify(1.0).coords).T)
                    out.append({"from": first, "to": "now", "width": 6, "surface": "stone", "points": np.column_stack([lat, lon]).tolist()})
    return out


def _roman(data: Ogd) -> list[dict]:
    """The Roman roads that the city's archaeologists have found or traced, without those of unknown age."""
    out = []
    for f in data.read("ARCHAEOSTRASSENOGD"):
        if not f.tags["NAME"].startswith(("roemStr", "Limes")):
            continue
        for piece in shapely.get_parts(f.shape):
            lon, lat = place.to_globe(*np.array(piece.coords).T)
            out.append({"from": 100, "to": 450, "width": 6, "surface": "earth", "points": np.column_stack([lat, lon]).tolist()})
    return out


def _squares(geography: dict, features: list[Feature]) -> list[tuple]:
    wanted = {s["osm"] for s in geography["squares"] if "osm" in s}
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - outlines.keys():
        raise ValueError(f"OpenStreetMap has no square {', '.join(sorted(missing))}")
    return [(outlines[s["osm"]] if "osm" in s else place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]


def _bridges(geography: dict, features: list[Feature]) -> None:
    """Earlier bridges where today's stand take their line."""
    wanted = {b["like"] for b in geography["bridges"] if "like" in b}
    pieces: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("bridge") and f.tags.get("highway") and f.tags.get("name") in wanted:
            pieces.setdefault(f.tags["name"], []).append(place.plane(f.shape))
    for bridge in geography["bridges"]:
        if "like" in bridge:
            if bridge["like"] not in pieces:
                raise ValueError(f"OpenStreetMap has no bridge {bridge['like']}")
            bridge["shape"] = max(shapely.get_parts(shapely.line_merge(shapely.union_all(pieces[bridge["like"]]))), key=lambda s: s.length)


def _walls(geography: dict, data: Ogd, features: list[Feature]) -> None:
    """Give the walls of the geography their lines: the medieval ones from the city's archaeologists, the bastions and
    their outworks from its map of the fortress, and the Linienwall from the cadastre of 1829. `works` names the parts
    of the fortress, and `standing` the pieces of it that still stand, which the line of the lost wall goes around."""
    lines = {f.tags["TYP_TEXT"]: f.shape for f in data.read("MITTELALTMAUEROGD")}
    found = data.read("STADTBEFESTIGOGD")
    works = {
        "bastions": [f.shape for f in found if (f.tags["ANSPRACHE"], f.tags["FLAECHENTYP"]) in RAISED],
        "outworks": [f.shape for f in found if (f.tags["ANSPRACHE"], f.tags["FLAECHENTYP"]) in OUTWORKS],
        "linienwall": [f.shape for f in data.read("FRANZKATOGD") if f.tags.get("TYP") == "Linienwall"],
    }
    walls = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and (f.tags.get("barrier") == "city_wall" or f.tags.get("historic") == "citywalls")}
    for wall in geography["walls"]:
        if "data" in wall:
            wall["lines"] = [next(shape for name, shape in lines.items() if wall["data"] in name)]
        if "works" in wall:
            whole = shapely.union_all(works[wall["works"]]).buffer(1).buffer(-1)
            standing = shapely.union_all([walls[i] for i in wall.get("standing", [])]).buffer(40)
            # The outer face of each work, where its wall stood.
            edges = shapely.union_all([shapely.LineString(p.exterior.coords) for p in place.polygons(whole) if p.area > 300]).difference(standing)
            wall["lines"] = [p.simplify(1) for p in shapely.get_parts(shapely.line_merge(edges)) if p.length > 25]


def _vienna(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_austria.SOURCE_ID, osm_austria.FILE)
    data = Ogd(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    zones = fabric.Zones.read(data)
    geography["streets"] = [*_along_names(geography["streets"], features), *_old_town(features, zones), *_roman(data)]
    _bridges(geography, features)
    covered = waters.covered(features)
    # Today's houses and the town before 1829 take minutes each, so forked copies of this process make them beside the
    # rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(features=features, data=data, data_dir=data_dir, covered=covered, geography=geography, zones=zones,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today = making.submit(_today)
    inland, green, fields = city.land(features)
    river = waters.rivers(features)
    water = waters.waters(features, data, river, inland)
    first = water.before(water.years[0])
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)
    # The pictures of the earlier waters take a while, mostly outside Python, so a thread draws them.
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    heights = _heights(data_dir)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    _walls(geography, data, features)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    wet = shapely.union_all([first, river]).buffer(3)
    made_before = making.submit(_before, wet)
    spots, standing, gone = made_today.result()
    old, early = made_before.result()
    making.shutdown()
    SHARED.clear()
    standing = landmarks.cleared(standing, [*taken, *squares])
    gone = landmarks.cleared(gone, [*taken, *squares])
    old = until(old, [*standing, *gone], [])
    old = landmarks.cleared([b for b in old if b.end - b.start >= 4], [*taken, *squares, *strips])

    around = villages(geography["villages"], spots, shapely.union_all([wet, covered]))
    countryside = quarters.farms(first, covered.union(shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.5) for v in geography["villages"]])), FARMS)
    before = landmarks.replaced(landmarks.cleared([*early, *around, *countryside], [*taken, *squares, *strips]), [*old, *gone, *standing])
    houses = [*standing, *gone, *old, *before]
    # The suburbs that the sieges burned, and the villages before 1800, stood in grass: only the town inside the walls
    # and the suburbs that grew after 1683 have trodden ground between their houses.
    walled = shapely.prepared.prep(zones.walled.buffer(40))
    paved = [b for b in houses if b.start < LATER or b.end >= 1800 or walled.contains(b.shape.centroid)]
    ground.write_cover(folder / "cover.webp", paved, squares, later=LATER, old_years=OLD_YEARS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(zones.walled), cKDTree(middles), starts, rail_from=1838, old_from=1880, motorways_from=1970, water=river.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6500]
    avenues += [(place.line(s["points"]), place.year(s["from"]) + 3) for s in geography["streets"] if s.get("trees")]
    planted = trees.plant(green, avenues, data, geography, shapely.union_all([first, *inland]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Vienna", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(gone):,} gone since 1829, {len(old):,} of the cadastre, {len(before):,} by rule, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> tuple[np.ndarray, list, list]:
    """Today's houses, the houses of the 19th century that they replaced, and where the houses before 1900 stand."""
    found = modern.houses(SHARED["features"], SHARED["taken"], SHARED["data"], SHARED["data_dir"], SHARED["covered"])
    spots = np.array([[h.x, h.y] for h in found if h.start < 1900])
    return spots, modern.buildings(found), fabric.lost(found)


def _before(wet: shapely.Geometry) -> tuple[list, list]:
    """The houses of the cadastre of 1829, and those of the town before it."""
    geography, data, zones = SHARED["geography"], SHARED["data"], SHARED["zones"]
    closed = shapely.union_all([wet, quarters.streets(geography, until=1600)])
    return fabric.surveyed(data, zones, wet), fabric.early(geography, data, zones, closed)


STEPS = {"city": vienna}
