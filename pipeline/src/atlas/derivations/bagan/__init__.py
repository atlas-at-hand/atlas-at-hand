"""Bagan from the villages of the 7th century to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, towns and villages through time are written by hand in content/bagan. The lesser temples and pagodas are in
monuments.py and the houses in houses.py. Lots, villages, trees and today's outlines follow the rules of Hanoi (hanoi/), the river those of
Mandalay (mandalay/water.py), and water that came or went and the fields of the plain those of Huế (hue/).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.bagan.houses import MOVED, dated, house
from atlas.derivations.bagan.monuments import enclosures, found, lesser
from atlas.derivations.bagan.points import points
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hanoi import fabric, modern, river, trees
from atlas.derivations.hue.plain import plain
from atlas.derivations.hue.water import ages, changes
from atlas.derivations.mandalay import water
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_myanmar
from atlas.sources import SourceRecord, get_source

OUTLINES = "overture-bagan-2026"
INPUTS = (osm_myanmar.SOURCE_ID, OUTLINES, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's villages.
LATER = 1890
OLD_YEARS = (640, 10)
# The houses changed when the kings had gone, and with the British.
TURNS = (1300, 1886)
# From this year on the roads between the villages are drawn, along today's main roads. Those that came with the new quarters had none before them.
PATHS_FROM, NEW_ROADS = 1100, 1985
# The railway reached the plain after the war; the year is a guess.
RAIL = 1996
# No street was tarred before this year, which is a guess.
PAVED = 1935
# The plain that is farmed lies below this height in metres.
PLAIN = 165.0
# Metres from a village to the edge of its fields.
REACH = 1_900.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, and where only the place or the outline is known, the rest is a "
    "plain reconstruction. About 1,500 lesser temples, pagodas and monasteries stand on the outlines, or for some two hundred on the points, that OpenStreetMap has of them. Their form follows "
    "from the outline and, where that does not tell, from chance. Few have a known year. The others get one by rule: most between 1040 and 1297, early by the river and "
    "late around Minnanthu and Pwasaw. They stand white under stucco until some time after 1350 and in bare brick after it, and which of them lost "
    "their points, and which were built again since 1975, is chance. Another 1,800 small ones, laid out by rule, stand for the thousands that are "
    "gone. Today's houses are the outlines of Overture Maps, with years from the growth of the built-up ground since 1975. Earlier houses are laid out by "
    "rule in quarters drawn by hand: halls of teak inside the walls, and bamboo under thatch outside them. The walls follow their remains on OpenStreetMap."
)
UNCERTAINTY = (
    "The city of wood left no plan. Its quarters, their edges and how full they were in each century are estimates, and no single house before our time is evidence of a "
    "house in that place. The same holds for the villages, the old roads, the fields of every age and the years, forms and heights of the lesser monuments. The 1,800 lost monuments are made up "
    "by rule. About 2,230 monuments stand on the plain, so hundreds that OpenStreetMap does not have are missing. The Irrawaddy shifts its bed and its islands from year to year, but is drawn as today at every "
    "date, except for the ground it took from the walled city, whose width and end are guesses. The palace is a reconstruction whose shape is a guess. Which small monuments the earthquakes of 1975 and 2016 "
    "broke is not known here one by one. The years and heights of most houses of today are estimates. The ground is today's, estimated from a model of roofs, "
    "and can be wrong by a few metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors, Overture Maps Foundation and Microsoft (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def bagan(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BAGAN):
        return [_bagan(record, data_dir, data_dir / "web" / release)]


def content() -> dict:
    """The geography, whose towns grow within a year or two of the years given."""
    geography = place.content("geography")
    for town in geography["towns"]:
        town["slack"] = 1
    return geography


def paths(roads: list[dict]) -> list[dict]:
    """The roads with their earth years: no street was tarred before PAVED, and earth paths run along today's main roads until those were
    built, so that no village lies without a way to it."""
    out = []
    for r in roads:
        if r["surface"] == "rail":
            out.append(r)
            continue
        if r["from"] < PAVED:
            out.append({**r, "to": PAVED, "width": min(r["width"], 6), "surface": "earth"})
        if PATHS_FROM < r["from"] < NEW_ROADS:
            out.append({**r, "from": PATHS_FROM, "to": r["from"], "width": min(r["width"], 4), "surface": "earth"})
        out.append({**r, "from": max(r["from"], PAVED)})
    return out


def farmland(geography: dict, level: BaseGeometry, green: list) -> list[shapely.Polygon]:
    """Today's fields around the villages, by the rule of the older ones: OpenStreetMap has next to no farmland here."""
    around = shapely.union_all([shape for shape, _, end, _ in city_fields.spans(geography, [level], REACH) if end >= place.NOW])
    return place.polygons(around.difference(shapely.union_all(green)))


