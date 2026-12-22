"""Sukhothai from the plain at the edge of the Khmer world around 1100 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the ramparts, waters, quarters and lanes through time are written by hand in content/sukhothai. The water of each
time is read as Ayutthaya's is (ayutthaya/waters.py) and laid into the ground in waters.py. The lesser temples and their ruins are in ruins.py,
today's houses in modern.py and the trees in trees.py. The houses before ours are laid out as Bangkok's are (bangkok/fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.ayutthaya import waters as canals
from atlas.derivations.bangkok import _outlines, fabric
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hue.plain import plain
from atlas.derivations.sukhothai import modern, ruins, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_thailand
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_thailand.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses before this year were of wood, and their ground fell empty again. What was built later grew into today's towns.
LATER = 1900
OLD_YEARS = (1092, 4)
# The people were led away in 1584, and the town moved to the Yom in 1793.
TURNS = (1584, 1793)
# Villages lie where today's do, farther than so many metres from the middles of the old city and the new town: where `CROWDED` houses stand on a
# square of `CROWD` metres a side, and `APART` metres from the next one.
TOWN, CROWD, CROWDED, APART = 1900, 300, 25, 1100
# Metres from a village to the edge of its fields, and the height in metres below which the plain is farmed.
REACH, PLAIN = 1_700.0, 78.0
# When the fields of the villages had grown together, which is a guess.
ALL_FARMED = 1950
# No road between the towns was paved before this year, which is a guess.
PAVED = 1950
NAMES = [{"name": "Sukhodaya", "until": 1238}]

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a plain "
    "reconstruction. The lesser temples stand on the outlines that OpenStreetMap has of their ruins, or for some 130 on its points, with a small hall and a stupa laid "
    "out by rule. Few have a known year, so the rest get one by chance between 1260 and 1470. They fall into ruin by chance between 1560 and 1640 outside the "
    "walls and between 1600 and 1793 inside them. Of the 200 small stupas of Wat Mahathat most are placed by chance. The ramparts, moats and ponds follow what OpenStreetMap has of them. "
    "Today's houses are the outlines of Overture Maps, which joins OpenStreetMap's with those that Google and Microsoft found with programs in satellite pictures. "
    "Those in the grounds of ruins are left out, as programs take stupas for houses, and so are small ones far from both towns. Their years come from the growth of the built-up ground "
    "since 1975, and for large ones of the new town from outlines of it drawn by hand. The houses before today's are laid out by rule: quarters inside and outside the walls, "
    "rows along the rivers and villages where today's are."
)
UNCERTAINTY = (
    "The city of wood left no plan. Where its people lived, how many they were and the lanes between the temples are estimates, and no single house before about 1950 is evidence of a house in that "
    "place. No estimate of the city's population with a source was found. Most temples have no published year, and the year in which each lost its roof is not known; 1584 and 1793 stand for a slow end. "
    "Heights of towers without a published figure, and all roofs, are guesses. When the ramparts and moats were made is known only roughly, and the outer ones may be later than drawn. The banks were probably higher than "
    "today's. Whether the bank of Saritphong held a lake or only turned the streams is disputed; it is drawn as a low bank without a lake until the dam of today. The Yom and its canals have today's course at every date, and the fields, "
    "the woods and the villages of every age before ours are estimates. The ground is today's, estimated from a model of roofs and treetops, and can be wrong by a few metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def sukhothai(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SUKHOTHAI):
        return [_sukhothai(record, data_dir, data_dir / "web" / release)]


def _sukhothai(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_thailand.SOURCE_ID, osm_thailand.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    canals.resolve(features, geography)
    _outlines(features, geography)
    for entry in geography["banks"]:
        entry["area"] = along(features, entry)
    inland, green, fields = city.land(features)
    water = canals.waters(features, geography, inland)
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    dry = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    heights = waters.relief(dry, every_water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    earlier = shores.write(folder, water)

    # The temples come first, and no house stands in their grounds.
    own = {e["osm"] for e in entries if "osm" in e}
    lands = shapely.union_all([shape.buffer(1.5) for shape, *_ in taken])
    temples = ruins.ruins(features, geography, own, shapely.union_all([lands, every_water.buffer(1), *(s for s, *_ in strips)]))
    held = shapely.union_all([b.shape.buffer(4) for b in temples])
    grounds = shapely.union_all([place.area(t["area"]) for t in geography["temples"] if not t.get("standing", True)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    closed = shapely.union_all([every_water.buffer(4), streets, grounds, held])

    rows = modern.outlines(data_dir, features, own, shapely.union_all([grounds, held]))
    geography["villages"] += villages(np.array([[r.middle.x, r.middle.y] for r in rows]), geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, features), [*taken, *strips])
    before = landmarks.cleared(older(geography, features, water, every_water, closed, data_dir), [*taken, *strips])
    before = landmarks.replaced(before, standing)
    houses = [*standing, *before, *temples]
    palaces = [(place.area(t["area"]), 1284, 1470) for t in geography["towns"] if t["name"] == "Royal palace"]
    ground.write_cover(folder / "cover.webp", houses, palaces, later=LATER, old_years=OLD_YEARS)
    # Where a pond or a lake was dug later there were fields before, and the map draws water over them. The grounds of the great temples are never fields. By the middle of the 20th century the fields of the villages meet all over the plain.
    level = plain(dry, shapely.Polygon(), PLAIN).difference(grounds)
    farming = {**geography, "villages": [*geography["villages"], {"name": "All the plain", "at": [place.here().lat, place.here().lon], "levels": [[ALL_FARMED, 1]], "fields": 4 * place.HALF}]}
    farmed = shapely.union_all([shape for shape, _, end, _ in city_fields.spans(farming, [level], REACH) if end >= place.NOW])
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], [*fields, *place.polygons(farmed.difference(shapely.union_all([water.today, *(s for s, _ in green)])))])
    tilled = city_fields.write(folder, farming, [level], reach=REACH)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["old"]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1990, old_from=1938, motorways_from=1990, water=water.today.buffer(-3),
                       tolerance=1.5, earliest=PAVED)
    planted = trees.plant(green, [], geography, water, green_banks(features, geography), houses + city.taken_land(taken), heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier, "fields": tilled,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Sukhothai", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(before):,} before, {len(temples):,} of the lesser temples), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def older(geography: dict, features: list[Feature], water: shores.Waters, every_water: BaseGeometry, closed: BaseGeometry, data_dir: Path) -> list:
    """The houses before today's: the quarters of both towns, the villages, the banks of the rivers, and the farms between them."""
    near = shapely.union_all([*(place.area(e["area"]).buffer(150) for e in [*geography["towns"], *geography["banks"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 2 + 150) for v in geography["villages"])])
    return [*fabric.towns(geography, features, closed, turns=TURNS), *fabric.villages(geography, closed, features, turns=TURNS),
            *fabric.banks(geography, water, closed), *fabric.farms(features, every_water, near, data_dir)]


def along(features: list[Feature], entry: dict) -> list[list[float]]:
    """The ground within `reach` metres of some rivers, as an outline of places."""
    lines = [place.plane(f.shape) for f in features if f.id in entry["along"] and f.shape.geom_type == "LineString"]
    if len({f.id for f in features} & set(entry["along"])) < len(entry["along"]):
        raise ValueError(f"OpenStreetMap lacks a river of {entry['name']}")
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF).buffer(-200)
    shape = max(place.polygons(shapely.union_all([line.buffer(entry["reach"]) for line in lines]).intersection(window)), key=lambda p: p.area)
    lon, lat = place.to_globe(*np.array(shape.exterior.simplify(3).coords).T)
    return np.round(np.column_stack([lat, lon]), 6).tolist()


