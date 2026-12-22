"""The royal cities around Mandalay, from a pagoda by a lake in 1167 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, moats, towns and villages through time are written by hand in content/mandalay.
The rivers and lakes are in water.py, and the houses of the old cities in houses.py. Lots, villages, trees and today's houses
follow the rules of Hanoi (hanoi/), and water that came or went and the fields of the plain those of Huế (hue/).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hanoi import fabric, modern, river, trees
from atlas.derivations.hue.plain import plain
from atlas.derivations.hue.water import ages, changes
from atlas.derivations.mandalay import water
from atlas.derivations.mandalay.houses import house
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_myanmar
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_myanmar.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's city.
LATER = 1890
OLD_YEARS = (1160, 10)
# The streets of old Mandalay are as old as the city.
STREETS = 1859
# The houses changed with the fall of Ava, the British and the war.
TURNS = (1754, 1885, 1945)
# From this year on the roads between the villages are drawn, along today's main roads. Wide roads that came with the new
# quarters since NEW_ROADS had none before them.
PATHS_FROM, NEW_ROADS = 1365, 1985
# No street was tarred before this year.
PAVED = 1915
# The plain that is farmed lies below this height in metres.
PLAIN = 92.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. The walls and the moat of Mandalay, the moats of Amarapura and Ava and the ruined wall of Ava's palace "
    "follow OpenStreetMap. Today's buildings are the outlines of OpenStreetMap. They take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older "
    "city. Beyond 3.5 km from the middle, low houses close together are joined into blocks. Earlier houses are laid out by rule, as many in each "
    "century as a town is thought to have had: houses of bamboo and teak under thatch in their yards, halls of teak in the palaces, and villages "
    "where villages lie today. In old Mandalay they stand between today's streets, which keep the plan of 1857. Roads elsewhere follow today's main roads."
)
UNCERTAINTY = (
    "The Irrawaddy shifts its bed and its islands from year to year, but is drawn as today at every date, and so are the lakes, whose size "
    "changed with the seasons and with the dikes. The city walls of Ava follow the moats, and where those are gone their lines are estimates. "
    "The towns, their edges and the share of their lots built on in each century are estimates, as are the villages: their number, size and shape "
    "are guesses, though people live at these places today. No single ordinary house before 1950 is evidence of a house in that place, and the years "
    "and heights of most houses since then are estimates. Which houses the fires and the war destroyed is not known one by one: they go by quarter. "
    "The palaces of Sagaing, Ava and Amarapura are reconstructions with shapes that are guesses. Many pagodas have no known year, and their notes say "
    "so. Which of today's houses fell in the earthquake of 2025 is not drawn, only what is known of landmarks. The ground is today's, "
    "estimated from a model of roofs, and can be wrong by a few metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def mandalay(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MANDALAY):
        return [_mandalay(record, data_dir, data_dir / "web" / release)]


def content() -> dict:
    """The geography, with each town that lies `inside` a wall given the wall's ground."""
    geography = place.content("geography")
    walls = {w["name"]: w["points"] for w in geography["walls"]}
    for town in geography["towns"]:
        # Kings had whole cities move within a year or two.
        town["slack"] = 1
        if name := town.get("inside"):
            town["area"] = walls[name]
    return geography


def paths(roads: list[dict]) -> list[dict]:
    """The roads with their earth years: no street was tarred before PAVED, and earth paths run along today's main roads until
    those were built, so that no village lies without a way to it. Mandalay's own streets began with the city."""
    out = []
    for r in roads:
        if r["surface"] == "rail":
            out.append(r)
            continue
        if r["from"] < PAVED:
            out.append({**r, "to": PAVED, "width": min(r["width"], 8), "surface": "earth"})
        if r["from"] != STREETS and PATHS_FROM < r["from"] < NEW_ROADS:
            out.append({**r, "from": PATHS_FROM, "to": r["from"], "width": min(r["width"], 4), "surface": "earth"})
        out.append({**r, "from": max(r["from"], PAVED)})
    return out


def _mandalay(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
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
    lines = landmarks.lines(geography, features, heights, rivers)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = today.outlines(features, {e["osm"] for e in entries if "osm" in e})
    standing = modern.buildings(rows, data_dir, geography, [*taken, *squares, *strips])

    made = changes(geography, features, whole)
    when = fabric.reached(standing)
    # No pond is made up where a landmark, a park or a garden is.
    known = shapely.union_all([*(shape.buffer(60) for shape, *_ in taken), *(place.area(g["area"]) for g in geography["gardens"])])
    ponds = river.ponds(heights, when, shapely.union_all([whole.buffer(40), known]), count=250)
    # Houses stand on ground that was water once, or will be, only in the years when it is land.
    wet = [(c.shape.buffer(3), c.start, c.end) for c in made if c.wet] + [(c.shape.buffer(3), c.end, place.NOW) for c in made if not c.wet]
    always = whole.difference(shapely.union_all([c.shape.buffer(1) for c in made if not c.wet]))
    closed = shapely.union_all([always.buffer(4), *(p.shape for p in ponds), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    village_houses, rings, village_ponds = fabric.villages(geography, closed, features)
    for pond in village_ponds:
        x, y = shapely.get_coordinates(pond.shape.centroid)[0]
        came = float(when(np.array([x]), np.array([y]))[0])
        if np.isfinite(came) and came > pond.start + 20:
            pond.end = int(came) - 2
    earlier = shores.write(folder, ages(whole, made, [*ponds, *village_ponds]))
    every_water = shapely.union_all([whole, *(p.shape for p in [*ponds, *village_ponds])])

    # Old Mandalay was laid out as a grid, which its streets of today keep, so its blocks lie between them.
    plan = [line.buffer(4.5, cap_style="flat") for line in fabric.lanes(features, place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Mandalay")))]
    town_houses = fabric.towns(geography, features, shapely.union_all([closed, *plan, *(p.shape for p in village_ponds), *(ring for _, ring in rings)]), turns=TURNS, made=house)
    before = landmarks.cleared([*town_houses, *village_houses], [*taken, *squares, *strips, *wet])
    before = fabric.settled(before, standing, np.random.default_rng(1975))
    houses = [*standing, *landmarks.replaced(before, standing)]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS, gaps=7)
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], fields)
    farmed = city_fields.write(folder, geography, [plain(heights, always, PLAIN)], reach=2_200)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_town = shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]])
    roads = today.ways(features, shapely.prepared.prep(old_town), cKDTree(middles), starts, rail_from=1889, old_from=STREETS, motorways_from=2008,
                       water=rivers.buffer(-3), tolerance=1.5)
    french = shapely.prepared.prep(shapely.union_all([place.area(f["area"]) for f in geography["french"]]))
    avenues = [(line, 1895 if french.intersects(line) else max(r["from"], 1960) + 8) for r in roads
               if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000 for line in [shapely.LineString(r["points"])]]
    planted = trees.plant(green, avenues, geography, every_water, houses + city.taken_land(taken), rings)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "fields": farmed, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*fabric.streets(geography, features, houses, ("bamboo",)), *city.streets(geography["streets"], whole), *paths(roads)],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Mandalay", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": mandalay}
