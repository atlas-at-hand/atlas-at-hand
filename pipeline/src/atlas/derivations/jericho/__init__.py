"""Jericho, from the camps at the spring about 10,000 BCE to the town of today, deep below the sea, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the quarters, the oasis and the levels of the mounds are written by hand in content/jericho. The
growing mounds are in relief.py, the Dead Sea and the Jordan in waters.py, the houses before ours in fabric.py, today's in modern.py, and the
palms in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.jericho import fabric, modern, oasis, relief, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_israel_palestine
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_israel_palestine.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's town.
LATER = 1870
# The codes of the older cover start before the first camp and have steps of 48 years, so that they reach LATER.
OLD_YEARS = (-10010, 48)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, the rest is a plain "
    "reconstruction. The mound of Tell es-Sultan grows in eight steps, from the floor of the plain to today's height with the diggers' trenches. The water of "
    "the Dead Sea before our time covers the ground of today below its old levels. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that Microsoft's programs drew from satellite pictures; they take their height from their tags or from the mean of their "
    "hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975 or from outlines drawn by hand. Earlier "
    "houses are laid out by rule, as many in each age as the town is thought to have had. Palms, orchards and balsam are laid out by chance in the oasis."
)
UNCERTAINTY = (
    "Dates before 3000 BCE can be wrong by centuries, and scholars use more than one chronology. How high the mound was in each age, and so the level on "
    "which people lived, is an estimate from the depth of the layers. The Neolithic wall was found on three sides of the mound, and its line between those "
    "spots is a guess, as are most of the lines of the later walls. What the tower was for is disputed. Whether and when the town of the Book of Joshua "
    "fell is a matter of scripture and debate, and the texts say who holds what. No single house before about 1950 is evidence of one in that place, and "
    "neither is any palm or orchard. How large the oasis was in each age, the lines of old channels and the levels of the Dead Sea before 1930 are estimates. The heights of "
    "buildings of which only foundations are left are guesses. The ground is today's, estimated from a model of roofs, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def jericho(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.JERICHO):
        return [_jericho(record, data_dir, data_dir / "web" / release)]


def begins(entry: dict) -> int:
    return place.year(entry["phases"][0][0])


def seated(ages: relief.Ages, entries: list[dict], features: list) -> tuple[list[dict], list]:
    """The landmarks on the mounds, each on the ground of the age in which it was built, and their land. That ground is made level under them."""
    own = [[e for e in entries if start <= begins(e) < end] for start, end, _ in ages.spans()]
    ages.level([landmarks.landmarks(some, features, age)[2] for some, (_, _, age) in zip(own, ages.spans(), strict=True)])
    done = [landmarks.landmarks(some, features, age)[:2] for some, (_, _, age) in zip(own, ages.spans(), strict=True)]
    return [mark for marks, _ in done for mark in marks], [land for _, taken in done for land in taken]


def _jericho(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_israel_palestine.SOURCE_ID, osm_israel_palestine.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    # Most of the hills are nature reserves on the map, and bare.
    inland, green, plots = city.land([f for f in features if f.tags.get("leisure") != "nature_reserve"])
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief.today(surface, shapely.union_all([place.area(a) for a in geography["flat"]]))
    water = waters.waters(geography, features, inland, heights)

    mounds = shapely.union_all([place.area(m["area"]) for m in geography["ground"]["mounds"]])
    raised = [e for e in entries if "at" in e and mounds.contains(shapely.Point(place.spot(e["at"])))]
    level = [e for e in entries if e not in raised]
    heights = ground.levelled(heights, landmarks.landmarks(level, features, heights)[2])
    ages = relief.Ages(heights, geography)
    on_mounds, taken_there = seated(ages, raised, features)
    heights = ages.now
    marks, taken, _ = landmarks.landmarks(level, features, heights)
    marks, taken = [*marks, *on_mounds], [*taken, *taken_there]
    order = {e["id"]: i for i, e in enumerate(entries)}
    marks.sort(key=lambda m: order[m["id"]])
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    folder.mkdir(parents=True, exist_ok=True)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = [line for start, end, age in ages.spans()
             for line in landmarks.lines({**geography, "walls": [w for w in geography["walls"] if start <= place.year(w["from"]) < end],
                                          "aqueducts": geography["aqueducts"] if end > place.NOW else [], "bridges": geography["bridges"] if end > place.NOW else []}, features if end > place.NOW else [], age, water.today)]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    sites = shapely.union_all([place.area(points) for points in geography["sites"]])
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(sites)) if part.area > 300]
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.on_ages([*fabric.towns(geography, closed), *fabric.villages(geography, closed)], ages)
    before = shores_kept(landmarks.cleared(towns, [*taken, *squares, *strips]), water)
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)

    near, thicket = oasis.nearness(geography, heights), waters.thicket(features)
    outer = [part for part in plots if part.area > 2000 and oasis.at(near, *part.centroid.coords[0]) < 0.4]
    ground.write_land(folder / "land.webp", [water.today], [*(s for s, _ in green), *outer], [], valley=np.maximum(near, ground.mask([thicket])))
    earlier = shores.write(folder, water)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=place.NOW, old_from=1930, motorways_from=1990,
                       water=water.today.buffer(-3), tolerance=1.5, earliest=1930)
    planted = trees.plant(green, outer, thicket, geography, near, water, houses + city.taken_land(taken) + city.taken_land([(sites, 1868, place.NOW)]))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "lowland": True, "old_years": OLD_YEARS, "shores": earlier, "ground_before": ages.write(folder), "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], water.today, every=8), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Jericho", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def shores_kept(houses: list[Building], water: shores.Waters) -> list[Building]:
    """Houses that stand on dry land in all their years. The Dead Sea has only fallen since the first of its levels."""
    wet = water.before(place.here().first).buffer(20)
    shapely.prepare(wet)
    return [b for b in houses if not wet.contains(b.shape.centroid)]


STEPS = {"city": jericho}
