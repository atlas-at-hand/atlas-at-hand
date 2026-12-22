"""The city of Bukhara, from a settlement by a branch of the Zarafshan to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the canal and the quarters through time are written by hand in content/bukhara. The
canals come from damascus/river.py. The houses before ours, the pools of the quarters, the villages and the orchards of the
oasis are laid out as Samarkand's (samarkand/fabric.py and trees.py), with Bukhara's own bazaars, turns and years from its
geography. Today's houses are in modern.py.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.bukhara import modern
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.damascus import river
from atlas.derivations.samarkand import fabric, mosques, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_uzbekistan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_uzbekistan.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's city.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach today.
OLD_YEARS = (-510, 10)
# The water lies this many metres below its banks.
BELOW = 1.5
# The quarters by the Registan and the Ark burned when the city was taken, so no house there is older than the fire.
FIRE, BURNED = 1920, ("Ark", "Quarters burned in 1920")
# The top of the Ark's mound in metres above the sea, almost 20 above the Registan. Satellites blur its edges.
ARK = 246.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, on their outlines in OpenStreetMap. Where only the place "
    "or a description is known, the rest is a plain reconstruction. Today's houses are OpenStreetMap's outlines where it has them, and elsewhere "
    "they are laid out by rule on lots between today's streets, as dense and as high as satellites saw each hectare. Their years come from the "
    "growth of the built-up ground since 1975 or from hand-drawn outlines of the older city. Earlier houses are laid out by rule, as many in each "
    "century as a quarter is thought to have had, wall to wall around courts in blocks between today's lanes, and whole patches of a quarter fill "
    "or empty together. The wall of the 16th century runs through its eleven gates, whose places are recorded, and along the stretches that "
    "stand. The inner city, the outer wall of the 9th century, the earth wall of the Timurids, the lands of Juybar and the villages are drawn by hand. The Ark "
    "stands on its mound at all dates, made level at 246 metres above the sea. The Shahrud is today's canal, and its lost course in the west of the city "
    "is drawn by hand. The other canals are today's, at all dates. The pools of the quarters are placed by rule, about as many as a report of 1925 counts. "
    "The orchards of the oasis are laid out by chance over the watered land, with the trees further apart and larger than in a real orchard, so that "
    "there are fewer to draw. Villages are houses along a few winding lanes, each with a walled garden behind it."
)
UNCERTAINTY = (
    "How much of the city was built on in each century is an estimate, and so are the lines of every wall but that of the 16th century, which is itself "
    "drawn by hand between its gates. The outer wall of the 9th century is a guess that encloses the area given for it. The streets are drawn along today's "
    "streets between the gates and the trading domes. Buildings that are gone, such as those on the Registan and in the Ark before 1920, stand near their true place with "
    "an estimated plan. The mound of the Ark grew over many centuries but has one height here. The quarters that burned in 1920 are counted, but "
    "their outline is an estimate. No ordinary house, orchard or pool here is evidence of one in that place, and the years and heights of most houses are estimates. Villages stand "
    "where places of the same name are today, but how large each was and when it began are guesses. The oasis has been watered for more than two "
    "thousand years, but not each of today's canals is old. The ground is today's, estimated from a model of roofs, and can be wrong by several metres. "
    "Lesser mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def bukhara(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BUKHARA):
        return [_bukhara(record, data_dir, data_dir / "web" / release)]


def ark(entries: list[dict]) -> shapely.Polygon:
    """The outline of the Ark's walls."""
    return place.area(next(e["shape"]["trace"] for e in entries if e["id"] == "ark"))


def burned(houses: list[Building], geography: dict) -> list[Building]:
    """The houses with the fire of 1920: in the quarters that burned, what stood ends with it and what is there today came later."""
    area = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["name"] in BURNED])
    shapely.prepare(area)
    out = []
    for b in houses:
        if b.start >= FIRE or b.end <= FIRE or not area.contains(b.shape.centroid):
            out.append(b)
        elif b.end >= place.NOW:
            out.append(replace(b, start=FIRE + 4 + b.seed % 40))
        else:
            out.append(replace(b, end=FIRE))
    return out


