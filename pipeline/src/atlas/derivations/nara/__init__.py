"""The city of Nara, from the Saki tombs about 400 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the waters and the quarters through time are written by hand in
content/nara. The plan of Heijō-kyō is in grid.py, its wards and streets in fabric.py, and today's buildings in
modern.py. The towns of the Middle Ages and the Edo period, the villages and the waters use Kyoto's rules.
"""

from __future__ import annotations

import dataclasses

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from PIL import Image
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.kyoto import fabric as kyoto_fabric
from atlas.derivations.kyoto import noise as kyoto_noise
from atlas.derivations.kyoto import waters
from atlas.derivations.nara import fabric, grid, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_kansai
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_kansai.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year belong to the towns that could fall empty again, as the capital did. What was built later
# grew into today's city: the Edo period's Nara and Kōriyama begin in this year (content/nara/geography.yaml).
LATER = 1580
# Temples inside the Edo towns keep houses off their ground from this year (_temples).
TEMPLES = 1600
# The fringe of an Edo town: how deep it reaches in, and how far beyond its drawn edge it begins, in metres (_ragged).
FRINGE = (170.0, 40.0)
# From how far behind the nearest lane lots of the Edo towns become gardens, to how far all but a few are (_ragged).
BEHIND = (22.0, 45.0)
# The codes of the older cover start in 390 and have steps of 7 years.
OLD_YEARS = (390, 7)
# Today's streets through the old town were widened and paved from this year. Before it they are of earth.
PAVED = 1925
NAMES = [{"name": "Yamato", "until": 709}, {"name": "Heijō-kyō", "until": 784}]
# The railways, by the words in their names, and the year each line reached Nara.
RAILWAYS = (("奈良線", 1914), ("京都線", 1928), ("橿原線", 1921), ("けいはんな", 2006), ("天理線", 1915), ("生駒線", 1927), ("田原本線", 1918),
            ("関西本線", 1890), ("大和路", 1890), ("桜井線", 1898), ("万葉まほろば", 1898), ("片町線", 1898), ("学研都市", 1898))
RAILWAY = 1890
# Tombs stand on ground made level with the country around them, which is the lowest so many hundredths of a ring this
# far beyond their foot, in metres.
KOFUN_RING, KOFUN_LOW = 90.0, 20

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The plan of Heijō-kyō has its avenues 532.5 m apart, as published, and is placed on "
    "the rebuilt Suzakumon and turned as the axis runs to the rebuilt Daigokuden; today's streets that keep its lines fit it to within "
    "about 20 m. Today's buildings are OpenStreetMap's, with the mean height of their hectare from satellites. Their years come from "
    "the precinct for the halls of temples and shrines, from hand-drawn outlines of the growing city before 1975, and from the growth "
    "of the built-up ground since. Earlier houses are laid out by rule: in Heijō-kyō a noble family's mansion on a whole block or the "
    "houses of commoners along its streets, in the Middle Ages and after the houses of Nara and Kōriyama between today's lanes, and "
    "farmhouses in villages where today's place names keep old names, as many in each century as a quarter is thought to have had. A "
    "street of the plan shows while houses stand beside it. The rice fields lie in squares of strips on the lines of the old plan. "
    "The keyhole tombs are drawn from their published lengths and heights, faced with stones when new and wooded later. "
    "Beyond 3.5 km from the middle, small outlines are left out."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years of most houses since then are "
    "estimates. The plan of Heijō-kyō is placed to within a few tens of metres; the widths of its lesser streets are rounded. How "
    "full each ward and town was, which blocks held mansions, and how fast the capital emptied after 784 are guesses. Nara lost "
    "a third of its people between 1700 and 1857; which lots fell empty is a guess. The edges of the Edo towns are ragged by rule, "
    "and the trees in the yards of old houses are placed by rule. The palace's "
    "halls stand where digs and the rebuilt halls put them, but the look of those that are not rebuilt is a reconstruction. "
    "Kuni-kyō is drawn from its hall and a guessed town. The rivers keep today's beds, though the Saho and the Akishino were moved "
    "for the capital and later. The fields' squares follow the old plan everywhere, though outside the capital the fields of the "
    "basin lay in squares of about 109 m on lines of their own. Villages lie where today's place names keep their names, and their "
    "number, size and shape are guesses. The ground is today's, estimated from a model of roofs, and can be wrong by several metres; "
    "it is made level around each tomb. The woods of the hills are today's at every date, but those of the town, Nara Park and the "
    "precincts grow in 1890. When each small pond for the fields was dug is not known; here they all come in 1300."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def nara(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.NARA):
        return [_nara(record, data_dir, data_dir / "web" / release)]


