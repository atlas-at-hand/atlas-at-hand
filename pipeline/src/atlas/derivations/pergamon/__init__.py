"""Pergamon, from the village on a rock to Bergama today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the terraces, walls, streets and towns of each age are written by hand in content/pergamon. The ground is
in relief.py, the rivers and the reservoir in water.py, the houses before ours in fabric.py, today's in modern.py, and the trees in
trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Wet, on_land, write as write_waters
from atlas.derivations.city import ground, landmarks, place, quarters, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.delphi.relief import retaining
from atlas.derivations.ephesus.fabric import villages
from atlas.derivations.mycenae.relief import bare
from atlas.derivations.pergamon import fabric, modern, relief, trees, water
from atlas.importers import copernicus_dem, ghsl_built, osm_turkey, pergamon_map
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkey.SOURCE_ID, pergamon_map.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1500
# The codes of the older cover have steps of 10 years from before the first village on.
OLD_YEARS = (-810, 10)
# How far from the middle of the hill the landmarks stand close together on terraces, in metres.
STEEP_SITE = (520, 480, 900)
NAMES = [{"name": "Pergamon", "until": 1345}]
# Country houses of the Greek and Roman city, and of the Ottoman plain: when they began and ended, how many, and the length of their sides.
FARMS = (((-330, -170, 230, 560), 220, (11, 20)), ((1450, 1700, 1850, 1960), 70, (8, 13)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a plain "
    "reconstruction. The ancient buildings, walls, streets and terraces stand where the Digital Map of Pergamon 2.0 of the German Archaeological Institute "
    "has them (CC BY 4.0). Its contour lines, one for every metre, also give the ground of the hill and the town; they carry no heights, so each took "
    "the one that fits it best from the satellites' model of the surface. The terraces are cut into that ground by hand. Today's buildings are the outlines of "
    "Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures; they take their year from hand-drawn outlines of the "
    "town and from the growth of the built-up ground since 1975. Earlier houses are laid out by rule in areas drawn by hand, as many in each century as "
    "each is thought to have had. The houses that fell about 262 and in 716 become heaps. Trees before today are laid out by chance."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. How many people lived here is debated, up to 200,000 in "
    "Roman times. The heights of the terraces can be wrong by a few metres, and those of buildings of which only foundations are left are reconstructions. "
    "The walls between their known stretches, the course of the two Byzantine walls, the grids of streets on the eastern slope and in the plain and the "
    "lanes of the hill are partly guesses. How old the first long wall is, where the library was, whom the altar honoured and which god had the Red Hall "
    "are debated. The rivers keep today's beds in every age and are drawn wider than they are. The bed of the Ketios under today's reservoir has "
    "estimated heights. The ground is today's in every age, so the hill has its terraces before they were built."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; B. Ludwig, D. Stappmanns, "
    "F. Pirson, Digital Map of Pergamon 2.0, German Archaeological Institute, doi:10.34780/fkop9jry (CC BY 4.0), changed; heights produced using Copernicus "
    "WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights "
    "reserved; GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)


def pergamon(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PERGAMON):
        return [_pergamon(record, data_dir, data_dir / "web" / release)]


def grounds(data_dir: Path, geography: dict, features: list) -> tuple[ground.Ground, ground.Ground]:
    """The ground before the dam and today's, both with the terraces of the hill."""
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    lake, dam = (water.outline(features, geography["valley"][key]) for key in ("lake", "dam"))
    low = bare(surface, shapely.Polygon(), shapely.Polygon())
    survey, frame = relief.surveyed(data_dir, surface, lake)
    heights = relief.flattened(relief.laid(low, survey, frame, lake), geography["mounds"])
    before, after = relief.dammed(heights, geography, lake, dam)
    return relief.terraced(before, geography), relief.terraced(after, geography)


def _pergamon(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkey.SOURCE_ID, osm_turkey.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    before, heights = grounds(data_dir, geography, features)
    lake = water.outline(features, geography["valley"]["lake"])
    waters = water.ages(geography, features, inland, lake)
    wet = Wet(waters)
    # Old and new ruins are not parks of trees.
    sites = shapely.union_all([place.area(a) for a in geography["sites"]])
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(sites)) if part.area > 300]
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, before)
    steep = shapely.Point(STEEP_SITE[:2]).buffer(STEEP_SITE[2])
    before, heights = (relief.levelled(g, floors, steep) for g in (before, heights))
    marks, taken, _ = landmarks.landmarks(entries, features, before)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    for name, heights_ in (("ground", heights), ("ground-before", before)):
        ground.write_heights(folder / f"{name}.webp", heights_.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    ground.write_heights(folder / "inner-before.webp", before.inner)
    lines = [*landmarks.lines(geography, features, before, waters.today), *retaining(geography["retaining"], before)]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, sites)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    old = fabric.towns(geography, before, closed)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    countryside = [b for b in quarters.farms(shapely.union_all([waters.today, *(w for _, w in waters.ages)]), town, FARMS) if _slope(before, b) < 0.2]
    made = on_land(landmarks.cleared([*old, *countryside, *villages(standing, sites, geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    # The paved main streets are painted on the ground too, because the slopes hide parts of the strips the map lays on them.
    paving = [(place.line(s["points"]).buffer(s["width"] / 2 + 2), place.year(s["from"]), place.year(s["to"])) for s in geography["streets"] if s.get("surface") == "stone" and s["width"] >= 5]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *paving], later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    village = shapely.prepared.prep(place.area(geography["village"]["area"]))
    roads = today.ways(features, village, cKDTree(middles), starts, rail_from=1880, old_from=1930, motorways_from=1990, water=lake.buffer(-3), tolerance=1.5, earliest=1930)
    streams = shapely.union_all([w for _, w in waters.ages])
    planted = trees.plant(green, trees.orchards(features), waters, houses + city.taken_land(taken), standing, town, steep.buffer(-120), streams, before)
    tiles = write(folder / "tiles", houses, planted, before)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "ground_before": {"until": place.year(geography["valley"]["until"]), "path": f"{record.id}/ground-before.webp", "inner": f"{record.id}/inner-before.webp"},
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*draped(city.streets(geography["streets"])), *roads],
        "quarters": [city.quarter(q, before) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Pergamon", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def draped(ways: list[dict]) -> list[dict]:
    """Streets with a point every few metres on the hill, so that no part of them lies below its terraces. The map itself puts one every 30."""
    site = shapely.Point(STEEP_SITE[:2]).buffer(1500)
    shapely.prepare(site)
    return [{**way, "points": np.round(shapely.get_coordinates(shapely.segmentize(line, 6 if site.intersects(line) else 20)), 1).tolist()}
            for way in ways for line in [shapely.LineString(way["points"])]]


def _slope(heights: ground.Ground, building) -> float:
    x, y = building.shape.centroid.coords[0]
    a, b, c, d = heights.at(np.array([x + 20, x - 20, x, x]), np.array([y, y, y + 20, y - 20]))
    return float(np.hypot(a - b, c - d) / 40)


STEPS = {"city": pergamon}
