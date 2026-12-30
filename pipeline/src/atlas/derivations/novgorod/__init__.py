"""The town of Novgorod, from the first farms by Lake Ilmen to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the streets of the plan of 1756, the ramparts, fires, waters and villages are written by
hand in content/novgorod. Today's houses come from OpenStreetMap with their years from the map, from rules or from
satellites (modern.py). The houses before them are the fenced homesteads of the old town until the regular plan of
1778, and then stand along today's streets (fabric.py). The rest is Umeå's, Moscow's and St Petersburg's.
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
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city import trees as shared_trees
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.moscow import _walls, churches
from atlas.derivations.moscow.modern import outlines
from atlas.derivations.moscow.waters import level
from atlas.derivations.novgorod import fabric, modern
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.st_petersburg import bridges, trees
from atlas.derivations.st_petersburg import waters as petersburg_waters
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.umea import fabric as umea
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_st_petersburg
from atlas.sources import SourceRecord, get_source

NAMES = [{"name": "The head of the Volkhov", "until": 859}]
INPUTS = (osm_st_petersburg.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Until 1785 the streets are those of a plan of 1756, laid on today's map through churches "
    "and towers that still stand, and the ground between them is cut into fenced homesteads of the size that the digs found, 1,200 to 2,000 "
    "square metres in the oldest ends and less elsewhere, each with a dwelling and sheds of logs. How far they reached in each year and which "
    "share of them was lived on follow the figures for the town's people. The great fires of the chronicles end houses in their areas. From 1785 on, houses of "
    "logs and plaster stand along today's streets, which are those of the plan of 1778. Today's buildings have their outlines, and some their floors and "
    "years, from OpenStreetMap. Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since "
    "1975, or from rules for its floors, its use and its part of the town. The farms of the villages stand along today's country roads."
)
UNCERTAINTY = (
    "A homestead or house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates. Most of the "
    "digs cover small parts of the town, and that the streets of 1756 ran the same way in the Middle Ages is known only where they were dug. "
    "Log houses were built anew about every generation, and are drawn as standing longer. The lesser churches of the plan of 1756 have their place from it, "
    "and an estimated size, look and year. Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by "
    "decades. The farms of the villages are placed along today's roads near today's villages, and their number in each year is an estimate. "
    "The lines of the forests, fields and flood meadows are drawn by hand. The Volkhov and Lake Ilmen lie as today in every age, without the canals dug later, though the lake "
    "rises and falls by metres from spring to autumn and its level was lower in the first centuries of the town. The ground is today's, estimated from a model of "
    "roofs and treetops, though in the old town it has risen by up to 9 metres since the 10th century."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)

# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 3
# The streets were of split logs, drawn as earth, until the 19th century, then of cobbles, and asphalt came after the war.
PAVED, ASPHALT = 1830, 1948
REGULAR = 1785
RAILWAY = 1871
# The forests stood closed until today's woods take over in the map (st_petersburg/trees.py plants those from 1890).
FORESTS_UNTIL = 1890
# The woods on the ground of the later town and its fields were cleared in the decades around this year.
CLEARED = 930


def novgorod(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.NOVGOROD):
        return [_novgorod(record, data_dir, data_dir / "web" / release)]


def _novgorod(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_st_petersburg.SOURCE_ID, osm_st_petersburg.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lakes, green, fields = city.land(features)
    sea = shores.sea(features, lakes, surface)
    water = petersburg_waters.today(features, lakes, sea).simplify(1.0)
    bare = terrain.bare(surface, water)
    ages = petersburg_waters.waters(geography, features, water, lakes)
    dry = Dry(ages)
    closed = shapely.union_all([water, *(shape for _, shape in ages.ages)]).buffer(3)
    detinets = shapely.union_all([line.buffer(9) for w in geography["walls"] if "outline" in w for line in w["lines"]])
    ramparts = shapely.union_all([place.line(p).buffer(w["width"] / 2 + 5) for w in geography["walls"] if w["name"].startswith("The rampart") for p in w["parts"]])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    # The houses take a minute or two, so forked copies of this process make them beside the rest. They fork before any
    # thread starts, and read what they need from SHARED rather than having it sent.
    rows = outlines(features, {e["osm"] for e in entries if "osm" in e})
    SHARED.update(data_dir=data_dir, features=features, geography=geography, dry=dry, closed=closed, open_=open_, rows=rows,
                  built_on=shapely.union_all([closed, detinets, ramparts]))
    making = ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork"))
    made_today, made_old, made_lined, made_farms = (making.submit(f) for f in (_today, _old, _lined, _farms))
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    farmland = farmed.write(folder, geography, fields)

    heights = level(surface, bare, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water)
    for line in lines:
        _outward(line)
    lines += bridges.lines(geography, features, heights, water, ages)

    old_ground = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = churches.minor(rows, heights, old_ground, sites)
    lost, lost_land = _lost_churches(geography["lost_churches"], heights)
    taken += small_land + lost_land
    fort = next(w for w in geography["walls"] if "Gorodishche" in w["name"])
    taken.append((place.line(fort["points"]).buffer(4), place.year(fort["from"]), place.year(fort["to"])))

    standing = [b for b, name in made_today.result() if name not in drawn]
    standing = landmarks.cleared(standing, [*taken, *squares])
    cut = new_streets(geography["opened"], features)
    lined, yards = made_lined.result()
    old = made_old.result()
    farms = made_farms.result()
    making.shutdown()
    SHARED.clear()
    lined = until(lined, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    lined = landmarks.cleared(lined, [*taken, *squares])
    old = landmarks.replaced(landmarks.cleared(old, [*taken, *squares]), lined)
    farms = landmarks.replaced(landmarks.cleared(farms, [*taken, *squares]), [*lined, *standing])
    houses = [*standing, *lined, *old, *farms]
    ground.write_cover(folder / "cover.webp", houses, squares, gaps=GAPS)

    # A street of the regular plan takes its year from the houses along it, those before today's too.
    along = [*standing, *lined]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    opened = {entry["street"] for entry in geography["opened"]}
    roads = today.ways([f for f in features if f.tags.get("name") not in opened], shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts,
                       rail_from=RAILWAY, old_from=REGULAR, motorways_from=1975, water=water.buffer(-3), tolerance=2.0, earliest=REGULAR)
    roads = [piece for road in roads for piece in _surfaced(road)]
    new = [piece for year, width, line in cut for part in shapely.get_parts(line) if part.length > 20
           for piece in _surfaced({"from": year, "to": place.NOW, "width": round(width * 0.6, 1), "surface": "asphalt", "points": np.round(np.array(part.coords), 1).tolist()})]
    # Limes and birches line the wider streets of the regular town from the 19th century on.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1850) + 5) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 3500]
    avenues += [(line, year + 2) for year, _, line in cut]
    woods = shared_trees.Woods()
    country = shared_trees.Planting(water, houses + city.taken_land(taken), seed=859)
    woods.close(country, _forests(geography, fields), shared_trees.NORDIC, place.year(geography["forests"][0]["from"]), FORESTS_UNTIL)
    woods.close(country, _first_woods(geography, water), shared_trees.NORDIC, place.year(geography["forests"][0]["from"]), CLEARED)
    planted = trees.plant(green, avenues, {**geography, "forests": []}, water, houses + city.taken_land(taken), yards, dry, shared_trees.NORDIC, woods)
    tiles = write(folder / "tiles", houses, planted, heights, woods.stands())

    parts = {
        "names": NAMES, "sea": False, "shores": earlier.result(), "fields": farmland,
        "tiles": tiles, "landmarks": marks, "minor": small + lost, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Veliky Novgorod", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(lined):,} of the regular town, {len(old):,} fences and houses of the old one, {len(farms):,} on farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(small)} + {len(lost)} lesser churches, {len(tiles)} tiles")
    return product


# The middles of the two sides of the town: the ditch lies on the side of a rampart that looks away from them.
SIDES = ((-420.0, 850.0), (760.0, 700.0))


def _outward(line: dict) -> None:
    """The ditch of a rampart lies outside the town. A nearly straight piece does not tell by its own shape which side that is."""
    if "ditch" not in line:
        return
    points = np.array(line["points"])[:, :2]
    i = len(points) // 2
    middle, ahead = points[i], points[i] - points[i - 1]
    around = min(SIDES, key=lambda s: np.hypot(*(middle - s)))
    line["ditch"][0] = 1 if np.dot((ahead[1], -ahead[0]), middle - around) > 0 else -1


def _forests(geography: dict, today_fields: list) -> shapely.Geometry:
    """The forests drawn by hand less every field of any age and the villages' houses."""
    woods = shapely.union_all([place.area(f["area"]) for f in geography["forests"]])
    farmland = shapely.union_all([shape for shape, *_ in farmed.spans(geography, today_fields)])
    villages = shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.5) for v in geography["villages"]])
    return woods.difference(shapely.union_all([farmland.buffer(30), villages]))