def _heights(data_dir: Path, water: shapely.Geometry, mound: shapely.Polygon) -> ground.Ground:
    """The bare ground, with the canals a little below their banks and the Ark's mound level up to its walls.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    bare = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    # The walls hold the mound, so the ground drops behind them.
    return ground.levelled(ground.Ground(*grids), [(mound.buffer(-3.0), ARK)], margin=2.0)


def _canals(features: list, geography: dict, valley: shapely.Geometry) -> list:
    """The canals that water the oasis, as lines, for the trees along them."""
    out = [place.line(c["points"]) for c in geography["river"]["canals"]]
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("canal", "ditch", "stream", "river") and not f.tags.get("tunnel"):
            line = place.plane(f.shape)
            if line.length > 150 and valley.intersects(line):
                out.append(line)
    return out


def _bukhara(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_uzbekistan.SOURCE_ID, osm_uzbekistan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    running, piped, water = river.today(features, inland, geography["river"])
    waters = river.waters(geography, running, piped, water)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    valley = place.area(geography["valley"]).intersection(window)
    dry = Dry(waters)
    mound = ark(entries)
    heights = _heights(data_dir, running, mound)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    # No house leans on the walls of the Ark, inside or outside.
    taken.append((mound.buffer(9).difference(mound.buffer(-5)), place.here().first, place.NOW))
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    wet = shapely.prepared.prep(running.buffer(-2))
    known = {e["osm"] for e in entries if "osm" in e}
    rows = [r for r in modern.mapped(features, known, old) if not wet.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    # The Ark's courts lie bare today, but for its museums.
    closed_now = shapely.union_all([sites, water, mound, *(shape for shape, _, end in [*squares, *strips] if end >= place.NOW),
                                    *(place.area(g["area"]) for g in geography["gardens"] if place.year(g["to"]) >= place.NOW)])
    rows += modern.laid_out(features, rows, closed_now, data_dir)
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns, lost = fabric.towns(geography, features, dry, closed)
    village = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"] if t["name"] != "Suburbs")]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    # The pools of the quarters, each with the ground around it kept open while it was there.
    free = shapely.union_all([closed, mound, *(shape for shape, _, _ in [*taken, *squares, *strips])])
    found, beside = fabric.pools(geography, place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Old city")).difference(free))
    small += [{"at": [round(x, 1), round(y, 1), round(float(heights.at(x, y)[0]), 1)], "turn": 0, "shape": {"kind": "basin", "width": round(side, 1), "depth": round(side, 1), "height": 0.5},
               "phases": [{"from": first, "to": last, "look": "whole"}]} for x, y, side, first, last in found]
    open_ = [(place.rectangle(x, y, side + 14, side + 14, 0), first, last) for x, y, side, first, last in found]
    before = landmarks.cleared([*towns, *village.houses, *village.walls, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips, *open_])
    standing, before = burned(standing, geography), burned(before, geography)
    before += fabric.ruins(geography, before, dry)
    houses = [*standing, *landmarks.replaced(before, standing)]
    # The crowded mound of the Ark had no grass between its houses, and nor had the old city when its houses were built anew.
    ground.write_cover(folder / "cover.webp", houses, [*paved, (mound, place.here().first, place.NOW), (old, 1860, place.NOW)], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])
    # What burned lay bare before houses or the park took it.
    wild = [(place.area(t["area"]), *(place.year(y) for y in t["ruins"])) for t in geography["towns"] if "ruins" in t]

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1888, old_from=1930, motorways_from=1985,
                       water=running.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 10) for r in roads if r["width"] >= 11 and r["from"] < 1980 and np.hypot(*r["points"][0][:2]) < 6000]
    # The low walls around the village gardens hold trees, so they do not keep the trees out.
    walls = {id(h) for h in houses if h.kind == "mudbrick" and h.height < fabric.GARDEN_WALL and h.shape.interiors}
    planted = trees.plant(green, geography, valley, waters, [h for h in houses if id(h) not in walls] + city.taken_land(taken), _canals(features, geography, valley), avenues, lost,
                          shapely.Polygon(), wild, village.gardens, beside)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Bukhara", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small) - len(found)} lesser mosques, {len(found)} pools, {len(tiles)} tiles")
    return product


STEPS = {"city": bukhara}
