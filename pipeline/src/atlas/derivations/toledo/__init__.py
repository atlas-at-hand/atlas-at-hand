"""Toledo, from the Bronze Age hill across the gorge to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the bridges, the quarters, villages and cigarrales through time are written by
hand in content/toledo. Today's buildings, with their years and floors, are the Spanish cadastre's (madrid/modern.py),
the ground is IGN's, the water in every age is in waters.py, the houses before ours in fabric.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from affine import Affine
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.madrid import fabric as madrid_fabric
from atlas.derivations.madrid import modern
from atlas.derivations.madrid import rounded
from atlas.derivations.toledo import fabric, trees, waters
from atlas.fetch import raw_path
from atlas.importers import catastro_toledo, ghsl_built, ghsl_height, ign_mdt_toledo, osm_castilla_la_mancha
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_castilla_la_mancha.SOURCE_ID, catastro_toledo.SOURCE_ID, ign_mdt_toledo.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Toletum", "until": 711}, {"name": "Ṭulayṭula", "until": 1085}]
# Houses from before this year pave the ground only in their own years: the Carpetani, Rome and the Visigoths, whose
# town shrank to the rock. The codes of the older cover have steps of 9 years from 1510 BCE.
LATER, OLD_YEARS = 711, (-1510, 9)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings are the Spanish cadastre's, with the year it gives each and a height from the floors "
    "of its parts; beyond the seven municipalities read from the cadastre, they are OpenStreetMap's with years from satellites. Where the "
    "cadastre gives an old house a round year, a year is drawn between the time the city reached the place and that year. Earlier houses are "
    "laid out by rule between today's lanes, as many in each age as a quarter is thought to have had, and end when a house of today takes "
    "their ground. Outside the old town, a house of today that came long after the city reached its place has one before it. The walls, the "
    "villages, the cigarrales and the extent of the city through time are drawn by hand. The ground is IGN's."
)
UNCERTAINTY = (
    "No single house before the 19th century is evidence of a house in that place, and how full each quarter was is an estimate. The houses "
    "of today keep the cadastre's year, which for an old building may be that of a thorough renovation, or a round year. The Carpetani's town, "
    "Roman and Visigothic Toletum and the suburbs of the Vega Baja are little known, and their extent and the share of their land that was "
    "built are guesses. The walls along the gorge, the aqueduct's course, the villages' sizes and the cigarrales are drawn roughly. The houses "
    "that stood before today's outside the old town take today's outlines, which is a simplification. The ground and the Tagus are today's."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings: Dirección General del Catastro (CC BY 4.0); ground: MDT05 CC BY 4.0 scne.es "
    "(Instituto Geográfico Nacional); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def toledo(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TOLEDO):
        return [_toledo(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """IGN's squares stitched into one grid, since squares that only touch leave a seam half a cell wide between them."""
    source = ign_mdt_toledo
    lock = city.lock(source.SOURCE_ID)
    cells = round(source.SIDE / source.STEP)
    whole = np.full((cells * source.COUNT, cells * source.COUNT), np.nan)
    north = source.SOUTH + source.SIDE * source.COUNT
    for download in source.DOWNLOADS:
        grid, transform = source.read(raw_path(data_dir, lock.get(download.name).sha256))
        row, column = round((north - transform.f) / source.STEP), round((transform.c - source.WEST) / source.STEP)
        whole[row:row + grid.shape[0], column:column + grid.shape[1]] = grid
    corner = Affine(source.STEP, 0, source.WEST, 0, -source.STEP, north)
    return ground.heights([ground.Raster(whole, corner, source.CRS, source.STEP)])


def _squares(geography: dict, features: list[Feature]) -> list[tuple]:
    wanted = {s["osm"] for s in geography["squares"] if "osm" in s}
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - outlines.keys():
        raise ValueError(f"OpenStreetMap has no square {', '.join(sorted(missing))}")
    return [(outlines[s["osm"]] if "osm" in s else place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]


def _toledo(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_castilla_la_mancha.SOURCE_ID, osm_castilla_la_mancha.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    now = waters.today(inland)
    water = waters.waters(geography, features, now)
    earlier = shores.write(folder, water)
    heights = _heights(data_dir)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, now)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    growth = lots.Growth(geography["later"], np.random.default_rng(1085))
    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, data_dir, growth, catastro_toledo)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    wet = water.before(water.years[0]).buffer(4)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    old = fabric.towns(geography, features, wet)
    old = madrid_fabric.until(old, standing, [])
    old = fabric.siege(old, madrid_fabric.front(geography))
    gone = madrid_fabric.before(found, growth, madrid_fabric.front(geography), town)
    spots = np.array([h.shape.centroid.coords[0] for h in found if h.start < 1950])
    around = madrid_fabric.villages(geography["villages"], spots, wet)
    grown = lots.outlines(geography["later"])[-1][1]
    country = madrid_fabric.farms(wet, shapely.union_all([grown, *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.6) for v in geography["villages"])]))
    earlier_houses = landmarks.cleared([*old, *gone], [*taken, *squares, *strips])
    before = landmarks.replaced(landmarks.cleared([*around, *country, *fabric.cigarrales(geography["cigarrales"])], [*taken, *squares, *strips]),
                                [*standing, *earlier_houses])
    houses = [*standing, *earlier_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    walled = shapely.prepared.prep(place.area(geography["towns"][0]["area"]))
    roads = today.ways(features, walled, cKDTree(middles), starts, rail_from=1858, old_from=1100, motorways_from=1975, water=now.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1900) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000]
    planted = trees.plant(green, features, geography, water, houses + city.taken_land(taken), standing, avenues)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets([{**s, "points": rounded(s["points"])} for s in geography["streets"]], now), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Toledo", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(earlier_houses):,} earlier in the town, {len(before):,} in villages, farms and cigarrales, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": toledo}
