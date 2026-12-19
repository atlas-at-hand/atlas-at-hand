"""The city of Kyiv, from the villages on the hills above the Dnieper to today, for the map close up (atlas/derivations/city).

Kyiv is built the way Moscow is, with Moscow's code: the landmarks' dates and sizes, the ramparts, the edge of the town
through time, the fires, the Pochaina and the villages are written by hand in content/kyiv. Today's houses come from
OpenStreetMap with their years from the map, from rules or from satellites (modern.py), and the houses before them
stand along today's streets (moscow/fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.kyiv import modern
from atlas.derivations.moscow import _heights, _walls, bridges, churches, fabric, trees, waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_ukraine
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_ukraine.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The hills above the Dnieper", "until": 500}]
# Houses change with the Mongols' siege, the Crimean Tatars' raid and the fire of Podil.
TURNS = (1240, 1482, 1811)
# The churches of Kyiv are Orthodox of the Ukrainian and of the Moscow church, and Greek Catholic.
FAITHS = ("orthodox", "ukrainian_orthodox", "russian_orthodox", "ukrainian_greek_catholic")

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines, and many their floors and years, from OpenStreetMap. "
    "Where it gives no year, a house takes one from the growth of the built-up ground that satellites saw since 1975, or from rules for its "
    "floors and its part of the town. Houses before today's stand along today's streets from the year that the town reached a place, which is "
    "drawn by hand for ten dates, with gaps for yards. Sheds and wings stand in the yards, and the rest of each yard is a garden with trees. "
    "The great fires and the destruction of 1941 end the houses in their areas. Before the 14th century, in the princes' towns on the hills and "
    "in the villages, houses are laid out by rule. The ramparts and the Pochaina are drawn by hand from general knowledge of published maps."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas of "
    "the fires. Many of today's houses have no year in the map, so theirs come from rules and satellites and can be wrong by decades. Streets "
    "that are gone are missing, and today's streets stand for older ones, which in Podil before 1811 ran otherwise. The line of Yaroslav's "
    "ramparts follows today's streets named for them and published plans, and can be wrong by tens of metres. Lesser churches have their true "
    "place and size, but an estimated year and look, and keep their domes in the Soviet years, when many were closed or pulled down. The ground "
    "is today's, estimated from a model of roofs and treetops. The sand that raised the left bank in the 1960s to 1980s is not taken away "
    "before then."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def kyiv(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.KYIV):
        return [_kyiv(record, data_dir, data_dir / "web" / release)]


def _kyiv(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_ukraine.SOURCE_ID, osm_ukraine.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    lakes, green, fields = city.land(features)
    river, water = waters.today(features, lakes)
    ages = waters.waters(geography, water, waters.dug(geography, features))
    dry = waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)

    heights = _heights(data_dir, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, river)
    lines += bridges.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e})
    old = place.area(geography["old"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, faiths=FAITHS)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"] if "points" in s)])
    cut = new_streets(geography["opened"], features)
    late = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["from"]) > 1900])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000]).difference(late)
    old_houses, yards = fabric.lined(features, geography, closed, open_, dry)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    early = fabric.early(geography, closed, dry, turns=TURNS[:1])
    # Many villages lay where the town grew later, so they stand until the town's houses or today's take their place.
    around = fabric.villages(geography["villages"], closed, dry, turns=TURNS)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1870, old_from=1880, motorways_from=1965, water=water.buffer(-3), tolerance=2.0)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 10) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 9000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets([s for s in geography["streets"] if "points" in s], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Kyiv", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": kyiv}
