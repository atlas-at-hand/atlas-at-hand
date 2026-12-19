"""Quito, from the first farmers of the valley to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the ravines, the quarters and the villages through time are written by hand in
content/quito. The river and the ponds are in waters.py, the houses before ours in fabric.py, today's in modern.py, and
the trees in trees.py. The ground is Copernicus's, pressed into the 1,310 metres that the map's heights can span
(`squeezed`).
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
from atlas.derivations.quito import fabric, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_ecuador
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_ecuador.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Quito", "until": 1534}]
# Houses from before the Spanish town belong to the Inca town and the farms before it. What was built later still stands
# or grew into today's city.
LATER = 1534
# The codes of the older cover start in 1510 BCE and have steps of 14 years, to reach 2060.
OLD_YEARS = (-1510, 14)
# Below FLOOR the ground rises softly to the lowest height the heights can hold, and above CEILING it is pressed softly
# under the highest (place.QUITO.low and the 1,310 metres above it).
FLOOR, CEILING = 2600.0, 3450.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The ground is estimated from Copernicus's model of the surface at 30 metres. Today's "
    "buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite pictures. They "
    "take their height from the floors OpenStreetMap gives, or from the mean of their hectare as satellites measured it in 2018, and their "
    "year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. Earlier houses are laid out by "
    "rule between today's streets, as many in each age as a quarter is thought to have had: farms of round houses before the Inca, walled "
    "compounds of the Inca town, and the Spanish houses around patios after 1534. The ravines, the quarters and the villages are drawn by hand."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "Almost nothing is known of the plan of the Inca town, which burned in 1534, so its compounds, its size and the places of its palaces are "
    "estimates. The villages before the Inca are known from a few excavated sites, and their size and shape are guesses. The courses and widths "
    "of the ravines and the years in which each was filled are estimates. The ground is today's, estimated from a model of roofs and treetops, "
    "and can be wrong by several metres. It spans more height than the map can hold: the valleys to the east below 2,600 metres are drawn too "
    "high, and the slopes of Pichincha above 3,450 metres too low, so that its summits of about 4,700 metres stand at about 3,750."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def quito(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.QUITO):
        return [_quito(record, data_dir, data_dir / "web" / release)]


def squeezed(heights: ground.Ground) -> ground.Ground:
    """The ground with what lies below FLOOR rising softly towards it and what lies above CEILING pressed softly below the
    highest height the 16 bits hold, so that both bends keep the slope they meet."""
    low = place.here().low + 5
    top = place.here().low + 1300

    def soft(grid: np.ndarray) -> np.ndarray:
        out = grid.copy()
        under, over = grid < FLOOR, grid > CEILING
        out[under] = low + (FLOOR - low) * np.exp((grid[under] - FLOOR) / (FLOOR - low))
        out[over] = CEILING + (top - CEILING) * (1 - np.exp(-(grid[over] - CEILING) / (top - CEILING)))
        return out

    return ground.Ground(soft(heights.all), soft(heights.inner))


def _quito(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_ecuador.SOURCE_ID, osm_ecuador.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _, green, fields = city.land(features)
    now = waters.today(features)
    water = waters.waters(geography, features, now)
    earlier = shores.write(folder, water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = squeezed(terrain.bare(surface, shapely.Polygon()))

    *_, floors = landmarks.landmarks(entries, features, heights)
    level = [(place.area(f["area"]), f["height"]) for f in geography.get("floors", [])]
    heights = ground.levelled(heights, [*[(shape, float(heights.at(*shape.centroid.coords[0])[0]) + z) for shape, z in level], *floors])
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, now)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([now.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    hamlets = fabric.hamlets(geography)
    towns = fabric.towns(geography, features, closed, hamlets)
    villages = fabric.villages(geography, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]), hamlets)
    pens, paths = hamlets.around()
    before = landmarks.cleared([*towns, *villages, *pens], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], [f.intersection(window) for f in fields])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1908, old_from=1534, motorways_from=1975,
                       water=now.buffer(-3), tolerance=1.5)
    planted = trees.plant(green, geography, water, houses + city.taken_land(taken), heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], now), *roads, *paths],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Quito", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": quito}
