"""Uruk, from two villages by the marshes to the first great city and the empty mounds of today, with al-Khidhr on the Euphrates, for
the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the canals and the quarters of each age are written by hand in content/uruk. The river
in its old and its new bed is laid by Ur's code (ur/river.py). The houses before ours are in fabric.py, today's in modern.py, and
the palms in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.babylon import river as babylon_river
from atlas.derivations.baghdad.river import valley as watered
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief, rough
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.ur import river
from atlas.derivations.uruk import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iraq
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iraq.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into
# today's al-Khidhr and its farms.
LATER = 1700
# The codes of the older cover start before the first village and have steps of 27 years, so that they reach LATER.
OLD_YEARS = (-5020, 27)
# The model of heights has two tower mounds as hills, which their landmarks draw: Eanna's ziggurat, in OpenStreetMap, and the ziggurat of
# Anu, in content/uruk/landmarks.yaml. So many metres around them are taken as part of the hill.
AROUND_TOWER, AROUND_ANU = 14.0, 10.0
TOWER, ANU = "w1311535415", "anu-ziggurat"
# How far from today's Euphrates the land is under crops, in metres, and how much and over what length its edge wanders. An
# estimate: the rest is dry, except where OpenStreetMap has green land.
FIELDS_BY_RIVER = (2400.0, 700.0, 2600.0)
# The larger streets of old al-Khidhr are lanes of earth from the first year until they get asphalt in the second.
LANES = (1921, 1960)
# The King's Canal ran in the old bed of the river until about this year.
CANAL_UNTIL = 640

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: long halls between rows of rooms, courts and pillars "
    "with cones of coloured clay, terraces and temple towers of mud brick, walls with buttresses around courts, and halls and boats of reeds. "
    "Where only the place or a description is known, the rest is a plain reconstruction, and buildings that stand for a person or a craft are "
    "named as imagined. The ziggurat, the Stone Building and the line of the city wall are OpenStreetMap's. The early buildings of Eanna and of "
    "the district of Anu follow plans by Lamassu Design Gurdjieff, and the temples of the last age a plan by Zunkir, all on Wikimedia Commons "
    "(CC BY-SA 3.0), set on the ground by those places. Today's buildings are the outlines of Overture Maps, nearly all of them drawn by "
    "programs from satellite pictures; they take their height from the mean of their hectare, as satellites measured it in 2018, and their year "
    "from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older town. Earlier houses are laid out by rule, "
    "small ones on narrow lanes, and as many in each century as the articles' sizes of the city allow. The houses that ended when the city was "
    "sacked, emptied or left become low heaps of clay. Palms are laid out by chance, thickest near the water of their age."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no quarter of ordinary houses from the great time of Uruk has been dug, and no single one is "
    "evidence of a house in that place. Years before 1000 BCE follow the middle chronology, and those before 2300 BCE can be wrong by a century "
    "or two. Articles put the same buildings of Eanna at different dates, and nobody knows which of them were temples. Estimates of how many "
    "people lived in the city about 3000 BCE go from 25,000 to 80,000. All heights are guesses except those of the terrace of the White Temple, "
    "13 metres, and the first step of the ziggurat, 11.2 metres. The bed of the old Euphrates follows a low ridge of silt in today's ground, and "
    "its line east of the city, the canals, the marsh lakes, the villages and all streets are estimates. So is the year when the river left, "
    "drawn here at 900 BCE. The gates, the temples of Sin-kashid and those of the districts under Babylon are known from texts, and their places "
    "are guesses. That Gilgamesh built the wall is told by the epic; no inscription of a builder has been found. The ground is today's, with its "
    "mounds at all dates, estimated from a model of the surface, and can be wrong by several metres. So the first villages stand on hills that "
    "their own ruins made later. What was dug below the ground is drawn with banks around it, because the map's ground has no holes."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; plans after "
    "Lamassu Design Gurdjieff and Zunkir (Wikimedia Commons, CC BY-SA 3.0); heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def _straight(points: list) -> bool:
    line = shapely.LineString(points)
    return line.length > 40 and np.hypot(*np.subtract(points[-1], points[0])) > 0.95 * line.length


def hills(features: list[Feature], entries: list[dict]) -> BaseGeometry:
    """The two mounds that landmarks draw, so that the ground goes without them."""
    tower = next(place.plane(f.shape) for f in features if f.id == TOWER)
    anu = next(e for e in entries if e["id"] == ANU)
    square = place.rectangle(*place.spot(anu["at"]), anu["shape"]["width"], anu["shape"]["depth"], anu["turn"])
    return shapely.union_all([tower.buffer(AROUND_TOWER, join_style="mitre"), square.buffer(AROUND_ANU, join_style="mitre")])


def one_floor(floors: list[tuple[BaseGeometry, float]], reach: float = 26.0, most: float = 2.5) -> list[tuple[BaseGeometry, float]]:
    """The floors to make level, the largest last. One that lies in or beside a larger one, and no more than `most` metres above or below it,
    takes its height, so that no slope between two courts comes through their floors."""
    done: list[tuple[BaseGeometry, float]] = []
    for area, z in sorted(floors, key=lambda floor: -floor[0].area):
        done.append((area, next((other for larger, other in done if abs(other - z) <= most and larger.distance(area) < reach), z)))
    return done[::-1]


def uruk(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.URUK):
        return [_uruk(record, data_dir, data_dir / "web" / release)]


def _uruk(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iraq.SOURCE_ID, osm_iraq.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    euphrates, water = babylon_river.today(features, inland)
    waters, valley = river.waters(geography, euphrates, water), watered(geography)
    ancient, late, whole = waters.before(place.year("1900 BCE")), waters.before(place.year("500 BCE")), waters.today
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, euphrates), euphrates, hills(features, entries))
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, one_floor(floors))
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, shapely.union_all([ancient, euphrates]))
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, closed)
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    reach, uneven, wave = FIELDS_BY_RIVER
    crops = shapely.intersection(valley, rough(euphrates.buffer(reach), uneven, wave))
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], cairo_modern.fields(crops, whole, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1920, old_from=LANES[1], motorways_from=1985, water=whole.buffer(-3), tolerance=1.5)
    # Roundabouts and ramps came with the cars.
    lanes = [{**r, "from": LANES[0], "to": LANES[1], "surface": "earth", "width": 5.0} for r in roads if r["from"] == LANES[1] and _straight(r["points"]) and old.contains(shapely.LineString(r["points"]))]
    # A street ends at the river, or the canal in its old bed, of its own age.
    ages: list[list[dict]] = [[], [], []]
    for street in geography["streets"]:
        ages[0 if place.year(street["to"]) <= place.year(geography["river"]["old"]["until"]) else 1 if place.year(street["to"]) <= CANAL_UNTIL else 2].append(street)
    streets = [way for entries_of, water_of in zip(ages, (ancient, late, whole), strict=True) for way in city.streets(entries_of, water_of)]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *lanes, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Uruk", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": uruk}
