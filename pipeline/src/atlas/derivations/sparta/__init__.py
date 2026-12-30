"""Sparta, Amyclae and Mystras with the valley of the Eurotas, from the mansions of the Menelaion to today's town, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the villages and the old roads are written by hand in content/sparta. The houses before ours are
in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Wet, on_land, write as write_waters
from atlas.derivations.city import ground, landmarks, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.delphi.modern import lanes
from atlas.derivations.delphi.relief import seated
from atlas.derivations.mycenae.fabric import villages
from atlas.derivations.mycenae.relief import bare
from atlas.derivations.olympia.trees import outside
from atlas.derivations.sparta import fabric, modern, trees
from atlas.derivations.troy.water import _whole, beds
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. It lies after the great days of Mystras, so
# that grass grows between its ruins.
LATER = 1800
# The codes of the older cover have steps of 16 years, so that they reach from the first villages to LATER.
OLD_YEARS = (-2010, 16)
# The valley's town by the name of its time: ancient Sparta, the Christian town on its acropolis, Mystras, and Sparta founded anew.
NAMES = [{"name": "Sparta", "until": 800}, {"name": "Lakedaimon", "until": 1265}, {"name": "Mystras", "until": 1834}, {"name": "Sparta", "until": 9999}]
# The map's paths inside the walls of Mystras, with their widths. They are the lanes of the old town.
PATHS = {"footway": 2.2, "path": 1.8, "steps": 2.2, "pedestrian": 2.6, "track": 2.6}
# Landmarks that were gone when the theatre was cut into the hill, and stand on the hill as it was before.
ON_THE_HILL = ("archaic-stoa",)
# Metres between the points of a way, so that it follows the slopes.
EVERY = 14

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Their places are what OpenStreetMap's mappers drew, or are read by eye from the plan in the guide of the Ephorate of "
    "Antiquities of Laconia to the acropolis. The villages of ancient Sparta lie where most scholars put them, and their houses are laid out by chance in "
    "loose groups. The walls and lanes of Mystras follow OpenStreetMap, and its houses fill the ground between them by rule. Old roads run along today's "
    "roads and lanes, chosen as the easiest way between two places. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with "
    "those that programs drew from satellite pictures; they take their year from hand-drawn outlines of the town or from the growth of the built-up "
    "ground since 1975, and their height from the floors that the map knows or by estimate. Trees before today are laid out by chance."
)
UNCERTAINTY = (
    "Where the houses of ancient Sparta stood is not known, and hardly any has been found from before the Roman age, so every one of them is a guess, and "
    "so is how many there were. The lines of the palisade, of the wall of Nabis and of most of the late wall can be wrong by hundreds of metres. "
    "The Persian Stoa, the council house and the agora have no certain place. The throne of Apollo and the bronze house of Athena are known "
    "from a few stones and from what Pausanias wrote 600 years later. How full Mystras was in each century, and which of its ruins stood when, is an estimate. "
    "Magoula's older houses are a guess. Nearly every house before about 1975 is an estimate. The rivers keep today's "
    "courses in every age, though the Eurotas has moved. The ground is estimated from a model of the surface with cells of 30 metres, so small cliffs "
    "and terraces are missing."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def sparta(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SPARTA):
        return [_sparta(record, data_dir, data_dir / "web" / release)]


def water(features: list[Feature], inland: list, geography: dict) -> Waters:
    """The rivers and ponds of today, which the map keeps for every age."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return Waters(_whole([*inland, *beds(features, geography["rivers"]).values()]).intersection(window), [])


def streams(features: list[Feature], geography: dict) -> list[dict]:
    """The streams too narrow for the map's water, as strips of water in their beds."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    found = [(f.id, place.plane(f.shape).intersection(window)) for f in features if f.id in geography["streams"] and f.shape.geom_type == "LineString"]
    if missing := set(geography["streams"]) - {name for name, _ in found}:
        raise ValueError(f"no stream {', '.join(sorted(missing))} in the map")
    return [strip(line, geography["streams"][name], "water", place.here().first, place.NOW) for name, shape in found for line in shapely.get_parts(shape) if line.length > 5]


def old_lanes(features: list[Feature], geography: dict) -> list[dict]:
    """The lanes of Mystras, which are paths between its ruins now."""
    town, start = place.area(geography["lanes"]["area"]), place.year(geography["lanes"]["from"])
    shapes = [(PATHS[f.tags["highway"]], place.plane(f.shape).intersection(town)) for f in features if f.tags.get("highway") in PATHS and f.shape.geom_type == "LineString"]
    return [strip(line, width, "stone", start, place.NOW) for width, shape in shapes for line in shapely.get_parts(shape) if line.geom_type == "LineString" and line.length > 6]


def draped(ways: list[dict], land: list) -> list[dict]:
    """Today's roads with more points beside the landmarks, where the ground was made level, so that no part of them lies below it."""
    near = shapely.union_all([shape.buffer(45) for shape in land])
    shapely.prepare(near)
    return [{**way, "points": np.round(shapely.get_coordinates(shapely.segmentize(line, 6 if near.intersects(line) else 30)), 1).tolist()}
            for way in ways for line in [shapely.LineString(way["points"])]]