def _first_woods(geography: dict, water: shapely.Geometry, seed: int = 750) -> shapely.Geometry:
    """The woods that stood where the town and its fields came, with clearings, and with open meadows along the rivers, which flooded in spring."""
    rng = np.random.default_rng(seed)
    ground_ = shapely.union_all([*(place.area(f["area"]) for f in geography["fields"]), *(place.area(a) for a in geography["sides"])])
    x0, y0, x1, y1 = ground_.bounds
    count = int((x1 - x0) * (y1 - y0) / 220_000)
    clearings = shapely.union_all(shapely.buffer(shapely.points(rng.uniform((x0, y0), (x1, y1), (count, 2))), rng.uniform(50, 260, count)))
    return ground_.difference(shapely.union_all([water.buffer(230), clearings]))


def _lost_churches(entries: list[dict], heights: ground.Ground) -> tuple[list[dict], list[tuple]]:
    """Churches of the plan of 1756 that are gone: small white ones under one onion, as most of the town's were."""
    out, land = [], []
    for i, entry in enumerate(entries):
        rng = np.random.default_rng(1756 + i)
        x, y = place.spot(entry["at"])
        width, depth = rng.uniform(10, 13), rng.uniform(12, 16)
        height = rng.uniform(8.5, 11)
        shape = {"kind": "onion", "width": round(width, 1), "depth": round(depth, 1), "height": round(height, 1), "top": round(height + width * 0.9, 1),
                 "domes": 1, "gilt": "silver", "wall": "white", "apses": 1}
        start, end = place.year(entry["from"]), place.year(entry["to"])
        out.append({"at": [round(x, 1), round(y, 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(float(rng.uniform(262, 300)), 1), "shape": shape,
                    "phases": [{"from": start, "to": end, "look": "whole"}]})
        land.append((shapely.Point(x, y).buffer(12), start, end))
    return out, land


def _surfaced(road: dict) -> list[dict]:
    """A road of today in pieces by its surface through time: earth, stone, then asphalt. Railways stay as they are."""
    if road["surface"] != "asphalt":
        return [road]
    # Only the town's own streets were paved in the 19th century.
    inside = np.hypot(*np.mean(road["points"], axis=0)) < 2300
    steps = [(PAVED, "stone"), (ASPHALT, "asphalt")] if inside else [(ASPHALT, "asphalt")]
    out, start, surface = [], road["from"], "earth"
    for year, kind in steps:
        if start < year:
            out.append({**road, "from": start, "to": year, "surface": surface})
            start = year
        surface = kind
    return [*out, {**road, "from": start, "surface": surface}]


SHARED: dict = {}


def _today() -> list[tuple[Building, str]]:
    """Today's houses with the names of their outlines, as some turn out to be churches."""
    rows = SHARED["rows"]
    return list(zip(modern.buildings(rows, SHARED["data_dir"], SHARED["geography"]), (r.name for r in rows), strict=True))


def _old() -> list[Building]:
    return fabric.homesteads(SHARED["geography"], SHARED["built_on"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


def _farms() -> list[Building]:
    """The villages' farms, of bare logs grey with age in every century."""
    farms = umea.villages(SHARED["geography"]["villages"], SHARED["features"], SHARED["closed"], SHARED["dry"])
    for farm in farms:
        farm.kind = "log" if farm.start > 1880 else "swedish_log"
    return farms


STEPS = {"city": novgorod}
