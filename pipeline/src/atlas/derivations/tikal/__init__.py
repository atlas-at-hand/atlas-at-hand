"""Tikal, the Maya city in the forest of Petén, from the first farmers about 1000 BCE to the national park of today, for the map close up
(atlas/derivations/city).

The buildings' dates and sizes, the plazas, causeways, reservoirs and earthworks and how many people lived where are written by
hand in content/tikal. The ground under the forest is in relief.py, the houses of the city in fabric.py, the forest in
trees.py, and today's few houses in modern.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.ops
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.angkor import waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.tikal import fabric, modern, relief, trees
from atlas.importers import copernicus_dem, ghsl_built, osm_guatemala
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_guatemala.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last. What came later grew into today's camp and villages.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach 1540.
OLD_YEARS = (-1010, 10)
# The city's own name for itself, as its inscriptions have it, and the name given to its ruins in the 19th century.
NAMES = [{"name": "Yax Mutal", "until": 1000}]
# The road from the south, and the paths between the ruins, are drawn from these years on. The road's is an estimate.
ROAD, PATHS = 1960, 1957
# How high the causeways and the floors of the plazas lie over the ground, in metres.
CAUSEWAY, FLOOR = 1.0, 0.3
# A mound at least this high stands bare of trees even under the forest, so that the great temples rise out of it.
BARE = 24.0

METHOD = (
    "Temples and palaces are drawn from their published sizes and dates as simple solids: steep pyramids in tiers with a stair, a shrine "
    "and a roof comb, long houses with vaulted rooms, and twin pyramids on their platforms. Their places are OpenStreetMap's. They are red over "
    "stucco while the city lives, mounds under the forest after it, and bare limestone once archaeologists have dug them out. "
    "The ground is Copernicus's model of the surface, which here shows the tops of a closed forest, smoothed and lowered by "
    "30 metres on the ridges and 8 in the swamps; the levels of the plazas and reservoirs in the centre are set by hand. The houses of "
    "the people are laid out by rule: two to five houses around a court, as close together as surveys counted them, only on dry land, and "
    "lived in by as large a share as the city's growth suggests. The forest is cut piece by piece as the city grows and comes "
    "back after it. Today's houses are the outlines of Overture Maps, with years from the growth of the built-up "
    "ground since 1975."
)
UNCERTAINTY = (
    "No single house outside the centre is evidence of a house in that place. How many people lived at Tikal is debated, from 10,000 to 120,000 and "
    "more, and so is how much of the forest they cut. The survey of the ruins and the lidar data are not open, so house groups, terraces, "
    "quarries and smaller temples are missing or laid out by chance. The courses of the earthworks, the outlines of the reservoirs and the width of the "
    "causeways are drawn by hand from descriptions, and can be wrong by hundreds of metres for the earthworks. Many palaces have no known "
    "year, and their texts say so. The painted temples are reconstructions; only traces of red paint are left. The ground is "
    "estimated from the tops of the trees and can be wrong by twenty metres, and it is the same in every year, although the plazas "
    "and acropolises grew by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def tikal(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TIKAL):
        return [_tikal(record, data_dir, data_dir / "web" / release)]


def _tikal(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    # The streams of the map run only for a few days after a storm.
    features = [f for f in city.osm(data_dir, osm_guatemala.SOURCE_ID, osm_guatemala.FILE) if "waterway" not in f.tags]
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, _, fields = city.land(features)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    water = waters.waters(features, geography, inland, [])
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    pools = [(e, place.area(e["area"])) for e in geography["waters"]["entries"] if "area" in e]
    # On these floors the ground is paved, and neither houses nor trees stand.
    plazas = [(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography["plazas"]]
    ways = [(place.line(s["points"]).buffer(s["width"] / 2 + 2), place.year(s["from"]), place.year(s["to"])) for s in [*geography["streets"], *geography["causeways"]]]
    clearings = [(place.area(c["area"]), place.year(c["from"]), place.NOW) for c in geography["open"]]

    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    land = relief.dry(surface)
    heights = relief.levelled(relief.bare(surface, land), geography["levels"], pools, _middle(geography, "Great Plaza"))
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, [*_beds(geography["causeways"], heights, shapely.union_all([s for s, *_ in plazas])), *floors], margin=5.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    earlier = shores.write(folder, water)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *_floors(geography)]}, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 5), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, [shape for shape, _, _ in taken])
    standing = landmarks.cleared(modern.buildings(rows, data_dir), taken)
    closed = shapely.union_all([every_water.buffer(6), *(s for s, *_ in [*taken, *plazas, *strips]), *(s for s, start, _ in ways if start < LATER)])
    old, lived = fabric.houses(geography, land, heights, closed)
    houses = [*standing, *landmarks.replaced(old, standing)]
    # Causeways and plazas of the city are paved, and so is what the visitors walk on today.
    ground.write_cover(folder / "cover.webp", houses, [*plazas], later=LATER, old_years=OLD_YEARS)
    clear = shapely.union_all([*(s for s, *_ in clearings), *fields])
    ground.write_land(folder / "land.webp", [water.today], [window.difference(clear)], fields)

    starts = np.array([b.start for b in standing])
    middles = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    nowhere = shapely.prepared.prep(shapely.Point(1e6, 1e6).buffer(1))
    roads = today.ways(features, nowhere, middles, starts, rail_from=9999, old_from=ROAD, motorways_from=2000, water=water.today.buffer(-3), tolerance=1.5, earliest=ROAD)
    paths = _paths(features)
    # The land that is kept free of trees: buildings and plazas in their years, and the great temples ever after.
    grown = [(shape, start, end) for (shape, start, end), look, high in zip(taken, *_looks(marks), strict=True) if look != "grass" or high >= BARE]
    narrow = [(shapely.LineString(r["points"]).buffer(r["width"] / 2 + 3), r["from"], r["to"]) for r in [*roads, *paths]]
    stands = trees.forest(geography, land, houses, [*grown, *plazas, *ways, *clearings, *narrow], every_water, fields)
    dates = [(place.year(e["from"]), place.year(e["to"])) for e, _ in pools]
    planted = trees.gardens(lived, [(shape, *years) for (_, shape), years in zip(pools, dates, strict=True)], houses + city.taken_land([*taken, *plazas, *ways]), every_water, geography)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.today), *paths, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Tikal", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today) in {len(lived):,} groups, {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _floors(geography: dict) -> list[dict]:
    """The plazas and causeways as broad low walls of plaster (landmarks.lines). A plaza runs along the longer of its middle lines."""
    out = [{**c, "height": CAUSEWAY, "surface": "plaster"} for c in geography["causeways"]]
    for plaza in geography["plazas"]:
        a, b, c, d = np.array(plaza["area"], float)
        ends, sides = ((a + d) / 2, (b + c) / 2), ((a + b) / 2, (c + d) / 2)
        long, wide = (place.line([p.tolist() for p in pair]).length for pair in (ends, sides))
        points = ends if long >= wide else sides
        out.append({"name": plaza["name"], "from": plaza["from"], "to": plaza["to"], "width": round(min(long, wide), 1), "height": FLOOR, "surface": "plaster", "points": [p.tolist() for p in points]})
    return out


def _beds(causeways: list[dict], heights: ground.Ground, plazas) -> list[tuple]:
    """The ground under each causeway, level from side to side, in steps of 10 metres. On a plaza the plaza's own level stays."""
    out = []
    for causeway in causeways:
        line = place.line(causeway["points"])
        for at in np.arange(0, line.length, 10.0):
            piece = shapely.ops.substring(line, at, min(at + 10, line.length))
            if piece.length > 1 and not piece.intersects(plazas):
                middle = piece.centroid
                out.append((piece.buffer(causeway["width"] / 2, cap_style="flat"), float(heights.at(np.array([middle.x]), np.array([middle.y]))[0])))
    return out


def _middle(geography: dict, name: str) -> tuple[float, float]:
    """The middle of a plaza of the geography."""
    at = next(place.area(p["area"]) for p in geography["plazas"] if p["name"] == name).centroid
    return at.x, at.y


def _looks(marks: list[dict]) -> tuple[list[str], list[float]]:
    """The look of each entry of `taken`, which holds one per phase, and how high its landmark is."""
    return [p["look"] for m in marks for p in m["phases"]], [m["top"] for m in marks for _ in m["phases"]]


def _paths(features: list) -> list[dict]:
    """The footpaths of today between the ruins, trodden since the excavations began."""
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in ("path", "footway", "track"):
            continue
        line = place.plane(f.shape)
        if np.hypot(*line.centroid.coords[0]) < 3500 and line.length > 40:
            out.append({"from": PATHS, "to": place.NOW, "width": 3.0, "surface": "earth", "points": np.round(np.array(line.simplify(1.5).coords), 1).tolist()})
    return out


STEPS = {"city": tikal}
