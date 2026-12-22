"""Chichen Itza, the Maya city on the plain of northern Yucatán, from the first farmers about 500 BCE to the site of today and its
visitors, for the map close up (atlas/derivations/city).

The buildings' dates and sizes, the floors, sacbes, cenotes, pastures and villages and how many people lived where are
written by hand in content/chichen_itza. The ground under the forest is in relief.py, the houses in fabric.py, the
forest and the pastures in trees.py, and today's houses in modern.py. What a Maya city in a forest needs whichever it is, comes from
Tikal's derivation.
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
from atlas.derivations.chichen_itza import fabric, modern, relief, trees
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.tikal import _beds, _floors, _middle
from atlas.derivations.tikal import fabric as courts
from atlas.derivations.tikal import relief as banks
from atlas.derivations.tikal.trees import forest, gardens
from atlas.importers import copernicus_dem, ghsl_built, osm_mexico
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mexico.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last. What came later grew into today's camp and villages.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach 2040.
OLD_YEARS = (-510, 10)
# What the Spaniards called their town among the ruins. Before and after it the place is Chichen Itza, "at the mouth of the well of the Itza".
NAMES: list[dict] = []
# The road from Mérida, and the paths between the ruins, are drawn from these years on.
ROAD, PATHS = 1923, 1926
# How high the trees stand on the plain, and in the sinkholes, where the soil is deep and moist.
TREES, HOLLOWS = (6.0, 12.0), (10.0, 18.0)

# How high the floors of the terraces lie over the ground, and the width of the strips they are drawn in, in metres.
FLOOR, STRIP = 0.3, 22.0

METHOD = (
    "Temples and houses are drawn from their published sizes and dates as simple solids: pyramids in tiers with a stair on every side, "
    "temples behind halls of columns, ball courts, low platforms and Puuc houses with masks of stone. Their places are OpenStreetMap's where it "
    "has them. They are white and red while the city lives, mounds under trees after it, and bare limestone once archaeologists have dug them out. "
    "The ground is Copernicus's model of the surface, of which the lowest heights within some hundred metres are taken, with the dips of the "
    "sinkholes; the great terrace and the two great cenotes are set by hand. The houses of the people are laid out by rule, two to five around a court, and "
    "lived in by as large a share as the city's growth suggests, and those of the later villages in yards. The forest is cut piece by piece as the city grows, "
    "comes back after it, and is cut again for cattle. Today's houses are the outlines of Overture Maps, with years from the growth of "
    "the built-up ground since 1975."
)
UNCERTAINTY = (
    "No single house outside the ruins is evidence of a house in that place before 1975. The dates of the great buildings are debated: the last "
    "form of the Castillo is put between about 900 and 1200. How many people lived at Chichen Itza is not known well. The survey of the ruins is not "
    "open, so most small buildings and most of the more than 70 sacbes are missing, and the places of the outlying groups that OpenStreetMap "
    "does not have are estimates from descriptions, which their texts say. The white and red paint is a reconstruction from small traces. "
    "The ground is estimated from the tops of trees and can be wrong by a few metres, and it is the same in every year, "
    "although the terraces were built over centuries."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def chichen_itza(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CHICHEN_ITZA):
        return [_chichen_itza(record, data_dir, data_dir / "web" / release)]


def _chichen_itza(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    # There is no stream on the plain; all water runs under the ground.
    features = [f for f in city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE) if "waterway" not in f.tags]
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
    heights, land = relief.bare(surface)
    plaza = _middle(geography, "Great Terrace")
    zero = float(np.median(heights.at(plaza[0] + np.linspace(-40, 40, 9), np.full(9, plaza[1]))))
    heights = banks.levelled(heights, relief.raised(geography["levels"], heights, zero), pools, plaza)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, [*_beds(geography["causeways"], heights, shapely.union_all([s for s, *_ in plazas])), *floors], margin=5.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    earlier = shores.write(folder, water)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *_floors({**geography, "plazas": []}), *_strips(geography["plazas"])]}, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 5), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, [shape for shape, _, _ in taken])
    standing = landmarks.cleared(modern.buildings(rows, data_dir), taken)
    closed = shapely.union_all([every_water.buffer(6), *(s for s, *_ in [*taken, *plazas, *strips]), *(s for s, start, _ in ways if start < LATER)])
    old, lived = courts.houses(geography, land, heights, closed)
    # The villages stand until the outlines of today take their place.
    village = fabric.hamlets(geography["villages"], shapely.union_all([every_water.buffer(6), *(s for s, *_ in taken)]))
    houses = [*standing, *_before([*old, *village], standing)]
    # Causeways and plazas of the city are paved, and so is what the visitors walk on today.
    ground.write_cover(folder / "cover.webp", houses, [*plazas], later=LATER, old_years=OLD_YEARS)
    clear = shapely.union_all([*(s for s, *_ in clearings), *fields])
    ground.write_land(folder / "land.webp", [water.today], [window.difference(clear)], fields)

    starts = np.array([b.start for b in standing])
    middles = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    nowhere = shapely.prepared.prep(shapely.Point(1e6, 1e6).buffer(1))
    roads = today.ways(features, nowhere, middles, starts, rail_from=2023, old_from=ROAD, motorways_from=1992, water=water.today.buffer(-3), tolerance=1.5, earliest=ROAD)
    paths = _paths(features)
    # The land that is kept free of trees: buildings and plazas in their years, and the great temples ever after.
    looks = [p["look"] for m in marks for p in m["phases"]]
    grown = [spell for spell, look in zip(taken, looks, strict=True) if look != "grass"]
    narrow = [(shapely.LineString(r["points"]).buffer(r["width"] / 2 + 3), r["from"], r["to"]) for r in [*roads, *paths]]
    stands = forest(geography, land, houses, [*grown, *plazas, *ways, *clearings, *narrow], every_water, fields, ridges=TREES, swamps=HOLLOWS)
    stands = trees.grazed(stands, geography["pastures"])
    dates = [(place.year(e["from"]), place.year(e["to"])) for e, _ in pools]
    planted = gardens(lived, [(shape, *years) for (_, shape), years in zip(pools, dates, strict=True)], houses + city.taken_land([*taken, *plazas, *ways]), every_water, geography)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.today), *paths, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Chichen Itza", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today) in {len(lived):,} groups, {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _before(old: list[Building], standing: list[Building]) -> list[Building]:
    """The houses before today's, each until one of today needs its ground. `replaced` leaves out what stood for less than four years,
    and the houses of Ciudad Real stood for about two."""
    brief = [b for b in old if b.end - b.start < 4]
    return [*landmarks.replaced([b for b in old if b.end - b.start >= 4], standing), *brief]


def _strips(plazas: list[dict]) -> list[dict]:
    """The floors of the terraces as broad low walls of plaster (landmarks.lines) side by side. One wall as wide as the great terrace would open
    in wedges at its joints, whose places are rounded to 0.1 m."""
    out = []
    for plaza in plazas:
        a, b, c, d = np.array([place.spot(corner) for corner in plaza["area"]])
        if np.hypot(*(b - a)) < np.hypot(*(d - a)):
            a, b, c, d = b, c, d, a
        wide = float(np.hypot(*(d - a)))
        count = int(np.ceil(wide / STRIP))
        for i in range(count):
            share = (i + 0.5) / count
            lon, lat = place.to_globe(*np.array([a + (d - a) * share, b + (c - b) * share]).T)
            out.append({"name": plaza["name"], "from": plaza["from"], "to": plaza["to"], "width": round(wide / count + 0.4, 1), "height": FLOOR, "surface": "plaster",
                        "points": [[float(y), float(x)] for x, y in zip(lon, lat, strict=True)]})
    return out


def _paths(features: list, middle: tuple[float, float] = (0.0, 0.0), reach: float = 3500, start: int = PATHS) -> list[dict]:
    """The footpaths of today between the ruins, up to `reach` metres from `middle`, trodden since the excavations began."""
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in ("path", "footway", "track"):
            continue
        line = place.plane(f.shape)
        if np.hypot(*np.subtract(line.centroid.coords[0], middle)) < reach and line.length > 40:
            out.append({"from": start, "to": place.NOW, "width": 3.0, "surface": "earth", "points": np.round(np.array(line.simplify(1.5).coords), 1).tolist()})
    return out


STEPS = {"city": chichen_itza}
