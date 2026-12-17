"""The city of Vienna, from the villages of the Bronze Age to today, for the map close up (atlas/derivations/city).

The city's own open data give most of it: today's buildings with their periods and heights (modern.py), every house of the
cadastre of 1829, the Danube of 1829 (waters.py), the Roman camp, the walls and bastions, and the settlements that the
city's archaeologists have dated (fabric.py). The landmarks, the stages and what the data leave open are written by hand
in content/vienna.
"""

from __future__ import annotations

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
from atlas.importers import dgm_austria, ghsl_built, ghsl_height, osm_austria, wien_ogd
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_austria.SOURCE_ID, wien_ogd.SOURCE_ID, dgm_austria.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Vindobona", "until": 500}]
# Houses from before this year pave the ground from their first year to their last: the Roman town, the medieval
# suburbs and those that burned in the sieges. The codes of their years have steps of 12 years, so that they reach today.
LATER, OLD_YEARS = 1700, (-1010, 12)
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
    "Österreich (CC BY 4.0); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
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


def _works(data: Ogd) -> list[Feature]:
    """The bastions, their outworks and the Linienwall as areas that landmarks can take their outlines from."""
    found = data.read("STADTBEFESTIGOGD")
    groups = {
        "vienna:bastions": [f.shape for f in found if (f.tags["ANSPRACHE"], f.tags["FLAECHENTYP"]) in RAISED],
        "vienna:outworks": [f.shape for f in found if (f.tags["ANSPRACHE"], f.tags["FLAECHENTYP"]) in OUTWORKS],
        "vienna:counterscarp": [f.shape for f in found if f.tags["ANSPRACHE"] == "Kontereskarpe"],
        "vienna:linienwall": [f.shape for f in data.read("FRANZKATOGD") if f.tags.get("TYP") == "Linienwall"],
    }
    out = []
    for name, shapes in groups.items():
        whole = shapely.union_all(shapes).buffer(0.5).buffer(-0.5).simplify(0.8)
        lon_lat = shapely.transform(whole, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))
        out.append(Feature(name, {}, lon_lat))
    return out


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


def _old_town(features: list[Feature], walled: shapely.Geometry) -> list[dict]:
    """The streets inside the medieval wall, which run where they ran in the 13th century."""
    shapely.prepare(walled)
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in STREETS or f.tags.get("tunnel"):
            continue
        for piece in shapely.get_parts(place.plane(f.shape).intersection(walled)):
            if piece.geom_type == "LineString" and piece.length > 12:
                lon, lat = place.to_globe(*np.array(piece.simplify(1.0).coords).T)
                out.append({"from": 1200, "to": "now", "width": 6, "surface": "stone", "points": np.column_stack([lat, lon]).tolist()})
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


def _walls(geography: dict, data: Ogd) -> None:
    """Give the walls of the geography their lines from the city's archaeologists."""
    lines = {f.tags["TYP_TEXT"]: f.shape for f in data.read("MITTELALTMAUEROGD")}
    for wall in geography["walls"]:
        if "data" in wall:
            wall["lines"] = [next(shape for name, shape in lines.items() if wall["data"] in name)]


def _vienna(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_austria.SOURCE_ID, osm_austria.FILE)
    data = Ogd(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    zones = fabric.Zones.read(data)
    geography["streets"] = [*_along_names(geography["streets"], features), *_old_town(features, zones.walled), *_roman(data)]
    _bridges(geography, features)
    features = [*features, *_works(data)]
    inland, green, fields = city.land(features)
    river = waters.rivers(features)
    water = waters.waters(features, data, river, inland)
    first = water.before(water.years[0])
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)
    earlier = shores.write(folder, water)

    heights = _heights(data_dir)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    _walls(geography, data)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    covered = waters.covered(data)
    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, data, data_dir, covered)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    gone = landmarks.cleared(fabric.lost(found), [*taken, *squares])
    wet = shapely.union_all([first, river]).buffer(3)
    old = fabric.surveyed(data, zones, wet)
    old = until(old, [*standing, *gone], [])
    old = landmarks.cleared([b for b in old if b.end - b.start >= 4], [*taken, *squares, *strips])

    closed = shapely.union_all([wet, quarters.streets(geography, until=1600)])
    early = fabric.early(geography, data, zones, closed)
    spots = np.array([[h.x, h.y] for h in found if h.start < 1900])
    around = villages(geography["villages"], spots, shapely.union_all([wet, covered]))
    countryside = quarters.farms(first, covered.union(shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.5) for v in geography["villages"]])), FARMS)
    before = landmarks.replaced(landmarks.cleared([*early, *around, *countryside], [*taken, *squares, *strips]), [*old, *gone, *standing])
    houses = [*standing, *gone, *old, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(zones.walled), cKDTree(middles), starts, rail_from=1838, old_from=1880, motorways_from=1970, water=river.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6500]
    avenues += [(place.line(s["points"]), place.year(s["from"]) + 3) for s in geography["streets"] if s.get("trees")]
    planted = trees.plant(green, avenues, data, geography, shapely.union_all([first, *inland]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Vienna", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(gone):,} gone since 1829, {len(old):,} of the cadastre, {len(before):,} by rule, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": vienna}
