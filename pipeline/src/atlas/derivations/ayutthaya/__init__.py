"""The city of Ayutthaya, from the town on the rivers before 1351 through the capital of Siam, its fall in 1767 and its
ruins to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/ayutthaya. The rivers and canals are in waters.py, the lesser temples and their ruins in ruins.py, and today's
houses in modern.py. The houses before ours are laid out as Bangkok's are (bangkok/fabric.py), and so are the trees
(bangkok/trees.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.ayutthaya import modern, ruins, waters
from atlas.derivations.bangkok import _outlines, fabric, trees
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_thailand
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_thailand.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses before this year were of wood and came and went, so their ground can fall empty again, as most of the city did
# in 1767. What was built later grew into today's town.
LATER = 1900
# The codes of the older cover start in 1296 and have steps of 3 years, to reach today.
OLD_YEARS = (1296, 3)
# The rivers lie about this high. Where a canal or an old course was water, ground lower than `BANKS` metres is drawn at
# its height while it was.
TIDE, BANKS = 1.5, 5.0
# The old city and its suburbs reach this far from the middle, in metres. Beyond, villages gather around the temples.
TOWN = 4200
# The names of the city through time, before its name of today.
NAMES = [{"name": "Ayodhya", "until": 1351}, {"name": "Krung Si Ayutthaya", "until": 1767}, {"name": "Krung Kao", "until": 1895}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The lesser temples are the ruins that OpenStreetMap maps as buildings: each stands "
    "whole from its temple's year, or a year by rule, until 1767, a long one as a hall and a short one as a stupa twice as high as "
    "it is wide, and as a stump of brick after that; a square one wider than 20 m is a low brick platform. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's "
    "with those that Google and Microsoft found with programs in satellite pictures. They take the mean height of their hectare as "
    "satellites measured it in 2018. Their years come from the precinct for the halls of the temples, from hand-drawn outlines of the "
    "town in 1936 and 1958 for large buildings that satellites saw by 1975, and from the growth of the built-up ground for the rest. "
    "The houses before today's are laid out by rule, as in Bangkok: rows of houses on posts along the banks and of rafts on the "
    "rivers where the geography says people lived by the water, quarters between today's lanes inside the walls, in the palaces "
    "and in the foreign quarters, villages along the nearest canal at places that keep their names, and farms in small groups "
    "along the canals. The rivers and canals of each time are today's outlines from OpenStreetMap, with widths and years drawn "
    "by hand. Canals narrower than 18 metres are drawn 18 metres wide so that they show. More than 5 km from the middle, "
    "outlines under 60 square metres are left out, under 110 beyond 8 km and under 160 beyond 10.5 km."
)
UNCERTAINTY = (
    "No single house before about 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. How many people lived inside the walls, on the banks and on boats in each year is a guess; the figures that "
    "travellers and historians give for the 17th century differ by a factor of five. The lesser temples are today's ruins, so "
    "temples that left no ruin are missing, and the year each was built and its height are guesses. Before 1857 the Chao Phraya "
    "ran down today's Khlong Bang Ban, and before about 1920 the Pa Sak down Khlong Hantra; their widths then, and those of the "
    "moat east of the island, are guesses, and the turn of the Lopburi north of the city in the 1970s is not drawn. "
    "The city walls are drawn along today's banks of the island, though the east wall stood further west until about 1580, "
    "and their height is a published figure; the gates and most forts that are gone are left out. The foreign quarters lie where excavations and old maps put them, "
    "but their size and shape are guesses. The outlines of the town in 1936 and 1958 are rough. The ground is today's, "
    "estimated from a model of roofs and treetops, and can be wrong by a few metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def ayutthaya(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.AYUTTHAYA):
        return [_ayutthaya(record, data_dir, data_dir / "web" / release)]


def _ayutthaya(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_thailand.SOURCE_ID, osm_thailand.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    waters.resolve(features, geography)
    _outlines(features, geography)
    geography["villages"] += _villages(features, geography)
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, water.today)
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    # No houses of the towns in the grounds of the temples, nor on their ruins.
    grounds = [place.area(t["area"]) for t in geography["temples"] if t.get("style", "wat") == "wat"]
    closed = shapely.union_all([every_water.buffer(3), streets, *grounds, ruins.area(features).buffer(2)])
    taken_ids = {e["osm"] for e in entries if "osm" in e}
    # Today's houses take minutes, and so do the houses before them, so forked copies of this process make them beside the
    # rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, taken=taken_ids, water=water, every_water=every_water, closed=closed)
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    jobs = {"today": making.submit(_today), "before": making.submit(_before)}
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    before = landmarks.cleared(jobs["before"].result(), [*taken, *squares, *strips])
    standing = landmarks.cleared(jobs["today"].result(), [*taken, *strips])
    making.shutdown()
    SHARED.clear()
    rafts = fabric.rafts(geography, water)
    temples = landmarks.cleared(ruins.ruins(features, geography, taken_ids), taken)
    houses = [*standing, *landmarks.replaced(before, standing), *rafts, *temples]
    palaces = [(shape, start, end) for shape, start, end in taken if end < 1900]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["old"]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1896, old_from=1900, motorways_from=1990, water=water.today.buffer(-3),
                       tolerance=1.5, earliest=1900)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, water, _canals(features, geography), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "tide": TIDE, "tide_below": BANKS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Ayutthaya", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(rafts):,} rafts, {len(temples):,} of the lesser temples), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _canals(features: list, geography: dict) -> list[tuple]:
    """The canals with the years their banks were green: from when they were dug until the town walled or built up their
    banks, about 1970 to 2000."""
    rng = np.random.default_rng(1351)
    return [(line, start, min(end, int(rng.integers(1970, 2000)))) for line, start, end in waters.lines(features, geography) if line.length > 60]


def _villages(features: list, geography: dict) -> list[dict]:
    """A village around each Buddhist temple of today in the country, where Thai villages gathered around their temple,
    of its own size. Those inside `TOWN` metres of the middle lie in the city and its suburbs."""
    named = [shapely.Point(place.spot(v["at"])) for v in geography["villages"]]
    out = []
    for f in features:
        if f.tags.get("amenity") != "place_of_worship" or f.tags.get("religion") != "buddhist" or not f.shape.geom_type.endswith("Polygon"):
            continue
        middle = place.plane(f.shape).centroid
        if np.hypot(middle.x, middle.y) < TOWN or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.95 or any(middle.distance(p) < 600 for p in named):
            continue
        rng = np.random.default_rng(int(f.id[1:]) % 2**32)
        lat, lon = place.to_globe(middle.x, middle.y)
        out.append({"name": f.tags.get("name:en") or f.tags.get("name", ""), "at": [float(lat), float(lon)], "radius": int(rng.integers(120, 240)),
                    "levels": geography["village_levels"]})
        named.append(middle)
    return out


SHARED: dict = {}


def _before() -> list:
    """The houses before today's: the quarters inside the walls, the foreign quarters, the villages, the houses on the
    banks, the farms and the town of the 20th century."""
    geography, features, closed = SHARED["geography"], SHARED["features"], SHARED["closed"]
    near = shapely.union_all([*(place.area(e["area"]).buffer(150) for e in [*geography["towns"], *geography["banks"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 2 + 150) for v in geography["villages"])])
    older = [*fabric.towns(geography, features, closed), *fabric.villages(geography, closed, features),
             *fabric.banks(geography, SHARED["water"], closed), *fabric.farms(features, SHARED["every_water"], near, SHARED["data_dir"])]
    grew = fabric.suburbs(geography, features, closed, shapely.union_all([line for line, _, _ in waters.lines(features, geography)]))
    taken = shapely.STRtree([b.shape for b in older])
    clash = set(taken.query([b.shape for b in grew], predicate="intersects")[0].tolist())
    return [*older, *(b for i, b in enumerate(grew) if i not in clash)]


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["features"])


STEPS = {"city": ayutthaya}
