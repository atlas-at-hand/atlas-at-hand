"""Angkor, the Khmer capital, from the first temples on the plain about 800 to Siem Reap today, for the map close up
(atlas/derivations/city).

The temples' dates and sizes, the barays, moats and walls, the zones of the medieval city and the town through time are
written by hand in content/angkor. The water is in waters.py, the ground under the forest in relief.py, the houses before
ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.angkor import fabric, modern, relief, trees, waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_cambodia
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_cambodia.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last. What came later grew into today's town.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 5 years, so that they reach 2070.
OLD_YEARS = (790, 5)
# The names of the city through time, before its name of today.
NAMES = [{"name": "Yasodharapura", "until": 1432}, {"name": "Angkor", "until": 1907}]

METHOD = (
    "Temples are drawn from their published plans, sizes and dates as simple solids: terraces in steps, galleries around courts, "
    "gates and towers. Where only the place or the ground plan is known, the rest is a plain reconstruction. The barays, moats, "
    "ponds and the river are OpenStreetMap's, with the years each held water drawn by hand; the dry East Baray and Indratataka "
    "are outlines drawn by hand. The ground is Copernicus's model of the surface with the forest taken away: the open plain is "
    "found from the lowest cells within 3 km, and what stands over it across more than 300 m is forest. Today's buildings are "
    "the outlines of Overture Maps, which joins OpenStreetMap's with those that Google's and Microsoft's programs drew from "
    "satellite pictures; they take their height from the mean of their hectare and their year from the growth of the built-up "
    "ground since 1975. The medieval houses are laid out by rule from what lidar showed: wooden houses on mounds beside small "
    "ponds, on a grid of embankments inside Angkor Wat's and Angkor Thom's enclosures, and in groups along embankments and "
    "around ponds outside them, as many in each age as each zone is thought to have held. The villages after the court left "
    "are one wooden house before each of today's village houses, from a year drawn for each square kilometre. The forest "
    "stands where it stands today, from a year after the city emptied drawn for each tree."
)
UNCERTAINTY = (
    "No single house before about 1990 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. The medieval zones, their edges and how full they were in each century are estimates from published descriptions of "
    "the lidar and of excavations; the lidar data are not open, so the mounds, ponds and embankments are laid out by rule and not "
    "traced. How many people lived at Angkor is debated. When the East Baray, the Indratataka and the Jayatataka stopped holding water "
    "is not known to the decade. The temples' upper parts that are gone, such as the Baphuon's tower and the Phimeanakas's, are "
    "reconstructions, and the wooden halls of the palace are guesses. When the forest came back to each place is a guess. The "
    "ground is today's, estimated from a model of the surface, and can be wrong by a few metres under the forest."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def angkor(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ANGKOR):
        return [_angkor(record, data_dir, data_dir / "web" / release)]


def _angkor(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_cambodia.SOURCE_ID, osm_cambodia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 2) for s in geography["streets"]])
    # The temples' land, before the ground is known, for the medieval houses to keep off.
    _, rough_taken, _ = landmarks.landmarks(entries, features, _Flat())
    walls_ = shapely.union_all([place.line(w["points"]).buffer(w["width"] / 2 + 4) for w in geography["walls"] if "points" in w])
    named = waters.waters(features, geography, inland, [])
    closed = shapely.union_all([named.today.buffer(4), *(shape.buffer(4) for _, shape in named.ages), streets, walls_,
                                *(shape for shape, _, _ in rough_taken)])
    old, ponds, gardens = fabric.medieval(geography, closed)
    water = waters.waters(features, geography, inland, ponds)
    # Every water of every age, for the trees to keep out of: today's, the named ones and the medieval ponds.
    every_water = shapely.union_all([water.today, named.today, *(shape for _, shape in named.ages), *(shape for shape, _, _ in ponds)])

    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    hills = [place.area(h["area"]) for h in geography["hills"]]
    levels = [water.today, *(shape for _, shape in water.ages)]
    heights, canopy = relief.bare(surface, terrain.bare(surface, shapely.Polygon()), hills, levels)
    earlier = _shores(folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, [shape for shape, _, _ in taken])
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, features), [*taken, *strips])
    before = landmarks.cleared([*old, *fabric.villages(standing, geography)], [*taken, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, [], later=LATER, old_years=OLD_YEARS)
    forest = _forest(canopy)
    ground.write_land(folder / "land.webp", [water.today], [*(s for s, _ in green), forest], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    town = shapely.prepared.prep(place.area(geography["town"][0]["areas"][0]))
    roads = today.ways(features, town, cKDTree(middles), starts, rail_from=9999, old_from=1920, motorways_from=2000, water=water.today.buffer(-3), tolerance=1.5, earliest=1920)
    overgrown = {e["id"] for e in entries if e.get("overgrown")}
    clear = [(shape, start, end) for (shape, start, end), mark in zip(taken, _phase_marks(marks), strict=True) if mark not in overgrown]
    ruins = [shape for (shape, _, _), mark in zip(taken, _phase_marks(marks), strict=True) if mark in overgrown]
    kept = [(place.area(k["area"]), place.year(k["until"])) for k in geography["kept"]]
    planted = trees.plant(green, canopy, every_water, houses + city.taken_land(clear), gardens, ruins, kept)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.today), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Angkor", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} medieval), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


class _Flat:
    """Level ground, for finding the land of the landmarks before the ground is known."""

    def at(self, x, y):
        return np.zeros(np.size(x))


def _shores(folder: Path, water: shores.Waters) -> list[dict]:
    """shores.write, with the pictures of each three ages made side by side, as there are many ages here."""
    years = water.years
    groups = [years[first:first + 3] for first in range(0, len(years), 3)]
    with ProcessPoolExecutor(min(len(groups), 8), mp_context=multiprocessing.get_context("fork")) as pool:
        for done in [pool.submit(ground.write_shores, folder / f"shores-{i}.webp", [water.before(year) for year in group]) for i, group in enumerate(groups)]:
            done.result()
    return [{"until": year, "path": f"{folder.name}/shores-{i}.webp", "channel": k} for i, group in enumerate(groups) for k, year in enumerate(group)]


def _phase_marks(marks: list[dict]) -> list[str]:
    """The id of the landmark of each entry of `taken`, which holds one per phase."""
    return [m["id"] for m in marks for _ in m["phases"]]


def _forest(canopy: ground.Ground) -> shapely.Geometry:
    """Today's forest as an area, for the map's green land."""
    x, y = ground.centres(place.HALF, canopy.all.shape[0])
    step = 2 * place.HALF / canopy.all.shape[0]
    high = canopy.all >= relief.CANOPY
    boxes = shapely.box(x[high] - step / 2, y[high] - step / 2, x[high] + step / 2, y[high] + step / 2)
    return shapely.union_all(boxes).buffer(-step * 0.3).buffer(step * 0.3)


STEPS = {"city": angkor}
