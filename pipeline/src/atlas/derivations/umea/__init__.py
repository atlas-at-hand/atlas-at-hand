"""The town of Umeå, from the shore of the Bronze Age to today, for the map close up (atlas/derivations/city).

The land rises out of the sea, so the water of each age comes from today's ground and the shore displacement
(waters.py). The landmarks' dates and sizes, the edge of the town through time, the fires and the villages are written
by hand in content/umea. Today's houses come from OpenStreetMap with their years from the map, from rules or from
satellites (modern.py), the houses before them stand along today's streets, and the farms of the villages along
today's country roads (fabric.py). The rest is Stockholm's and St Petersburg's.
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
from atlas.derivations.city import fields as farmed
from atlas.derivations.city import trees as shared_trees
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.moscow import _walls
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg import bridges, trees
from atlas.derivations.st_petersburg import waters as petersburg_waters
from atlas.derivations.st_petersburg.modern import outlines
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.umea import fabric, modern, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_sweden
from atlas.sources import SourceRecord, get_source

NAMES = [{"name": "The mouth of the Ume river", "until": 1300}]
INPUTS = (osm_sweden.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and some their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since 1975, or from rules for its "
    "floors, its use and its part of the town. Houses before today's stand along today's streets from the year that the town reached a place, "
    "which is drawn by hand for several dates with an edge made ragged by chance, with sheds, gardens and trees in the yards. They are of timber, "
    "bare logs at first, then painted red or ochre, and after the fire of 1888 in light colours. Fires end some of them. The farms of the villages "
    "stand in groups along today's country roads, more of them near each village's middle. "
    "The land rises out of the sea: before each year the sea stood higher against today's ground, by the shore displacement that geologists "
    "give for the coast at Umeå: about 32 metres in 1000 BCE, 10 metres around 1000, 4 metres in 1600 and 8 millimetres a year since, "
    "after SMHI and the shore displacement model of SGU. The sea reaches every place lower than that which it can reach from today's sea."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas of the fires. "
    "Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. "
    "Streets that are gone are missing, and the sheds and gardens behind the houses are made up. "
    "The farms of the villages are placed along today's roads near the places that old maps and names give, and their number in each year is an estimate. "
    "The old shores come from a model of the ground with the houses and trees taken out, which can be wrong by metres, and from a shore displacement "
    "that is known to perhaps a metre; on the flat land by the river mouth a metre moves the shore by hundreds of metres. "
    "The ground is today's, estimated from a model of roofs and treetops."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


# The forest of the valley outside the fields, the villages and the town, from the first fields until today's woods
# take over in the map (st_petersburg/trees.py plants those from 1890).
COUNTRY_WOODS = (1230, 1890)


def _country_woods(geography: dict, today_fields: list) -> shapely.Geometry:
    """The valley's forest less every field of any age, the villages' houses and the town before 1890, with a margin."""
    valley = next(place.area(f["area"]) for f in geography["forests"] if f["name"].startswith("The forests of the valley"))
    farmland = shapely.union_all([shape for shape, *_ in farmed.spans(geography, today_fields)])
    villages = shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"]) for v in geography["villages"]])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if g["year"] <= 1870 for a in g["areas"]])
    return valley.difference(shapely.union_all([farmland.buffer(30), villages, town.buffer(250)]))


def umea(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.UMEA):
        return [_umea(record, data_dir, data_dir / "web" / release)]


def _umea(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_sweden.SOURCE_ID, osm_sweden.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lakes, green, fields = city.land(features)
    sea = shores.sea(features, lakes, surface)
    water = petersburg_waters.today(features, lakes, sea).simplify(1.0)
    bare = terrain.bare(surface, water)
    ages = waters.waters(geography, features, water, waters.Rising(bare, surface, water, sea))
    dry = Dry(ages)
    closed = water.buffer(4)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    # Today's houses and the houses before them take a minute each, so forked copies of this process make them beside
    # the rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed, open_=open_,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(3, mp_context=multiprocessing.get_context("fork"))
    made_today, made_lined, made_farms = making.submit(_today), making.submit(_lined), making.submit(_farms)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    # The villages' fields of each age, from today's farmland around them (city/fields.py).
    farmland = farmed.write(folder, geography, fields)

    heights = level(surface, bare, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water)
    lines += bridges.lines(geography, features, heights, water, ages)
    for line in lines:
        # Gamla bron's steel truss of 1895 has no shape of its own; its deck is drawn plain rather than as stone arches.
        if line.get("name") == "w26151087":
            line["surface"] = "concrete"

    standing = landmarks.cleared(made_today.result(), [*taken, *squares])
    cut = new_streets(geography["opened"], features)
    old_houses, yards = made_lined.result()
    farms = made_farms.result()
    making.shutdown()
    SHARED.clear()
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares])
    farms = landmarks.replaced(landmarks.cleared(farms, [*taken, *squares]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *farms]
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    # A street takes its year from the houses along it, those before today's too.
    along = [*standing, *old_houses]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    nowhere = shapely.prepared.prep(shapely.Polygon())
    near = cKDTree(middles)
    circles = [f for f in features if f.tags.get("junction") in ("roundabout", "circular")]
    plain = [f for f in features if f.tags.get("junction") not in ("roundabout", "circular")]
    roads = today.ways(plain, nowhere, near, starts, rail_from=1896, old_from=1622, motorways_from=1970,
                       water=water.buffer(-3), tolerance=2.0, earliest=1622)
    # Roundabouts came to Swedish towns long after the war.
    roads += today.ways(circles, nowhere, near, starts, rail_from=1896, old_from=ROUNDABOUTS, motorways_from=1970,
                        water=water.buffer(-3), tolerance=2.0, earliest=ROUNDABOUTS)
    for road in roads:
        # A road on land that was under the sea came after the land.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if won := dry.since(middle):
            road["from"] = max(road["from"], won + 2)
    roads = [piece for road in roads for piece in _surfaced(road)]
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    # Birches line the esplanades of 1879, planted in 1883, every street of the plan of 1889 inside the burned town, and the
    # wider streets of the town.
    plan = shapely.prepared.prep(place.area(geography["eras"][0]["area"]))
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 5) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 4000]
    avenues += [(line, year + 2) for year, _, line in cut]
    avenues += [(place.plane(f.shape), ESPLANADES) for f in features if f.tags.get("name") in ("Västra Esplanaden", "Östra Esplanaden")
                and f.shape.geom_type == "LineString" and f.tags.get("highway")]
    avenues += [(line, PLAN) for f in features if f.tags.get("highway") in GRID and f.shape.geom_type == "LineString"
                for line in [place.plane(f.shape)] if plan.contains(line.centroid)]
    # Spruce, Scots pine and birch, and the forests as closed woods (city/trees.py).
    woods = shared_trees.Woods()
    country = shared_trees.Planting(water, houses + city.taken_land(taken), seed=1230)
    woods.close(country, _country_woods(geography, fields), shared_trees.NORDIC, *COUNTRY_WOODS)
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards, dry, shared_trees.NORDIC, woods)
    tiles = write(folder / "tiles", houses, planted, heights, woods.stands())

    parts = {
        "names": NAMES, "sea": True, "shores": earlier.result(), "fields": farmland,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Umeå", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(farms):,} on farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 3
# Streets were of earth until the 1890s, then of stone, and asphalt came after the war.
PAVED, ASPHALT = 1890, 1945
ROUNDABOUTS = 1975
# The esplanades' birches, and the birches along all the streets that the plan of 1889 required.
ESPLANADES, PLAN = 1885, 1892
GRID = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "pedestrian"}


def _surfaced(road: dict) -> list[dict]:
    """A road of today in pieces by its surface through time: earth, stone, then asphalt. Railways stay as they are."""
    if road["surface"] != "asphalt":
        return [road]
    bounds = [road["from"], *(y for y in (PAVED, ASPHALT) if road["from"] < y < road["to"]), road["to"]]
    kinds = {0: "earth", 1: "stone", 2: "asphalt"}
    return [{**road, "from": a, "to": b, "surface": kinds[sum(a >= y for y in (PAVED, ASPHALT))]} for a, b in zip(bounds, bounds[1:], strict=False)]

SHARED: dict = {}


def _today() -> list:
    rows = outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


def _farms() -> list:
    return fabric.villages(SHARED["geography"]["villages"], SHARED["features"], SHARED["closed"], SHARED["dry"])


STEPS = {"city": umea}
