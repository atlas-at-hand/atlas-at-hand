"""Olympia, from the mound and the houses of the Bronze Age to the village and the ruins of today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the levels of the old ground, the rivers, the walls and the villages are written by hand in content/olympia. The
three ages of the ground are in relief.py, the tents of the crowd in camp.py, the houses before ours in fabric.py, today's in modern.py, and the
trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Changes, Wet, on_land, write as write_waters
from atlas.derivations.cairo.river import today as river_of
from atlas.derivations.city import ground, landmarks, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.delphi.modern import lanes
from atlas.derivations.delphi.relief import retaining, seated
from atlas.derivations.mycenae.relief import bare
from atlas.derivations.olympia import camp, fabric, modern, relief, trees
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1450
# The codes of the older cover have steps of 18 years, so that they reach from the first houses to LATER.
OLD_YEARS = (-3010, 18)
# Things that end before this year stand on the ground of antiquity, and later ones on today's.
MIDDLE_AGES = 1000
NAMES = [{"name": "Olympia", "until": 9999}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the ground plan is known, the rest is a plain "
    "reconstruction. Their places are what OpenStreetMap's mappers drew of the ruins. The ground has three ages. The floor of antiquity is joined from "
    "hand-set heights, mud lies on it from the 7th century to the great dig, and today's surface comes from satellites, with the hollow of the dig cut into it. The tents "
    "of the crowd show only in years of games, every fourth summer. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those "
    "that programs drew from satellite pictures; they take their year from hand-drawn outlines of the village or from the growth of the built-up ground since 1975, and "
    "their height from the floors that the map knows or by estimate. Earlier houses and trees are laid out by chance in areas drawn by hand."
)
UNCERTAINTY = (
    "The levels of the old ground and the depth of the mud can be wrong by a few metres. The old beds of the Alpheios and the Kladeos, and the years in which they "
    "moved, are guesses. The river carried off the hippodrome, so its place, size and look are estimates from what Pausanias wrote and from "
    "traces that a survey found in 2008. No trace of the altar of Zeus is left, so its place is a guess. The heights of buildings of which only foundations are left "
    "are reconstructions. Nobody recorded where the crowds camped or how many tents they had. Every house before about 1975 is an estimate, and so is every tree. The area of the "
    "fire of 2007 is drawn roughly. The Kladeos is drawn with water all year."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def olympia(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.OLYMPIA):
        return [_olympia(record, data_dir, data_dir / "web" / release)]


def ancient(entry: dict) -> bool:
    return place.year(entry["phases"][-1][1]) < MIDDLE_AGES


def grounds(data_dir: Path, geography: dict, entries: list[dict], features: list) -> tuple[ground.Ground, ground.Ground, ground.Ground]:
    """The ground of antiquity, that under the mud, and today's, level under the landmarks of their time."""
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    old, buried, now = relief.ages(bare(surface, shapely.Polygon(), shapely.Polygon()), geography)
    dug = place.area(geography["floor"]["dug"])
    *_, first = landmarks.landmarks(entries, features, old)
    *_, last = landmarks.landmarks([e for e in entries if not ancient(e)], features, now)
    # Inside the dig both have the same floors. Outside it a ruin that shows today lies on today's ground.
    within = [f for f in first if dug.contains(f[0].centroid)]
    beyond = [f for f in first if not dug.contains(f[0].centroid)]
    return seated(old, [*beyond, *within]), buried, seated(now, [*(f for f in last if not dug.contains(f[0].centroid)), *within])


