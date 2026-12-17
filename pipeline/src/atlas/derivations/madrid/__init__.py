"""Madrid, from the Roman villas by the Manzanares to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the streams, the quarters and villages through time are written by hand in
content/madrid. Today's buildings, with their years and floors, are the Spanish cadastre's (modern.py), the ground is
IGN's, the water in every age is in waters.py, and the houses before ours in fabric.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from affine import Affine
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.madrid import fabric, modern, trees, waters
from atlas.fetch import raw_path
from atlas.importers import catastro, ghsl_built, ghsl_height, ign_mdt, osm_madrid
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_madrid.SOURCE_ID, catastro.SOURCE_ID, ign_mdt.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Mayrit", "until": 1085}]
# Houses from before this year pave the ground only in their own years: the Roman villas and their farms. The codes of
# the older cover have steps of 8 years from 10 BCE.
LATER, OLD_YEARS = 800, (-10, 8)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings are the Spanish cadastre's, with the year it gives each and a height from the floors "
    "of its parts; beyond the seven municipalities read from the cadastre, they are OpenStreetMap's with years from satellites. Where the "
    "cadastre gives an old house a round year, a year is drawn between the time the city reached the place and that year. Earlier houses are "
    "laid out by rule between today's streets, as many in each age as a quarter is thought to have had, and end when a house of today or a "
    "street cut later takes their ground. Outside the old town, a house of today that came long after the city reached its place has one "
    "before it. The walls, the streams, the villages and the extent of the city through time are drawn by hand. The ground is IGN's."
)
UNCERTAINTY = (
    "No single house before the 19th century is evidence of a house in that place, and how full each quarter was is an estimate. The houses "
    "of today keep the cadastre's year, which for an old building may be that of a thorough renovation, or a round year. Mayrit's walls and the "
    "Christian wall are drawn through their remains and the places of their gates and can be wrong by tens of metres, and the Islamic town "
    "outside its citadel is little known. The streams' courses, the Manzanares's bed before its walls, the villages' sizes and the years of "
    "the farms are guesses. The houses that stood before today's outside the old town take today's outlines, which is a simplification. "
    "The ground is today's."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings: Dirección General del Catastro (CC BY 4.0); ground: MDT05 CC BY 4.0 scne.es "
    "(Instituto Geográfico Nacional); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def madrid(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MADRID):
        return [_madrid(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """IGN's squares stitched into one grid, since squares that only touch leave a seam half a cell wide between them."""
    lock = city.lock(ign_mdt.SOURCE_ID)
    cells = round(ign_mdt.SIDE / ign_mdt.STEP)
    whole = np.full((cells * ign_mdt.COUNT, cells * ign_mdt.COUNT), np.nan)
    north = ign_mdt.SOUTH + ign_mdt.SIDE * ign_mdt.COUNT
    for download in ign_mdt.DOWNLOADS:
        grid, transform = ign_mdt.read(raw_path(data_dir, lock.get(download.name).sha256))
        row, column = round((north - transform.f) / ign_mdt.STEP), round((transform.c - ign_mdt.WEST) / ign_mdt.STEP)
        whole[row:row + grid.shape[0], column:column + grid.shape[1]] = grid
    corner = Affine(ign_mdt.STEP, 0, ign_mdt.WEST, 0, -ign_mdt.STEP, north)
    return ground.heights([ground.Raster(whole, corner, ign_mdt.CRS, ign_mdt.STEP)])


def _squares(geography: dict, features: list[Feature]) -> list[tuple]:
    wanted = {s["osm"] for s in geography["squares"] if "osm" in s}
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - outlines.keys():
        raise ValueError(f"OpenStreetMap has no square {', '.join(sorted(missing))}")
    return [(outlines[s["osm"]] if "osm" in s else place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]


def _madrid(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_madrid.SOURCE_ID, osm_madrid.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    now = waters.today(features, inland)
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

    growth = lots.Growth(geography["later"], np.random.default_rng(1561))
    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, data_dir, growth)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    cuts = fabric.opened(geography)
    cut = shapely.union_all([shape for _, shape in cuts])
    wet = water.before(water.years[0]).buffer(4)
    old = fabric.towns(geography, features, wet, cut)
    old = fabric.until(old, standing, cuts)
    gone = fabric.before(found, growth, fabric.front(geography), shapely.union_all([place.area(t["area"]) for t in geography["towns"]]))
    spots = np.array([h.shape.centroid.coords[0] for h in found if h.start < 1920])
    around = fabric.villages(geography["villages"], spots, wet)
    grown = lots.outlines(geography["later"])[-1][1]
    country = fabric.farms(wet, shapely.union_all([grown, *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.6) for v in geography["villages"])]))
    earlier_houses = landmarks.cleared([*old, *gone], [*taken, *squares, *strips])
    before = landmarks.replaced(landmarks.cleared([*around, *country], [*taken, *squares, *strips]), [*standing, *earlier_houses])
    houses = [*standing, *earlier_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    walled = shapely.prepared.prep(place.area(geography["towns"][1]["area"]))
    roads = today.ways(features, walled, cKDTree(middles), starts, rail_from=1851, old_from=1200, motorways_from=1970, water=now.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1870) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    avenues += [(place.line(s["points"]), place.year(s["from"]) + 3) for s in geography["streets"] if place.year(s["to"]) == place.NOW]
    planted = trees.plant(green, features, geography, water, houses + city.taken_land(taken), standing, avenues)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets([{**s, "points": rounded(s["points"])} for s in geography["streets"]], now), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Madrid", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(earlier_houses):,} earlier in the town, {len(before):,} in villages and farms, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def rounded(points: list, times: int = 3) -> list:
    """A hand-drawn road with its bends cut round (Chaikin), so that its pieces meet without gaps."""
    line = np.array(points, float)
    for _ in range(times):
        if len(line) < 3:
            break
        a, b = line[:-1], line[1:]
        line = np.vstack([line[:1], np.column_stack([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]).reshape(-1, 2), line[-1:]])
    return line.tolist()


STEPS = {"city": madrid}
