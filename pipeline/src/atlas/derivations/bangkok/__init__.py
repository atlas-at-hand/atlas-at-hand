"""The city of Bangkok, from the villages in the loop of the Chao Phraya about 1350 through the customs town, Thonburi and
Rattanakosin to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/bangkok. The river and the canals are in waters.py, the houses before ours in fabric.py, today's in modern.py,
and the orchards and palms in trees.py.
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
from atlas.derivations.bangkok import fabric, modern, trees, waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_thailand
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_thailand.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses before this year were of wood and came and went, so their ground can fall empty again, as the Chinese town
# on the east bank did in 1782. What was built later grew into today's city.
LATER = 1900
# The codes of the older cover start in 1344 and have steps of 3 years, to reach today.
OLD_YEARS = (1344, 3)
# The river lies about this high. Where a canal or the old loop was water, ground lower than `BANKS` metres is drawn at
# its height while it was.
TIDE, BANKS = 0.6, 4.0
# The names of the city through time, before its name of today.
NAMES = [{"name": "Bang Kok", "until": 1548}, {"name": "Thonburi Si Mahasamut", "until": 1767}, {"name": "Thonburi", "until": 1782},
         {"name": "Rattanakosin", "until": 1900}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with "
    "those that Google and Microsoft found with programs in satellite pictures. They take tagged heights, or the mean of their "
    "hectare as satellites measured it in 2018. Their years come from the precinct for the halls of the temples and palaces, from "
    "hand-drawn outlines of the built city in 1936 and 1958 for large buildings that satellites saw by 1975, and from the growth "
    "of the built-up ground for the rest. The houses before today's "
    "are laid out by rule: rows of houses on posts along the banks and of rafts on the river where the geography says people lived "
    "by the water, quarters between today's lanes in the walled towns, palaces and the Chinese town, rows of shophouses along today's "
    "main roads and canals with wooden houses in gardens behind them where the city grew from 1906 to 1958, villages along the nearest canal "
    "at places that keep their names, and farms in small groups along the canals until satellites see their ground built over. The "
    "river, the old loop and the canals of each time are today's outlines from OpenStreetMap, with widths and years drawn by hand. "
    "Canals narrower than 18 metres are drawn 18 metres wide so that they show. More than 5 km from the middle, outlines under 60 "
    "square metres are left out, under 110 beyond 8 km and under 160 beyond 10.5 km."
)
UNCERTAINTY = (
    "No single house before about 1950 is evidence of a house in that place, and the years and heights of most houses since then are "
    "estimates. The outlines of the city in 1936 and 1958 are drawn roughly from published maps, and the houses that grew between 1906 and "
    "1958 are laid out by rule along today's roads and canals, some of which are later than the houses. Sources date the shortcut across the river's loop to 1538 or 1542; how fast the river moved into it, and the widths "
    "of the loop and the canals in each age, are guesses. The canals east of the river whose years are not written down appear in 1800, "
    "1825, 1850 or 1875, by chance, which is an assumption. The canals filled for roads are drawn along today's roads, and when "
    "the one along Rama IV Road was filled is a guess. The walls of the towns of Thonburi "
    "and of Rama I are drawn from descriptions and can be wrong by tens of metres where they are gone. How many people lived on the "
    "banks and on rafts in each year, and where the orchards were, are guesses. Villages lie where today's place names keep their names, "
    "along the nearest canal, and their size and shape are guesses too. The ground is today's, estimated from a model of roofs and "
    "treetops, and can be wrong by a few metres. The city has sunk by up to a metre since the 1970s, which the ground does not show."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def bangkok(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BANGKOK):
        return [_bangkok(record, data_dir, data_dir / "web" / release)]


def _bangkok(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_thailand.SOURCE_ID, osm_thailand.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    waters.resolve(features, geography)
    _outlines(features, geography)
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, water.today)
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    # No houses of the towns in the grounds of the temples.
    grounds = [place.area(t["area"]) for t in geography["temples"] if t.get("style", "wat") == "wat"]
    closed = shapely.union_all([every_water.buffer(3), streets, *grounds])
    # Today's houses take minutes, and so do the houses before them, so forked copies of this process make them beside the
    # rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, taken={e["osm"] for e in entries if "osm" in e},
                  water=water, every_water=every_water, closed=closed)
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
    houses = [*standing, *landmarks.replaced(before, standing), *rafts]
    palaces = [(shape, start, end) for shape, start, end in taken if end < 1900]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.prepared.prep(place.area(geography["old"]))
    roads = today.ways(features, old_town, cKDTree(middles), starts, rail_from=1900, old_from=1890, motorways_from=1981, water=water.today.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 8000]
    planted = trees.plant(green, avenues, geography, water, _canals(features, geography), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "tide": TIDE, "tide_below": BANKS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every_water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Bangkok", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(rafts):,} rafts), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _canals(features: list, geography: dict) -> list[tuple]:
    """The canals with the years their banks were green: from when they were dug until they were filled, or until the city
    walled or built up their banks, about 1960 to 1995."""
    rng = np.random.default_rng(1837)
    return [(line, start, min(end, int(rng.integers(1960, 1995)))) for line, start, end in waters.lines(features, geography) if line.length > 60]


def _outlines(features: list, geography: dict) -> None:
    """Entries of the geography that give an `osm` id instead of an `area` take the outline of that area of OpenStreetMap."""
    polygons = {f.id: f.shape for f in features if f.shape.geom_type.endswith("Polygon")}
    for key in ("temples", "towns", "gardens", "parks", "orchards", "squares"):
        for entry in geography[key]:
            if "osm" in entry and "area" not in entry:
                if entry["osm"] not in polygons:
                    raise ValueError(f"OpenStreetMap has no area {entry['osm']} for {entry['name']}")
                shape = max(place.polygons(shapely.make_valid(polygons[entry["osm"]])), key=lambda p: p.area)
                entry["area"] = [[round(lat, 6), round(lon, 6)] for lon, lat in shape.exterior.simplify(0.00002).coords]


SHARED: dict = {}


def _before() -> list:
    """The houses before today's: the towns, the villages, the houses on the banks, the farms and the growing city of
    the 20th century."""
    geography, features, closed = SHARED["geography"], SHARED["features"], SHARED["closed"]
    near = shapely.union_all([*(place.area(e["area"]).buffer(150) for e in [*geography["towns"], *geography["banks"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 2 + 150) for v in geography["villages"])])
    older = [*fabric.towns(geography, features, closed), *fabric.villages(geography, closed, features),
             *fabric.banks(geography, SHARED["water"], closed), *fabric.farms(features, SHARED["every_water"], near, SHARED["data_dir"])]
    # The growing city of the 20th century leaves the older houses where they stand.
    grew = fabric.suburbs(geography, features, closed, shapely.union_all([line for line, _, _ in waters.lines(features, geography)]))
    taken = shapely.STRtree([b.shape for b in older])
    clash = set(taken.query([b.shape for b in grew], predicate="intersects")[0].tolist())
    return [*older, *(b for i, b in enumerate(grew) if i not in clash)]


def _today() -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"])
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["features"])


STEPS = {"city": bangkok}
