"""The city of Isfahan, from the Sasanian town of Jay to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the gardens and the quarters through time are written by hand in
content/isfahan. The river is in river.py, the houses before ours and the towers for pigeons in fabric.py, and today's
houses in modern.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import (
    ground,
    landmarks,
    lots,
    place,
    shores,
    terrain,
    today,
)
from atlas.derivations.city.buildings import write
from atlas.derivations.isfahan import fabric, modern, mosques, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iran
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iran.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from their first year to the last of their quarter, with the codes of
# the older cover. The old city's houses lasted into the 20th century.
LATER = 1900
# The codes of the older cover start in 280 and have steps of 7 years, to reach past 1900.
OLD_YEARS = (280, 7)
# The old city's lots hold houses of up to ten ages, so the cover looks at more neighbours than elsewhere.
NEIGHBOURS = 100

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's streets and the outlines of about 13,000 buildings are OpenStreetMap's. OpenStreetMap maps "
    "only a small part of the city's houses, and no other open map of them was found, so where it has none, houses are laid out by rule on "
    "lots between today's streets: as many as the built-up share of each hectare that satellites saw, as high as their mean height in 2018, "
    "and from the year in which the built-up ground grew there, or from hand-drawn outlines of the older city. Earlier houses are laid out by "
    "rule, as many in each century as a quarter is thought to have had, with gardens and orchards between them that grow more common away "
    "from the bazaar, and trees in many of their courts. Walls, gardens, streets and quarters of the past are drawn by hand, "
    "after the plans of Pascal Coste (1840) and Seyyed Reza Khan (1924) where these show them."
)
UNCERTAINTY = (
    "Most of today's houses are made up. Their places follow today's streets and their number and height what satellites saw, but no single "
    "one is evidence of a house in that place. No single house before 1950 is either, and where the gardens and orchards lay between them is a guess. Where Jay and Yahudiyya lay is known roughly, and their "
    "walls, the Buyid and Seljuk walls, the old square and the quarters of each age are drawn by hand and can be wrong by hundreds of metres. "
    "The Safavid palaces and gardens are placed after what stands and after old plans, and their outlines are estimates. "
    "The river's bed is today's at all dates. It is drawn flowing before 2000, though in dry summers it may have run low before then too, and "
    "dry since, but for a few weeks in some springs. The towers for pigeons stand where OpenStreetMap maps them, and the others are placed by "
    "chance near the villages. There were far more of them. Villages stand where neighbourhoods of the same name are today, but how large each "
    "was and when it began are guesses. The ground is today's, estimated from a model of roofs, and can be wrong by several metres. Lesser "
    "mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def isfahan(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ISFAHAN):
        return [_isfahan(record, data_dir, data_dir / "web" / release)]


def _canals(features, valley) -> list[tuple]:
    """The canals that water the plain, the madis, as lines with their years."""
    out = []
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("canal", "ditch", "stream") and not f.tags.get("tunnel"):
            line = place.plane(f.shape)
            if line.length > 150 and valley.intersects(line):
                out.append((line, 1100, place.NOW))
    return out


def _replaced(old: list, new: list) -> list:
    """Houses of an earlier city end when a later one takes a fair part of their ground.

    Unlike landmarks.replaced, a corner of a house that stands since 1800 does not end the old house beside it, which
    would empty the old city long before its houses were rebuilt.
    """
    tree = shapely.STRtree([b.shape for b in new])
    building, other = tree.query([b.shape for b in old], predicate="intersects")
    shared = shapely.area(shapely.intersection(np.array([old[i].shape for i in building]), np.array([new[j].shape for j in other])))
    big = shared > 0.25 * np.array([min(old[i].shape.area, new[j].shape.area) for i, j in zip(building, other, strict=True)])
    ends = np.full(len(old), place.NOW)
    np.minimum.at(ends, building[big], np.array([b.start for b in new])[other[big]])
    out = []
    for b, end in zip(old, ends.tolist(), strict=True):
        b.end = min(b.end, end)
        if b.end - b.start >= 4:
            out.append(b)
    return out


def _isfahan(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iran.SOURCE_ID, osm_iran.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    bed = river.bed(features, geography)
    waters, ponds = river.waters(geography, bed, inland)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    hills = shapely.union_all([place.area(points) for points in geography["hills"]])
    plain = rough(place.area(geography["valley"]), 120, 900).difference(hills).intersection(window)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = river.sunk(surface, terrain.bare(surface, shapely.Polygon()), bed)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, bed)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 0.5), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    rows = [r for r in rows if r.name not in drawn]
    now_taken = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    closed_now = shapely.union_all([modern.open_ground(features), bed.buffer(5), ponds, now_taken, *(r.shape.buffer(1.5) for r in rows)])
    made = modern.made_up(modern.blocks(features, closed_now), data_dir)
    standing = landmarks.cleared(modern.dated(made, rows, data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns, orchards = fabric.towns(geography, features, bed, closed)
    villages = fabric.villages(geography, bed, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips])
    houses = [*standing, *_replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS, neighbours=NEIGHBOURS)
    # The plain is watered by the river's canals and the qanats, and what lies beyond is desert. The bed is sand when dry.
    valley = plain.difference(bed.buffer(4))
    ground.write_land(folder / "land.webp", [waters.today if not waters.today.is_empty else shapely.Point(0, 0).buffer(0.1)], [s for s, _ in green],
                      cairo_modern.fields(valley, bed, standing), valley=[valley])

    near = shapely.union_all([*(place.area(t["area"]).buffer(150) for t in geography["towns"]), old])
    known = [place.plane(f.shape).centroid.coords[0] for f in features if f.tags.get("man_made") == "dovecote" or f.tags.get("building") == "dovecote"]
    small += fabric.dovecotes(geography, bed, near, [p for p in known if max(abs(p[0]), abs(p[1])) < place.HALF], heights)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1960, old_from=1935, motorways_from=1990, water=bed.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1935) + 8) for r in roads if r["width"] >= 11 and r["from"] < 1975 and np.hypot(*r["points"][0][:2]) < 6000]
    planted = trees.plant(green, avenues, geography, valley, bed, _canals(features, valley), houses + city.taken_land(taken), orchards)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], bed), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Isfahan", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser buildings, {len(tiles)} tiles")
    return product


STEPS = {"city": isfahan}
