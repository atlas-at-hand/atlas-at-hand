"""Seville, from the Copper Age settlement of Valencina through Hispalis and Ishbiliya to today, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters, the quarters and villages through time are written by hand in
content/seville. Today's buildings are OpenStreetMap's and IGN's with estimated years (modern.py), the ground is IGN's, the
houses before ours are in fabric.py and the trees in trees.py. The Guadalquivir changed its bed here more than
once, by itself and by digging, and seoul/waters.py puts each course in its years.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from affine import Affine
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cordoba import _squares, stitched
from atlas.derivations.madrid import rounded
from atlas.derivations.seoul.waters import waters
from atlas.derivations.seville import fabric, modern, trees
from atlas.importers import ghsl_built, ghsl_height, ign_mdt_seville, osm_andalucia
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_andalucia.SOURCE_ID, modern.SOURCE_ID, ign_mdt_seville.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Valencina", "until": -1000}, {"name": "Spal", "until": -206}, {"name": "Hispalis", "until": 712}, {"name": "Ishbiliya", "until": 1248}]
# Houses from before this year pave the ground only in their own years: Valencina, Italica and the suburbs that the siege
# of 1247 emptied. The codes of the older cover have steps of 17 years from 3000 BCE.
LATER, OLD_YEARS = 1240, (-3000, 17)
# The river's height in metres. Ground of today that was water is drawn at it, up to `BANKS` metres.
TIDE, BANKS = 1.5, 16.0

# The open pit of the copper mine Cobre Las Cruces at the northern edge, dug in this century to below the level of the sea: its middle in metres
# of UTM zone 30, and how far from it the land is as it was, to the east and to the north.
PIT, PIT_REACH = (226_780, 4_154_460), (900, 1400)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings are OpenStreetMap's, and where it has none those of Spain's Instituto Geográfico "
    "Nacional with their floors, from Overture Maps. Their years are estimated from hand-drawn outlines of the growing city, from their floors "
    "and from the built ground that satellites saw since 1975. Earlier houses are laid out by rule, inside "
    "the walls between today's streets, as many in each age as a quarter is thought to have had, and end when a house of today takes their "
    "ground. The river before 1100 follows the maps of Borja Barrera and others (2018), then Spain's map 1:50,000 and aerial photographs. "
    "The walls, the farms and the extent of the city through time are drawn by hand. The ground is IGN's."
)
UNCERTAINTY = (
    "No single house before the 19th century is evidence of a house in that place, and how full each quarter was is an estimate. The river's "
    "courses before the 18th century can be wrong by 200 metres and their years by a century. The size of Hispalis, its wall, forum and "
    "harbour are debated, and so is the place of the church of Isidore. The wall of about 1100 is drawn through its remains and gates and "
    "can be wrong by tens of metres. The years of nearly all of today's houses are estimates. The ground is today's in every year, so the "
    "beds dug since 1926 show as low ground before they held water."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); Overture Maps Foundation, with buildings of the Instituto Geográfico Nacional (España) (CC BY 4.0) "
    "and Microsoft ML Buildings (ODbL); ground: MDT05, old courses of the river: "
    "Mapa Topográfico Nacional 1:50.000, first edition, CC BY 4.0 ign.es, and aerial photographs of 1956 and 1973 to 1986, CC BY 4.0 scne.es "
    "(Instituto Geográfico Nacional); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def seville(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SEVILLE):
        return [_seville(record, data_dir, data_dir / "web" / release)]


def filled(grid: np.ndarray, corner: Affine) -> np.ndarray:
    """The ground with the pit of the mine filled up from its rim, as the land lay in every other age."""
    rows, columns = np.mgrid[0:grid.shape[0], 0:grid.shape[1]]
    x, y = corner.c + (columns + 0.5) * corner.a, corner.f + (rows + 0.5) * corner.e
    away = np.hypot((x - PIT[0]) / PIT_REACH[0], (y - PIT[1]) / PIT_REACH[1])
    inside, rim = away < 1, (away >= 1) & (away < 1.03)
    out = grid.copy()
    out[inside] = LinearNDInterpolator(np.column_stack([x[rim], y[rim]]), grid[rim])(x[inside], y[inside])
    return out


def _seville(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_andalucia.SOURCE_ID, osm_andalucia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters(features, geography, inland)
    now = water.today
    every_water = shapely.union_all([now, *(shape for _, shape in water.ages)])
    # The pictures of the earlier waters take minutes, mostly outside Python, so a thread draws them.
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)
    grid, corner = stitched(data_dir, ign_mdt_seville)
    heights = ground.heights([ground.Raster(filled(grid, corner), corner, ign_mdt_seville.CRS, ign_mdt_seville.STEP)])
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, every_water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    growth = lots.Growth(geography["later"], np.random.default_rng(1248))
    sites = shapely.union_all([shape for shape, _, until in taken if until >= place.NOW])
    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, sites, data_dir, growth)
    standing = fabric.dry(landmarks.cleared(modern.buildings(found), [*taken, *squares]), water)
    wet = now.buffer(4)
    walled = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t.get("walled")])
    old = fabric.until(fabric.towns(geography, features, wet, walled), standing)
    gone = fabric.before(found, growth, walled)
    spots = np.array([h.shape.centroid.coords[0] for h in found if h.start < 1930])
    around = fabric.villages(geography["villages"], spots, wet)
    grown = lots.outlines(geography["later"])[-1][1]
    country = fabric.farms(wet, shapely.union_all([grown, walled.buffer(600)]))
    earlier_houses = fabric.dry(landmarks.cleared([*old, *gone], [*taken, *squares, *strips]), water)
    before = landmarks.replaced(fabric.dry(landmarks.cleared([*around, *country], [*taken, *squares, *strips]), water), [*standing, *earlier_houses])
    houses = [*standing, *earlier_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    inside = shapely.prepared.prep(walled)
    roads = today.ways(features, inside, cKDTree(middles), starts, rail_from=1859, old_from=1248, motorways_from=1975, water=now.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1900) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, geography, water, houses + city.taken_land(taken), standing, avenues, old)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "tide": TIDE, "tide_below": BANKS, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets([{**s, "points": rounded(s["points"])} for s in geography["streets"]], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Seville", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(earlier_houses):,} earlier in the town and its suburbs, {len(before):,} in villages and farms, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": seville}
