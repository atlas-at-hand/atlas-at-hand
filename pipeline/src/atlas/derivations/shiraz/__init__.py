"""The city of Shiraz, from the workers of Persepolis' tablets to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the gardens and the quarters through time are written by hand in content/shiraz. The rivers and
the stream of Rokn al-Dawla come from damascus/river.py. The houses before ours, the pools of the quarters, the villages and
the orchards of the plain are laid out as Samarkand's (samarkand/fabric.py and trees.py), with Shiraz' own bazaars, turns and
years from its geography. Today's houses are in modern.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.damascus import river
from atlas.derivations.isfahan import _replaced
from atlas.derivations.isfahan import modern as isfahan_modern
from atlas.derivations.samarkand import fabric, mosques, trees
from atlas.derivations.shiraz import modern
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iran
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iran.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's city.
LATER = 1920
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach today.
OLD_YEARS = (-510, 10)
# The water lies this many metres below its banks.
BELOW = 1.5
# Streams with a name of their own are kept, and the other ravines of the hills, dry most of the year, are not.
KEPT = ("Soltanabad River",)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, on their outlines in OpenStreetMap. Where only the place "
    "or a description is known, the rest is a plain reconstruction. Today's houses in and around the old city are OpenStreetMap's outlines. It maps few houses elsewhere, so there "
    "they are laid out by rule on lots between today's streets: as many as the built-up share of each hectare that satellites saw, as high as their "
    "mean height in 2018. Hand-drawn outlines of the older city and the growth of the built-up ground say which come first, and the censuses how many stand by each year. Earlier houses are "
    "laid out by rule, as many in each century as a quarter is thought to have had, wall to wall around courts in blocks between today's lanes, "
    "and whole patches of a quarter fill or empty together. The walls are drawn along the streets that ring the old city, through the crossings "
    "that have the names of the six gates. The suburbs, the soldiers' town of 974, the gardens, the stream of Rokn al-Dawla and the villages are drawn by hand. "
    "The Khoshk and the Chenar Rahdar are today's at all dates and always hold water, although they are dry for much of the year. The pools of the quarters are placed by rule. "
    "The orchards of the plain are laid out by chance over the watered land, with the trees further apart and larger than in a real orchard, so that "
    "there are fewer to draw. Villages are houses along a few winding lanes, each with a walled garden behind it."
)
UNCERTAINTY = (
    "How much of the city was built on in each century is an estimate. The first city has not been dug, so its place around the Friday Mosque and its size are guesses, and so are the "
    "places of Adud al-Dawla's palace, library and hospital and of the town for his soldiers. The first wall is drawn on the line of the later one, which itself can be wrong by "
    "a hundred metres. The plans of the great mosques before the 17th century are plain sketches. Outside the old city most of today's houses are made up. Their number and height follow "
    "what satellites saw, but no single one is evidence of a house in that place. No ordinary house before 1950 is either, nor any orchard or pool, and the years and heights of most houses are estimates. Villages stand "
    "where quarters and villages of the same name are today, but how large each was and when it began are guesses. Below the city the river ran in another bed before it was made straight. "
    "The ground is today's, estimated from a model of roofs, and can be wrong by several metres. Lesser mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def shiraz(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SHIRAZ):
        return [_shiraz(record, data_dir, data_dir / "web" / release)]


def ravine(feature) -> bool:
    """A stream bed in the hills that is dry most of the year."""
    return feature.tags.get("waterway") == "stream" and feature.tags.get("name:en") not in KEPT


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    """The bare ground, with the rivers a little below their banks.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    bare = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return ground.Ground(*grids)


def _canals(features: list, geography: dict, valley: shapely.Geometry) -> list:
    """The running water of the plain, as lines, for the trees along it."""
    out = [place.line(c["points"]) for c in geography["river"]["canals"]]
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("canal", "ditch", "river") and not f.tags.get("tunnel"):
            line = place.plane(f.shape)
            if line.length > 150 and valley.intersects(line):
                out.append(line)
    return out


def _shiraz(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = [f for f in city.osm(data_dir, osm_iran.SOURCE_ID, osm_iran.FILE) if not ravine(f)]
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    running, piped, water = river.today(features, inland, geography["river"])
    waters = river.waters(geography, running, piped, water)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    valley = river.valley(geography).intersection(window)
    dry = Dry(waters)
    heights = _heights(data_dir, running)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    wet = shapely.prepared.prep(running.buffer(-2))
    rows = [r for r in isfahan_modern.outlines(features, {e["osm"] for e in entries if "osm" in e}) if not wet.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    now_taken = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    rows = [r for r in rows if r.name not in drawn]
    today_houses = modern.buildings(features, rows, shapely.union_all([water.buffer(4), now_taken]), data_dir, geography)
    standing = landmarks.cleared(today_houses, [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns, lost = fabric.towns(geography, features, dry, closed)
    village = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"] if t["name"] != "Suburbs")]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    # The pools of the quarters, each with the ground around it kept open while it was there.
    free = shapely.union_all([closed, *(shape for shape, _, _ in [*taken, *squares, *strips])])
    found, beside = fabric.pools(geography, place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Old city")).difference(free))
    small += [{"at": [round(x, 1), round(y, 1), round(float(heights.at(x, y)[0]), 1)], "turn": 0, "shape": {"kind": "basin", "width": round(side, 1), "depth": round(side, 1), "height": 0.5},
               "phases": [{"from": first, "to": last, "look": "whole"}]} for x, y, side, first, last in found]
    open_ = [(place.rectangle(x, y, side + 14, side + 14, 0), first, last) for x, y, side, first, last in found]
    before = landmarks.cleared([*towns, *village.houses, *village.walls, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips, *open_])
    before += fabric.ruins(geography, [*before, *standing], dry)
    houses = [*standing, *_replaced(before, standing)]
    # The old city had no grass between its houses when they were built anew.
    ground.write_cover(folder / "cover.webp", houses, [*paved, (old, 1000, place.NOW)], later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])
    # Weeds grow where houses lie in ruins.
    wild = [(place.area(t["area"]), *(place.year(y) for y in t["ruins"])) for t in geography["towns"] if "ruins" in t]

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=2009, old_from=1935, motorways_from=1990,
                       water=running.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1935) + 10) for r in roads if r["width"] >= 11 and r["from"] < 1990 and np.hypot(*r["points"][0][:2]) < 6000]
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
    product = city.publish(root, records, parts, title="Shiraz", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(rows):,} of them mapped), {len(planted):,} trees, {len(marks)} landmarks, {len(small) - len(found)} lesser mosques, {len(found)} pools, {len(tiles)} tiles")
    return product


STEPS = {"city": shiraz}
