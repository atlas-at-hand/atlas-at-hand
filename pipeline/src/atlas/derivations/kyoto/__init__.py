"""The city of Kyoto, from the valley of the Hata in 603 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/kyoto. The plan of Heian-kyō is in grid.py, the ponds and canals in waters.py, the houses before ours in
fabric.py, and today's in modern.py.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from PIL import Image
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.kyoto import fabric, modern, trees, waters
from atlas.importers import (
    copernicus_dem,
    ghsl_built,
    ghsl_height,
    osm_kansai,
    plateau_kyoto,
)
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_kansai.SOURCE_ID, plateau_kyoto.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the cities before Hideyoshi's, whose ground could fall empty again, as the
# western capital did. What was built later grew into today's city. Hideyoshi's towns begin in this year
# (content/kyoto/geography.yaml), so that none of their houses counts as older.
LATER = 1584
# The codes of the older cover start in 600 and have steps of 6 years.
OLD_YEARS = (600, 6)
# Today's streets through the old city were widened and paved for the trams from this year. Before it they are of earth.
PAVED = 1912
NAMES = [{"name": "Kadono", "until": 783}, {"name": "Nagaoka-kyō", "until": 793}, {"name": "Heian-kyō", "until": 1100}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The plan of Heian-kyō is the one the Engishiki of 927 gives, placed on today's streets "
    "of the eastern half, which follow it to within 25 m. Today's buildings in the city of Kyoto are PLATEAU's, with heights measured "
    "from the air; outside it they are OpenStreetMap's, with the mean height of their hectare from satellites. Their years come from "
    "the precinct for the halls of temples, shrines and palaces, from hand-drawn outlines of the growing city before 1975, and from "
    "the growth of the built-up ground since. A low house of wood in the old city stands since before 1945 in about one case of three. "
    "Earlier houses are laid out by rule: in Heian-kyō a court family's mansion on a whole block or the houses of commoners along "
    "its streets, in the Middle Ages houses on the fronts of the old blocks and, beyond the old plan, along today's streets, and after "
    "Hideyoshi the houses of the towns between today's lanes, as many in each century as a quarter is thought to have had. A town "
    "fills from its busy streets out, in patches, and thins out at its edge and along the roads out of it. A street of the old plan "
    "shows while houses stand beside it, and a few roads across the empty west stay as paths. The precincts of the great temples "
    "hold trees and no houses from their founding. Burned houses stand again on their lots, about half of them a year after the "
    "fire. The woods of the hills are today's, at every date. "
    "Beyond 4 km from the middle, small outlines are left out."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years of most houses since then are "
    "estimates. The streets of Heian-kyō in the east are known to a few tens of metres; in the west, where today's streets do not "
    "follow them, the plan is mirrored from the east. Where the palace's halls stood is known from digs and old plans, their look "
    "is a reconstruction. How full each ward and town was, where its gardens and fields lay, how far it reached along the roads, "
    "and which blocks held mansions, is a guess, and so is how wooded each precinct was. The Odoi follows what "
    "stands of it and general maps, and can be off by 100 to 200 m. The Ogura pond is drawn from its size and the villages around "
    "it, and the rivers keep today's beds, though the Kamo and the Uji have moved and Hideyoshi turned the Uji away from the pond. "
    "Villages lie where today's place names keep their names, and their number, size and shape are guesses. The ground is today's, "
    "estimated from a model of roofs, and can be wrong by several metres. The woods of the hills are today's at every date, though for "
    "centuries many hills near the city were cut for wood and were thinner, with more pine."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings of the city of Kyoto from PLATEAU, Ministry of Land, Infrastructure, Transport "
    "and Tourism, and the City of Kyoto (PDL 1.0), through Flateau by Pacific Spatial Solutions (CC BY 4.0), edited; heights produced "
    "using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def kyoto(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.KYOTO):
        return [_kyoto(record, data_dir, data_dir / "web" / release)]


def _kyoto(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_kansai.SOURCE_ID, osm_kansai.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, geography, inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    # No house ever stood in the old ponds and moats. Reservoirs made since take the houses of their place below.
    old_water = shapely.union_all([shape for until, shape in water.ages if until < 1950])
    closed = shapely.union_all([old_water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    cuts = [*fabric.cleared_ways(features, rail=1877), (shapely.union_all([s for s, _ in green]), 1950)]
    geography = {**geography, "gardens": [*geography["gardens"], *_groves(geography, features)]}
    # Today's houses, those of Heian-kyō and those of the towns take minutes, so forked copies of this process make them
    # beside the rest, the towns one quarter each. They fork before any thread starts, and read what they need from SHARED
    # rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed=closed, cuts=cuts, taken={e["osm"] for e in entries if "osm" in e})
    names = [entry["name"] for entry in geography["towns"]]
    making = ProcessPoolExecutor(2 + TODAY + len(names), mp_context=multiprocessing.get_context("fork"))
    made_today = [making.submit(_today, part) for part in range(TODAY)]
    made_heian, made_medieval = making.submit(_heian), making.submit(_medieval)
    made_towns = [making.submit(_towns, name) for name in names]
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    # The precincts on the old plan hold no houses, and their ground stays grass around the halls.
    precincts = fabric.precincts(geography)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    later = [*fabric.villages(geography, closed, features), *(b for made in made_towns for b in made.result())]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in [*geography["medieval"], *geography["towns"]]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"]),
                              shapely.box(-2000, -2400, 1700, 3000)])
    standing = landmarks.cleared([b for made in made_today for b in made.result()], [*taken, *strips])
    early = [*made_heian.result(), *made_medieval.result()]
    before = [*landmarks.replaced(early, later), *later, *fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *precincts, *strips])
    before = fabric.settled(before, standing, np.random.default_rng(1945))
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves bare ground behind, not grass.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    # The gardens and fields among the houses of the towns are left unpaved down to about 90 m across.
    ground.write_cover(folder / "cover.webp", houses, [*squares, *palaces], later=LATER, old_years=OLD_YEARS, gaps=7)
    _green_yards(folder / "cover.webp", houses, geography, features)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = place.area(geography["later"][0]["areas"][0])
    roads = today.ways(features, shapely.prepared.prep(old_town), cKDTree(middles), starts, rail_from=1877, old_from=PAVED, motorways_from=1963,
                       water=water.today.buffer(-3), tolerance=1.5)
    # Before they were paved, the streets of the old city were of earth and narrower.
    earthen = [{**r, "from": fabric.STREETS_UNTIL, "to": PAVED, "width": 6, "surface": "earth"} for r in roads if r["from"] == PAVED and r["surface"] != "rail"]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 8000]
    planted = trees.plant(green, avenues, geography, every_water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*fabric.streets(geography, features, houses), *city.streets(geography["streets"], every_water), *earthen, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Kyoto", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _green_yards(path: Path, houses: list, geography: dict, features: list) -> None:
    """Takes the old cover off the middles of the blocks of the old plan and of the medieval towns, where no house of before LATER ever stood, so that
    they show as gardens and fields rather than as trodden ground between the houses on the fronts."""
    yards = ground.mask(fabric.yards(geography, features))
    built = ground.mask([b.shape.buffer(4) for b in houses if b.start < LATER], touched=True)
    pixels = np.array(Image.open(path))
    pixels[yards & ~built, :2] = 0
    Image.fromarray(pixels).save(path, lossless=True, quality=100, method=4, exact=True)


def _groves(geography: dict, features: list) -> list[dict]:
    """The precincts of the temples and shrines with their trees, as gardens from the year each was founded."""
    shapes = {f.id: f.shape for f in features if f.shape.geom_type.endswith("Polygon")}
    out = []
    for hall in geography["halls"]:
        if "trees" not in hall:
            continue
        since, spread = hall["trees"]
        if "area" in hall:
            area = hall["area"]
        else:
            shape = max(shapely.get_parts(shapely.make_valid(shapes[hall["osm"]])), key=lambda part: part.area)
            area = [[lat, lon] for lon, lat in shape.exterior.coords[:-1]]
        out.append({"name": hall["name"], "spread": spread, "from": since, "to": "now", "area": area})
    return out


SHARED: dict = {}
# Today's buildings are made in so many parts side by side.
TODAY = 8


def _today(part: int) -> list:
    rows = modern.outlines(SHARED["data_dir"], SHARED["features"], SHARED["taken"], part, TODAY)
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["features"], seed=1950 + part)


def _towns(name: str) -> list:
    return fabric.towns(SHARED["geography"], SHARED["features"], SHARED["closed"], SHARED["cuts"], name)


def _heian() -> list:
    return fabric.heian(SHARED["geography"], SHARED["closed"])


def _medieval() -> list:
    return fabric.medieval(SHARED["geography"], SHARED["closed"], SHARED["features"])


STEPS = {"city": kyoto}
