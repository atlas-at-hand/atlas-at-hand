"""Havana, from the villages of the Taíno around the bay to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the land won from the sea, the quarters, villages, walls and roads through time are
written by hand in content/havana. The water of each age is in water.py, the houses before ours in fabric.py, today's in
modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.havana import fabric, modern, trees, water
from atlas.derivations.hue.water import ages
from atlas.derivations.lima.water import sea_level
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, microsoft_buildings, osm_cuba
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_cuba.SOURCE_ID, microsoft_buildings.HAVANA, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Guaicanamar", "until": 1514}, {"name": "Puerto de Carenas", "until": 1519}, {"name": "San Cristóbal de La Habana", "until": 1700}]
# Houses from before the Spanish belong to the villages. What was built later still stands or grew into today's city.
LATER = 1519
OLD_YEARS = (990, 3)
# Farms and sugar mills over the country, until the city reached them: the years in which they began and ended, how many
# there were, and the length of their sides in metres. How many is a guess.
FARMS = (((1580, 1720, 1800, 1900), 150, (9, 18)), ((1720, 1840, 1890, 1960), 330, (10, 26)), ((1880, 1930, 1960, 2010), 300, (8, 16)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest "
    "is a plain reconstruction. The ground is estimated from Copernicus's model of the surface at 30 metres, with the sea at 0. Today's buildings "
    "are OpenStreetMap's outlines. Where it has none, above all in Regla, Guanabacoa, San Miguel del Padrón and the south, they are outlines that "
    "Microsoft's programs drew from pictures taken from above between 2014 and 2024, with rows of joined houses cut into lots. Where satellites see built ground and neither has a house near, "
    "houses are laid out by rule between today's streets, as dense as satellites saw each hectare. All take their height from the mean of their hectare, as satellites measured it in 2018, where the map has no "
    "number of floors. Small houses of the suburbs get one or two floors, because that mean counts blocks of flats too. Their years are estimates: by a rule for each part of the city that was full "
    "before 1960, from hand-drawn outlines of the growing city elsewhere, and from the growth of the built-up ground since 1975. Earlier houses are "
    "laid out by rule between today's streets, as many in each age as a quarter is thought to have had: huts of palm leaves in the villages of the "
    "Taíno and in the first Spanish town, and houses around patios after them. The old shore, the walls, the first roads and the first railway are "
    "drawn by hand."
)
UNCERTAINTY = (
    "No single house before 1950, and none of those laid out by rule today, is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "Nobody checked Microsoft's outlines one by one: its programs missed about a quarter of the houses it tested in the Caribbean and joined some that share walls. The "
    "places and sizes of the villages before the Spanish are guesses, since little of them has been dug up. How full each quarter was in each "
    "century is an estimate, as are the trace of the city walls between the pieces that stand, the course of the Zanja Real, the shore before the "
    "wharves and the Malecón, and the lines of the country roads. The ground is today's, estimated from a model of roofs, and can be wrong by "
    "several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); building outlines by Microsoft (CDLA Permissive 2.0, https://cdla.dev/permissive-2-0/), changed; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def havana(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HAVANA):
        return [_havana(record, data_dir, data_dir / "web" / release)]


def outlined(features: list[Feature], geography: dict):
    """The shape of an entry: OpenStreetMap's outline where it names one with `osm`, else its hand-drawn `area`."""
    wanted = {e["osm"] for key in ("squares", "gardens") for e in geography[key] if "osm" in e}
    found = {f.id: shapely.make_valid(place.plane(f.shape)) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - found.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    return lambda entry: found[entry["osm"]] if "osm" in entry else place.area(entry["area"])


def corners(shape) -> list[list[float]]:
    """An outline as hand-written [latitude, longitude] corners."""
    part = max(place.polygons(shape), key=lambda p: p.area)
    lon, lat = place.to_globe(*np.array(part.exterior.coords)[:-1].T)
    return [[float(a), float(b)] for a, b in zip(lat, lon, strict=True)]


def calzadas(features: list[Feature], entries: list[dict]) -> list[dict]:
    """The old roads out of the city along today's streets of the same names: earth, then stone from their `stone` year,
    until the asphalt of today's roads."""
    out = []
    for entry in entries:
        names, near = set(entry["names"]), place.area(entry["within"]) if "within" in entry else None
        found = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") and f.tags.get("name") in names]
        if not found:
            raise ValueError(f"OpenStreetMap has no street {', '.join(sorted(names))}")
        whole = shapely.line_merge(shapely.union_all(found))
        if near is not None:
            whole = whole.intersection(near)
        first, paved = place.year(entry["from"]), place.year(entry["stone"])
        for piece in shapely.get_parts(whole):
            if piece.geom_type != "LineString" or piece.length < 20:
                continue
            points = np.round(np.array(piece.simplify(1.5).coords), 1).tolist()
            out += [{"from": first, "to": paved, "width": 6, "surface": "earth", "points": points},
                    {"from": paved, "to": 1925, "width": 9, "surface": "stone", "points": points}]
    return out


def _havana(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_cuba.SOURCE_ID, osm_cuba.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    sea = shores.sea(features, inland, surface)
    whole = water.today(sea, inland)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(whole)) if part.area > 300]
    heights = sea_level(terrain.bare(surface, sea), sea)
    made = water.changes(geography, features, whole, sea)
    waters = ages(whole, made, [])
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    shape_of = outlined(features, geography)
    squares = [(shape_of(s), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, whole)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = today.outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    shut = shapely.union_all([whole.buffer(4), *(shape for shape, _ in green), *(shape for shape, _, to in squares if to >= place.NOW), *(shape for shape, *_ in taken)])
    mapped = len(rows)
    land = modern.unmapped_land(features, shut, geography)
    rows += modern.traced(rows, land, data_dir)
    drawn = len(rows) - mapped
    ruled = modern.laid_out(features, rows, land, data_dir)
    rows += ruled
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, made), [*taken, *squares, *strips])

    wet = shapely.union_all([whole, *(c.shape for c in made if c.wet)]).buffer(4)
    closed = shapely.union_all([wet, *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    gardens = [{**g, "shape": shape_of(g)} for g in geography["gardens"]]
    towns = fabric.towns(geography, features, closed, [{**g, "area": corners(g["shape"])} for g in gardens])
    reached = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    villages = fabric.villages(geography, features, closed)
    near = shapely.union_all([reached, *(shapely.Point(place.spot(v["at"])).buffer(max(v["size"]) / 2) for v in geography["villages"])])
    farms = quarters.farms(whole, near, FARMS)
    before = landmarks.cleared([*towns, *villages, *farms], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1863, old_from=1600, motorways_from=1958,
                       water=whole.buffer(-3), tolerance=1.6)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := water.land_since(made, shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 2)
    avenues = [(place.line(a["points"]), place.year(a["from"])) for a in geography["avenues"]]
    shaded = [(place.area(points), *entry["years"]) for entry in geography["shaded"] for points in entry["areas"]]
    planted = trees.plant(green, avenues, gardens, shaded, wet, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], whole), *calzadas(features, geography["calzadas"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Havana", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, from {mapped:,} outlines of OpenStreetMap, {drawn:,} of Microsoft and {len(ruled):,} by rule), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": havana}