def villages(houses: np.ndarray, geography: dict) -> list[dict]:
    """A village of its own size wherever today's `houses` (their middles, in metres) crowd on the plain, away from both towns."""
    named = [np.array(place.spot(v["at"])) for v in geography["villages"]]
    towns = [np.array(place.spot(at)) for at in modern.MIDDLES]
    cells = int(2 * place.HALF / CROWD)
    side = 2 * place.HALF / cells
    count, *_ = np.histogram2d(*houses.T, bins=cells, range=[[-place.HALF, place.HALF]] * 2)
    out = []
    for cell in np.argsort(-count, axis=None, kind="stable").tolist():
        row, column = divmod(cell, cells)
        if count[row, column] < CROWDED:
            break
        within = (np.abs(houses - ((np.array([row, column]) + 0.5) * side - place.HALF)) <= side / 2).all(axis=1)
        middle = houses[within].mean(axis=0)
        if (np.abs(middle) > place.HALF * 0.95).any() or any(np.hypot(*(middle - t)) < TOWN for t in towns) or any(np.hypot(*(middle - n)) < APART for n in named):
            continue
        rng = today.dice(f"village {row} {column}")
        lat, lon = place.to_globe(*middle)[::-1]
        out.append({"name": f"Village {len(out) + 1}", "at": [float(lat), float(lon)], "radius": int(rng.integers(130, 260)), "levels": geography["village_levels"]})
        named.append(middle)
    return out


def green_banks(features: list[Feature], geography: dict) -> list[tuple]:
    """The rivers and canals with the years their banks were green."""
    return [(line, start, end) for line, start, end in canals.lines(features, geography) if line.length > 60]


STEPS = {"city": sukhothai}