def _olympia(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    old, buried, heights = grounds(data_dir, geography, entries, features)
    _, wet_today = river_of(features, inland)
    waters = Changes(wet_today, geography["water"]).waters()
    wet = Wet(waters)
    fence = shapely.union_all([place.area(a) for a in geography["sites"]])
    # The ruins are not a park of trees or a field.
    green, fields = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(fence)) if part.area > 300], [s.difference(fence) for s in fields]
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    marks, taken = [], []
    for some, on in (([e for e in entries if ancient(e)], old), ([e for e in entries if not ancient(e)], heights)):
        found, land, _ = landmarks.landmarks(some, features, on)
        marks += found
        taken += land
    order = {e["id"]: i for i, e in enumerate(entries)}
    marks.sort(key=lambda m: order[m["id"]])
    for name, ground_ in (("ground", heights), ("ground-old", old), ("ground-buried", buried)):
        ground.write_heights(folder / f"{name}.webp", ground_.all)
        ground.write_heights(folder / f"{name.replace('ground', 'inner')}.webp", ground_.inner)
    walls = [w for on, late in ((old, False), (heights, True)) for w in
             landmarks.lines({**geography, "walls": [w for w in geography["walls"] if (place.year(w["to"]) > MIDDLE_AGES) == late]}, features, on, waters.today)]
    lines = [*walls, *(w for on, late in ((old, False), (heights, True)) for w in retaining([w for w in geography["retaining"] if (place.year(w["to"]) > MIDDLE_AGES) == late], on))]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    ruins = shapely.union_all([shape.buffer(1) for shape, start, end in [*taken, *strips] if start < 440 < end])
    paths = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    villages = fabric.towns(geography, ruins.union(paths))
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]] + [fence, place.area(geography["floor"]["silted"])]).buffer(40)
    all_water = shapely.union_all([waters.today, *(w for _, w in waters.ages)])
    countryside = [b for b in fabric.farms(all_water, town, geography) if _slope(old, b) < 0.18]
    made = on_land(landmarks.cleared([*villages, *countryside, *fabric.villages(standing, geography)], [*taken, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    ground.write_cover(folder / "cover.webp", houses, [], later=LATER, old_years=OLD_YEARS)

    streams = shapely.union_all([place.line(k["points"]).buffer(12) for k in geography["kladeos"]])
    tracks = [(shape.buffer(24), start, end) for entry in entries for shape, start, end in _track(entry)]
    ways = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1.5) for s in geography["streets"] if place.year(s["to"]) < MIDDLE_AGES])
    built = shapely.union_all([shape for shape, start, _ in taken if start < 400])
    for mark in marks:
        if mark["shape"].get("form") == "camp":
            camp.pitched(mark, camp.tents(geography, old, shapely.union_all([all_water, streams, *(shape for shape, *_ in tracks), ways, built])))

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    tree = cKDTree(middles)
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), tree, starts, rail_from=geography["railway"], old_from=1930, motorways_from=1990,
                       water=waters.today.buffer(-3), tolerance=1.5, earliest=1930)
    shut = shapely.union_all([waters.today.buffer(-3), fence])
    planted, stands = trees.plant(features, green, waters, houses + city.taken_land(taken), standing, geography, heights, old)
    bare_land = [(streams.buffer(-5), place.here().first, place.NOW), *tracks, (ways, -700, 640)]
    planted = trees.outside(planted, bare_land)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    before = [{"until": place.year(until), "path": f"{record.id}/ground-{name}.webp", "inner": f"{record.id}/inner-{name}.webp"}
              for name, until in (("old", geography["buried"]), ("buried", geography["floor"]["until"]))]
    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier, "ground_before": before,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*draped(city.streets([*geography["streets"], *geography["kladeos"]])), *lanes(features, tree, starts, shut), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Olympia", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _track(entry: dict) -> list[tuple[shapely.Geometry, int, int]]:
    """The land of a stadium or the hippodrome in each of its times. No tree stands on its banks."""
    shape = entry["shape"]
    if shape.get("form") != "track":
        return []
    land = place.rectangle(*place.spot(entry["at"]), shape["width"], shape["depth"], entry["turn"])
    return [(land, place.year(phase[0]), place.year(phase[1])) for phase in entry["phases"]]


def draped(ways: list[dict]) -> list[dict]:
    """Ways with a point every few metres near the holy place, so that no part of them lies below the ground."""
    near = shapely.Point(300, -100).buffer(1200)
    shapely.prepare(near)
    return [{**way, "points": np.round(shapely.get_coordinates(shapely.segmentize(line, 6 if near.intersects(line) else 20)), 1).tolist()}
            for way in ways for line in [shapely.LineString(way["points"])]]


def _slope(heights: ground.Ground, building) -> float:
    x, y = building.shape.centroid.coords[0]
    a, b, c, d = heights.at(np.array([x + 20, x - 20, x, x]), np.array([y, y, y + 20, y - 20]))
    return float(np.hypot(a - b, c - d) / 40)


STEPS = {"city": olympia}