def _nara(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_kansai.SOURCE_ID, osm_kansai.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = waters.waters(features, _plan_ponds(features, geography), inland)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    heights = ground.levelled(heights, _tombs(entries, heights), margin=40)
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    old_water = shapely.union_all([shape for until, shape in water.ages if until < 1950])
    closed = shapely.union_all([old_water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    cuts = [*kyoto_fabric.cleared_ways(features, rail=RAILWAY), (shapely.union_all([s for s, _ in green]), 1950)]
    geography = {**geography, "gardens": [*geography["gardens"], *_groves(geography, features), *_temples(geography, features)]}
    # Today's houses, those of Heijō-kyō and those of the towns take minutes, so forked copies of this process make them
    # beside the rest, the towns one quarter each.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, closed=closed, cuts=cuts, taken={e["osm"] for e in entries if "osm" in e})
    names = [entry["name"] for entry in geography["towns"]]
    making = ProcessPoolExecutor(2 + TODAY + len(names), mp_context=multiprocessing.get_context("fork"))
    made_today = [making.submit(_today, part) for part in range(TODAY)]
    made_heijo, made_wards = making.submit(_heijo), making.submit(_wards)
    made_towns = [making.submit(_towns, name) for name in names]
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, entry in zip(squares, geography["squares"], strict=True) if entry.get("paved", True)]
    precincts = fabric.precincts(geography)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    # Farmhouses stand in their gardens and fields, not on trodden ground.
    farms = [dataclasses.replace(b, paved=False) for b in kyoto_fabric.villages(geography, closed, features)]
    later = [*farms, *_ragged([b for made in made_towns for b in made.result()], geography, features)]
    near = shapely.union_all([*(place.area(e["area"]).buffer(200) for e in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"]),
                              grid.outline().buffer(300)])
    standing = landmarks.cleared([b for made in made_today for b in made.result()], [*taken, *strips])
    early = [*made_heijo.result(), *made_wards.result()]
    before = [*landmarks.replaced(early, later), *later, *kyoto_fabric.country(every_water, near)]
    making.shutdown()
    SHARED.clear()
    before = landmarks.cleared(before, [*taken, *squares, *precincts, *strips])
    before = kyoto_fabric.settled(before, standing, np.random.default_rng(1945))
    houses = [*standing, *landmarks.replaced(before, standing)]
    # A palace leaves bare ground behind, not grass, until the fields take it.
    palaces = [(shape, start, end) for shape, start, end in taken if start < LATER and end < 1500]
    ground.write_cover(folder / "cover.webp", houses, [*paved, *palaces], later=LATER, old_years=OLD_YEARS, gaps=5)
    _green_yards(folder / "cover.webp", houses, geography)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = place.area(geography["later"][0]["areas"][0])
    roads = _ways(features, old_town, cKDTree(middles), starts, water.today.buffer(-3))
    earthen = [{**r, "from": fabric.STREETS_UNTIL, "to": PAVED, "width": 6, "surface": "earth"} for r in roads if r["from"] == PAVED and r["surface"] != "rail"]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    open_ = shapely.union_all([place.area(s["area"]) for s in geography["squares"] if not s.get("trees", True)])
    wooded = [(shape.difference(open_), dense) for shape, dense in green]
    planted = trees.plant([(shape, dense) for shape, dense in wooded if not shape.is_empty], avenues, geography, every_water, houses + city.taken_land(taken), grid.outline())
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*fabric.streets(geography, houses), *city.streets(geography["streets"], every_water), *earthen, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Nara", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _plan_ponds(features: list, geography: dict) -> dict:
    """Ponds and reservoirs that are not named: inside Heijō-kyō as made in the year `in_plan`, as the capital's houses
    and streets lay where they are, and the smaller ones outside it in the year `ponds`, as most were dug for the fields."""
    named = {i for entry in geography["waters"]["made"] for i in entry["osm"]}
    plan = shapely.prepared.prep(grid.outline())
    found = []
    for f in features:
        kind = f.tags.get("water")
        if f.tags.get("natural") != "water" or f.id in named or not f.shape.geom_type.endswith("Polygon"):
            continue
        if plan.contains(place.plane(f.shape).representative_point()):
            if kind in (None, "pond", "reservoir", "basin", "lake"):
                found.append({"osm": [f.id], "from": geography["waters"]["in_plan"]})
        elif kind in ("pond", "reservoir", "basin"):
            found.append({"osm": [f.id], "from": geography["waters"]["ponds"]})
    return {**geography, "waters": {**geography["waters"], "made": [*geography["waters"]["made"], *found]}}


def _tombs(entries: list[dict], heights: ground.Ground) -> list[tuple]:
    """The ground under each keyhole tomb, made level with the country around it, as the model of the surface holds the
    mounds themselves, smoothed out, and the solids draw them."""
    out = []
    for entry in entries:
        shape = entry["shape"]
        if shape["kind"] != "kofun":
            continue
        x, y = place.spot(entry["at"])
        foot = landmarks.footprint(shape, "whole", x, y, float(entry["turn"]), None).buffer(shape.get("moat", 0) + 8)
        ring = np.array(foot.buffer(KOFUN_RING).exterior.segmentize(10).coords)
        out.append((foot, float(np.percentile(heights.at(ring[:, 0], ring[:, 1]), KOFUN_LOW))))
    return out


def _ways(features: list, old_town, built: cKDTree, starts: np.ndarray, water) -> list[dict]:
    """Today's roads, and each railway from the year its line reached Nara."""
    rails = [f for f in features if f.tags.get("railway") == "rail"]
    roads = [f for f in features if f.tags.get("railway") != "rail"]
    out = today.ways(roads, old_town, built, starts, rail_from=RAILWAY, old_from=PAVED, motorways_from=1970, water=water, tolerance=1.5)
    groups: dict[int, list] = {}
    for f in rails:
        name = f.tags.get("name", "")
        groups.setdefault(next((year for word, year in RAILWAYS if word in name), RAILWAY), []).append(f)
    for year, group in groups.items():
        out += today.ways(group, old_town, built, starts, rail_from=year, old_from=PAVED, motorways_from=1970, water=water, tolerance=1.5)
    return out


def _green_yards(path: Path, houses: list, geography: dict) -> None:
    """Takes the old cover off the blocks of the plan where no house of before LATER ever stood near, so that they show
    as gardens and fields rather than as trodden ground between the houses."""
    yards = ground.mask(fabric.yards(geography))
    built = ground.mask([b.shape.buffer(6) for b in houses if b.start < LATER], touched=True)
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


def _temples(geography: dict, features: list) -> list[dict]:
    """The grounds of the lesser temples and shrines inside the towns of the Edo period, as gardens from TEMPLES on:
    the towns kept them free of houses, with trees among their halls."""
    towns = shapely.prepared.prep(shapely.union_all([place.area(e["area"]) for e in geography["towns"] if e["style"] != "itaya"]))
    halls = {hall["osm"] for hall in geography["halls"]}
    out = []
    for f in features:
        if f.tags.get("amenity") != "place_of_worship" or f.id in halls or not f.shape.geom_type.endswith("Polygon"):
            continue
        shape = place.plane(f.shape)
        if 300 < shape.area < 30_000 and towns.contains(shape.representative_point()):
            part = max(shapely.get_parts(shapely.make_valid(f.shape)), key=lambda p: p.area)
            area = [[lat, lon] for lon, lat in part.exterior.coords[:-1]]
            out.append({"name": f.tags.get("name", f.id), "spread": 160, "from": TEMPLES, "to": "now", "area": area})
    return out


def _ragged(houses: list, geography: dict, features: list) -> list:
    """Houses of the Edo period's towns near their drawn edge stand only where a smooth random field allows, so that a town
    ends in a ragged fringe of houses and gardens rather than on a line. Those along the roads out of a town stay. Deep
    inside a block, away from the lanes, most lots are gardens and plots of vegetables behind the houses on the street."""
    edge = shapely.union_all([place.area(e["area"]) for e in geography["towns"] if e["style"] != "itaya"])
    late = [b for b in houses if b.kind in ("machiya", "yashiki")]
    if not late:
        return houses
    middles = shapely.points(np.array([b.shape.centroid.coords[0] for b in late]))
    away = shapely.distance(edge.boundary, middles) * np.where(shapely.contains(edge, middles), 1, -1)
    x, y = shapely.get_coordinates(middles).T
    keep = (away < -FRINGE[1]) | ((away + FRINGE[1]) / FRINGE[0] + 0.9 * (kyoto_noise.share(x, y, 180, 1631) - 0.5) > 0.2)
    near = shapely.prepared.prep(edge.buffer(200))
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in kyoto_fabric.LANES | kyoto_fabric.WIDE]
    lanes = shapely.union_all([line for line in lines if near.intersects(line)])
    behind = shapely.distance(lanes, middles)
    rng = np.random.default_rng(1700)
    keep &= rng.random(len(late)) > np.interp(behind, BEHIND, (0.0, 0.85))
    dropped = {id(b) for b, kept in zip(late, keep, strict=True) if not kept}
    return [b for b in houses if id(b) not in dropped]


SHARED: dict = {}
# Today's buildings are made in so many parts side by side.
TODAY = 12


def _today(part: int) -> list:
    rows = modern.outlines(SHARED["features"], SHARED["taken"], part, TODAY)
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["features"], seed=1950 + part)


def _towns(name: str) -> list:
    """The houses of the town `name`. The towns of the Middle Ages, under boards, and those after them lie on the same
    ground, so each is laid out among those of its own age only: where two of them meet, the first in the list holds it."""
    geography = SHARED["geography"]
    medieval = next(entry for entry in geography["towns"] if entry["name"] == name)["style"] == "itaya"
    same = [entry for entry in geography["towns"] if (entry["style"] == "itaya") == medieval]
    return kyoto_fabric.towns({**geography, "towns": same}, SHARED["features"], SHARED["closed"], SHARED["cuts"], name)


def _heijo() -> list:
    return fabric.heijo(SHARED["geography"], SHARED["closed"])


def _wards() -> list:
    return fabric.kuni(SHARED["geography"], SHARED["closed"])


STEPS = {"city": nara}
