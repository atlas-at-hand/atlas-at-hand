"""Córdoba, from Roman Corduba to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the quarters and suburbs through time are written by hand in content/cordoba.
Today's buildings, with their years and floors, are the Spanish cadastre's (modern.py), the ground is IGN's, the houses
before ours are in fabric.py and the trees in trees.py. The Guadalquivir is today's, as its banks at the city moved little.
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
from atlas.derivations.city.shores import Waters
from atlas.derivations.cordoba import fabric, modern, trees
from atlas.derivations.madrid import modern as cadastre
from atlas.derivations.madrid import rounded
from atlas.fetch import raw_path
from atlas.importers import catastro_cordoba, ghsl_built, ghsl_height, ign_mdt_cordoba, osm_andalucia
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_andalucia.SOURCE_ID, catastro_cordoba.SOURCE_ID, ign_mdt_cordoba.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Corduba", "until": 712}, {"name": "Qurṭuba", "until": 1236}]
# Houses from before this year pave the ground only in their own years: Corduba, the suburbs of the caliphate and
# Madinat al-Zahra, all of which were given up. The codes of the older cover have steps of 6 years from 200 BCE.
LATER, OLD_YEARS = 1100, (-200, 6)
# Smaller ponds would be specks.
SMALLEST = 2500

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings are the Spanish cadastre's, with the year it gives each and a height from the floors "
    "of its parts; beyond the municipality of Córdoba they are OpenStreetMap's with years from satellites. Where the cadastre gives an old "
    "house a round year, a year is drawn between the time the city reached the place and that year. Earlier houses are laid out by rule, "
    "inside the walls between today's streets, as many in each age as a quarter is thought to have had, and end when a house of today takes "
    "their ground. The suburbs of the caliphate, Madinat al-Zahra's town, the walls, the farms and the extent of the city through time are "
    "drawn by hand. The ground is IGN's, and the Guadalquivir is today's."
)
UNCERTAINTY = (
    "No single house before the 19th century is evidence of a house in that place, and how full each quarter was is an estimate. The extent "
    "of the suburbs of the 10th century is known from excavations in patches, and how many people lived in them is debated, from 100,000 to "
    "far more. The walls are drawn through their remains and gates and can be wrong by tens of metres. Where Madinat al-Zahira stood is not "
    "known, so it is left out. The houses of today keep the cadastre's year, which for an old building may be that of a thorough renovation, "
    "or a round year. The ground and the river are today's."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings: Dirección General del Catastro (CC BY 4.0); ground: MDT05 CC BY 4.0 scne.es "
    "(Instituto Geográfico Nacional); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def cordoba(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CORDOBA):
        return [_cordoba(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, mdt=ign_mdt_cordoba) -> ground.Ground:
    """The ground from IGN's squares. `mdt` is the importer of a city's squares (Granada's reads its own)."""
    return ground.heights([ground.Raster(*stitched(data_dir, mdt), mdt.CRS, mdt.STEP)])


def stitched(data_dir: Path, mdt) -> tuple[np.ndarray, Affine]:
    """IGN's squares in one grid, since squares that only touch leave a seam half a cell wide between them."""
    lock = city.lock(mdt.SOURCE_ID)
    cells = round(mdt.SIDE / mdt.STEP)
    whole = np.full((cells * mdt.COUNT, cells * mdt.COUNT), np.nan)
    north = mdt.SOUTH + mdt.SIDE * mdt.COUNT
    for download in mdt.DOWNLOADS:
        grid, transform = mdt.read(raw_path(data_dir, lock.get(download.name).sha256))
        row, column = round((north - transform.f) / mdt.STEP), round((transform.c - mdt.WEST) / mdt.STEP)
        whole[row:row + grid.shape[0], column:column + grid.shape[1]] = grid
    return whole, Affine(mdt.STEP, 0, mdt.WEST, 0, -mdt.STEP, north)


def _squares(geography: dict, features: list[Feature]) -> list[tuple]:
    wanted = {s["osm"] for s in geography["squares"] if "osm" in s}
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - outlines.keys():
        raise ValueError(f"OpenStreetMap has no square {', '.join(sorted(missing))}")
    return [(outlines[s["osm"]] if "osm" in s else place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]


def _river(inland: list) -> shapely.Geometry:
    """The Guadalquivir and the larger ponds."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([p for p in inland if p.area > SMALLEST]).intersection(window)


def _cordoba(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_andalucia.SOURCE_ID, osm_andalucia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    now = _river(inland)
    water = Waters(now, [(place.NOW, now)])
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

    growth = lots.Growth(geography["later"], np.random.default_rng(1236))
    found = cadastre.houses(features, {e["osm"] for e in entries if "osm" in e}, data_dir, growth, source=catastro_cordoba)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    wet = now.buffer(4)
    walled = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t.get("walled")])
    old = fabric.towns(geography, features, wet, walled)
    old = fabric.until(old, standing)
    gone = fabric.before(found, growth, walled)
    spots = np.array([h.shape.centroid.coords[0] for h in found if h.start < 1930])
    around = fabric.villages(geography["villages"], spots, wet)
    grown = lots.outlines(geography["later"])[-1][1]
    country = fabric.farms(wet, shapely.union_all([grown, walled.buffer(600)]))
    earlier_houses = landmarks.cleared([*old, *gone], [*taken, *squares, *strips])
    before = landmarks.replaced(landmarks.cleared([*around, *country], [*taken, *squares, *strips]), [*standing, *earlier_houses])
    houses = [*standing, *earlier_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    inside = shapely.prepared.prep(walled)
    roads = today.ways(features, inside, cKDTree(middles), starts, rail_from=1859, old_from=1236, motorways_from=1975, water=now.buffer(-3), tolerance=2.0)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1900) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, geography, water, houses + city.taken_land(taken), standing, avenues, old)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets([{**s, "points": rounded(s["points"])} for s in geography["streets"]], now), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Córdoba", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(earlier_houses):,} earlier in the town and its suburbs, {len(before):,} in villages and farms, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": cordoba}