def _bagan(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_myanmar.SOURCE_ID, osm_myanmar.FILE)
    geography, entries = content(), place.content("landmarks")
    inland, green, fields = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    rivers, whole = water.today(features, inland)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(whole)) if part.area > 300]
    heights = river.relief(surface, terrain.bare(surface, shapely.Polygon()), rivers, whole.difference(rivers))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    # The monuments come first: today's houses are the outlines that are left.
    own = {e["osm"] for e in entries if "osm" in e}
    rows = modern.outlines(data_dir, features, own, OUTLINES)
    chosen = [f for f in found(features, [r.middle for r in rows if "-" in r.name.split(".")[0]], geography) if f.id not in own]
    kept_off = shapely.union_all([whole.buffer(4), *(place.line(w["points"]).buffer(6) for w in geography["walls"]), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    small, grounds = lesser(chosen, points(data_dir), shapely.union_all([shape.buffer(1) for shape, *_ in taken]), kept_off, geography)
    sacred = {f.id for f in chosen}
    rows = [r for r in rows if r.name.split(".")[0] not in sacred]
    walls = geography["walls"]
    geography["walls"] = [*walls, *enclosures(features, grounds, geography)]
    lines = landmarks.lines(geography, features, heights, rivers)
    geography["walls"] = walls
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    # The outlines of the monuments, so that no house stands in one, whenever it was built.
    held = shapely.union_all([g.buffer(2.5) for g in grounds])

    standing = modern.buildings(rows, data_dir, geography, [*taken, *squares, *strips, *((g, 0, place.NOW) for g in grounds)], dated)

    made = changes(geography, features, whole)
    # Houses stand on ground that was water once, or will be, only in the years when it is land.
    wet = [(c.shape.buffer(3), c.start, c.end) for c in made if c.wet] + [(c.shape.buffer(3), c.end, place.NOW) for c in made if not c.wet]
    always = whole.difference(shapely.union_all([c.shape.buffer(1) for c in made if not c.wet]))
    closed = shapely.union_all([always.buffer(4), held, *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    # The villages of this dry plain have no ponds of their own beside the tanks on the map.
    village_houses, rings, _ = fabric.villages(geography, closed, features)
    earlier = shores.write(folder, ages(whole, made, []))

    town_houses = fabric.towns(geography, features, shapely.union_all([closed, *(ring for _, ring in rings)]), turns=TURNS, made=house)
    vanished = [(b.shape.buffer(1), b.start, b.end) for b in small if b.end < 1900]
    before = landmarks.cleared([*town_houses, *village_houses], [*taken, *squares, *strips, *wet, *vanished])
    before = fabric.settled(before, standing, np.random.default_rng(1975))
    houses = [*standing, *landmarks.replaced(before, standing), *landmarks.cleared(small, wet)]
    ground.write_cover(folder / "cover.webp", houses, [], later=LATER, old_years=OLD_YEARS, gaps=7)
    level = plain(heights, always, PLAIN)
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], [*fields, *farmland(geography, level, [s for s, _ in green])])
    farmed = city_fields.write(folder, geography, [level], reach=REACH)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    new_town = shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]])
    roads = today.ways(features, shapely.prepared.prep(new_town), cKDTree(middles), starts, rail_from=RAIL, old_from=MOVED, motorways_from=2008,
                       water=rivers.buffer(-3), tolerance=1.5)
    planted = trees.plant(green, [], geography, whole, houses + city.taken_land(taken), rings)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "fields": farmed, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], whole), *paths(roads)],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Bagan", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} buildings ({len(standing):,} houses of today, {len(grounds):,} lesser monuments), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": bagan}
