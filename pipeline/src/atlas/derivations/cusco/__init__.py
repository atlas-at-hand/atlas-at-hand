"""Cusco, from the first farming villages of the valley to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the rivers, the terraces and the quarters through time are written by hand in
content/cusco. The rivers are in rivers.py, the terraces in terraces.py, the houses before ours in fabric.py, and
today's in modern.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cusco import fabric, modern, rivers, terraces, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_peru
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_peru.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before the conquest belong to the Inca city and the villages before it. What was built later still stands
# or grew into today's city.
LATER = 1534
# The codes of the older cover start in 1010 BCE and have steps of 12 years, to reach 2050.
OLD_YEARS = (-1010, 12)
# Below this height the ground is drawn rising softly to the lowest height the heights can hold (place.CUSCO.low).
FLOOR = 3200.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The ground is estimated from Copernicus's model of the surface at 30 metres. Today's "
    "buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite pictures. They "
    "take their height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up "
    "ground since 1975, or from hand-drawn outlines of the older city. Earlier houses are laid out by rule between today's streets, as many in "
    "each age as a quarter is thought to have had: the Inca's walled compounds, and the Spanish houses around patios that replaced them. "
    "The rivers' courses, the terraces and the villages are drawn by hand. The terraces' walls follow the lines of equal height of today's ground."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The Inca city's plan is known in outline from its walls that stand, the chroniclers and excavation, but which compound stood on which block, "
    "how many there were and how they looked inside are estimates. Where the Inca palaces stood is told by tradition, and the traditions differ. "
    "The Killke town and the villages before it are known from pottery and a few excavated walls, so their size and shape are guesses. "
    "The years in which the rivers were covered, the extent of the terraces and the steps of their walls are estimates. "
    "The ground is today's, estimated from a model of roofs and treetops, and can be wrong by several metres. Below 3,200 metres, in the far "
    "north-east corner where the land falls to the Vilcanota, it is drawn too high."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def cusco(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CUSCO):
        return [_cusco(record, data_dir, data_dir / "web" / release)]


def floored(heights: ground.Ground) -> ground.Ground:
    """The ground with what lies below FLOOR rising softly towards it, so that it fits the 16 bits that store it."""
    low = place.here().low + 5

    def soft(grid: np.ndarray) -> np.ndarray:
        under = grid < FLOOR
        out = grid.copy()
        out[under] = low + (FLOOR - low) * np.exp((grid[under] - FLOOR) / (FLOOR - low))
        return out

    return ground.Ground(soft(heights.all), soft(heights.inner))


def sacsayhuaman(features: list[Feature]) -> list[shapely.LineString]:
    """The outermost of the three zigzag walls, as OpenStreetMap draws its foot."""
    return [place.plane(f.shape) for f in features if f.id == "w431479258"]


def _cusco(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_peru.SOURCE_ID, osm_peru.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = rivers.today(features, inland)
    waters = rivers.waters(geography, water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = floored(terrain.bare(surface, shapely.Polygon()))
    earlier = shores.write(folder, waters)

    walls = [{**w, "lines": sacsayhuaman(features)} if w.get("osm_line") else w for w in geography["walls"]]
    *_, floors = landmarks.landmarks(entries, features, heights)
    level = [(place.area(f["area"]), f["height"]) for f in geography.get("floors", [])]
    heights = ground.levelled(heights, [*[(shape, float(heights.at(*shape.centroid.coords[0])[0]) + z) for shape, z in level], *floors])
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": walls}, features, heights, water)
    steps, terraced = terraces.walls(geography, heights, features)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips])

    channels = shapely.union_all([rivers.course(c) for c in geography["rivers"]]).buffer(2)
    closed = shapely.union_all([channels, *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    hamlets = fabric.Hamlets(geography)
    towns = fabric.towns(geography, features, closed, hamlets)
    villages = fabric.villages(geography, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]), hamlets)
    pens, paths = hamlets.around()
    before = landmarks.cleared([*towns, *villages, *pens], [*taken, *squares, *strips, *terraced])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS, fields=[shape for shape, _, _ in terraced])
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    farmed = [*fields, *(shape for shape, _, _ in terraced)]
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], [f.intersection(window) for f in farmed])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1908, old_from=1600, motorways_from=1990, water=water.buffer(-3), tolerance=1.5)
    planted = trees.plant(green, geography, waters, houses + city.taken_land(taken), heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": [*lines, *steps], "ways": [*city.streets(geography["streets"], water), *roads, *paths],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Cusco", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(steps)} terrace walls, {len(tiles)} tiles")
    return product


STEPS = {"city": cusco}