def strip(line: shapely.LineString, width: float, surface: str, start: int, end: int) -> dict:
    return {"from": start, "to": end, "width": width, "surface": surface, "points": np.round(shapely.get_coordinates(line.simplify(0.8).segmentize(EVERY)), 1).tolist()}


def whole_hill(heights: ground.Ground, entries: list[dict]) -> ground.Ground:
    """The acropolis before the theatre was cut into it: a smooth slope between the heights around the theatre."""
    entry = next(e for e in entries if e["id"] == "theatre")
    x0, y0 = place.spot(entry["at"])
    reach = entry["shape"]["diameter"] / 2 + 6
    turns = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ring = np.concatenate([np.column_stack([np.cos(turns), np.sin(turns)]) * r for r in (reach, reach + 14)])
    slope = RBFInterpolator(ring * 0.01, heights.at(x0 + ring[:, 0], y0 + ring[:, 1]), kernel="thin_plate_spline", smoothing=0.05)
    grids = []
    for grid, half, middle in ((heights.all, place.HALF, (0.0, 0.0)), (heights.inner, place.INNER, heights.fine)):
        out = grid.copy()
        x, y = ground.centres(half, grid.shape[0], middle)
        away = np.hypot(x - x0, y - y0)
        near = away < reach + 14
        inside = np.clip((reach + 14 - away[near]) / 14, 0, 1)
        out[near] = grid[near] * (1 - inside) + slope(np.column_stack([x[near] - x0, y[near] - y0]) * 0.01) * inside
        grids.append(out)
    return ground.Ground(*grids, heights.fine)


def in_theatre(taken: list, entries: list[dict]) -> list:
    """The landmarks' land, but for the floor and the stage of the theatre in the centuries when people lived in it."""
    entry = next(e for e in entries if e["id"] == "theatre")
    x, y = place.spot(entry["at"])
    floor = shapely.Point(x, y).buffer(entry["shape"]["orchestra"] / 2 + 1).union(place.rectangle(x - 4, y - 24, 60, 24, entry["turn"]))
    homes = [(place.year(a), place.year(b)) for a, b, look, *_ in entry["phases"] if look == "grass" and place.year(a) < 1300]
    return [(shape.difference(floor) if (start, end) in homes and shape.contains(shapely.Point(x, y)) else shape, start, end) for shape, start, end in taken]


def _sparta(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    waters = water(features, inland, geography)
    wet = Wet(waters)
    grown = shapely.union_all([place.area(a) for a in geography["later"][-1]["areas"]])
    heights = bare(surface, shapely.Polygon(), grown)
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = seated(heights, floors)
    # Until the theatre was built its hill had no hollow.
    old = whole_hill(heights, entries)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    before, *_ = landmarks.landmarks([e for e in entries if e["id"] in ON_THE_HILL], features, old)
    marks = [next((b for b in before if b["id"] == m["id"]), m) for m in marks]
    for name, grid in (("ground", heights.all), ("inner", heights.inner), ("ground-old", old.all), ("inner-old", old.inner)):
        ground.write_heights(folder / f"{name}.webp", grid)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    lines = landmarks.lines(geography, features, heights, waters.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    brooks, paths = streams(features, geography), old_lanes(features, geography)
    lines_of = lambda ways, more: shapely.union_all([shapely.LineString(w["points"]).buffer(w["width"] / 2 + more) for w in ways])  # noqa: E731
    beside = lines_of(brooks, 2)
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    earlier_houses = fabric.towns(geography, lines_of(paths, 0.5).union(beside), heights)
    country = fabric.countryside(waters.today.union(beside), geography, heights)
    made = on_land(landmarks.cleared([*earlier_houses, *country, *villages(standing, geography)], [*in_theatre(taken, entries), *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    tree = cKDTree(middles)
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), tree, starts, rail_from=1900, old_from=1930, motorways_from=2010,
                       water=waters.today.buffer(-3), tolerance=1.5, earliest=1930)
    shut = shapely.union_all([waters.today.buffer(-3), place.area(geography["lanes"]["area"])])
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] != "laconian"] + [grown])
    ways = [*city.streets(geography["streets"], every=EVERY), *paths, *draped([*lanes(features, tree, starts, shut), *roads], [shape for shape, *_ in taken])]
    planted, stands = trees.plant(features, green, waters, [shapely.LineString(b["points"]) for b in brooks], houses + city.taken_land(taken), standing, town, [shapely.LineString(w["points"]).buffer(w["width"] / 2 + 3) for w in ways if w["to"] == place.NOW], heights)
    planted = outside(planted, [(lines_of([way], 1.2), way["from"], way["to"]) for way in ways if way["surface"] != "asphalt"])
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    theatre = place.year(next(e for e in entries if e["id"] == "theatre")["phases"][0][0])
    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "ground_before": [{"until": theatre, "path": f"{record.id}/ground-old.webp", "inner": f"{record.id}/inner-old.webp"}],
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*brooks, *ways],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Sparta", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(earlier_houses):,} older), {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": sparta}
