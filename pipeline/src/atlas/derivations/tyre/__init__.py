"""The city of Tyre, from the first town on the island to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores of each age and the quarters through time are written by hand in content/tyre. The sea of each age is
made as at Alexandria (alexandria/waters.py): an island until Alexander's mole of 332 BCE, and then an isthmus that sand made ever wider. The houses before
today's are in fabric.py, today's in modern.py and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria import waters
from atlas.derivations.antioch.modern import _rows as rows_of
from atlas.derivations.baghdad import mosques
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.fabric import hamlets
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.tyre import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_lebanon
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_lebanon.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Sur", "until": -333}, {"name": "Tyros", "until": -65}, {"name": "Tyrus", "until": 639}, {"name": "Sur", "until": 1123}]
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later is the modern city.
LATER = 1930
# The codes of the older cover start before the first year and have steps of 19 years, so that they reach LATER.
OLD_YEARS = (-2760, 19)
# Mecca lies to the south-southeast, so the front of a mosque looks this way.
FRONT = 338.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only a mention by an ancient writer is known, the building is a "
    "plain reconstruction. The excavated ruins lie where OpenStreetMap has them. The shores of each age are today's with changes drawn by hand: the island and "
    "its two harbours follow the schematic maps of de Graauw, Brocard and Goiran (2024), which rest on drilled cores, and the mole and the width of the isthmus follow "
    "the ancient writers and the same study. Houses before today's are laid out by rule, on the island in small blocks and later between the lanes of today's old "
    "town, as many in each century as a quarter is thought to have had. Those that ended in a siege or an earthquake leave low heaps for some years. Today's "
    "buildings are the outlines of OpenStreetMap. They take their height from "
    "the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of "
    "the older town and the camps. Trees are laid out by chance."
)
UNCERTAINTY = (
    "No old map of the island exists. Its outline before 332 BCE is an estimate that can be wrong by a hundred metres and more. How much of it has sunk is "
    "debated: the map shows a strip in the south and west as land until about 551, though it may have gone under earlier and bit by bit. The southern, "
    "Egyptian harbour has been sought for two centuries. The map puts it behind the breakwater found in 2019, which is one proposal among several. The course "
    "of Alexander's mole, the speed at which the isthmus grew and the line of the walls are estimates. The Phoenician temples and palaces were never found, "
    "and where they stood is a guess after ancient writers. The mainland town, Ushu or Palaetyrus, is drawn at Tell Rashidieh, where most scholars look for it. No "
    "house before 1950 is evidence of one in that place. Buildings that the wars of 2006, 2024 and 2026 destroyed are known here only in a few cases, so some that the "
    "map shows may be gone. The ground is today's at all dates, estimated from a model of the surface, and can be wrong by several metres: the ancient ruins at "
    "al-Bass lie three metres and more under it."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def tyre(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TYRE):
        return [_tyre(record, data_dir, data_dir / "web" / release)]


def _tyre(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_lebanon.SOURCE_ID, osm_lebanon.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, surface)
    _, water = waters.today(features, inland, sea)
    changes = waters.Changes(water, geography["shores"])
    ages = changes.waters()
    wet = waters.Wet(ages)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    heights = waters.raised(terrain.bare(surface, water), changes.sunk())

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, old)
    open_water = shapely.prepared.prep(water.buffer(-2))
    rows = [r for r in rows if not open_water.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2022])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites, front=FRONT, minaret="syrian", oldest=1760, tiled=0.05)
    taken += small_land
    present = modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography)
    standing = waters.on_land(landmarks.cleared(present, [*taken, *squares, *strips]), wet)

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    built = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    away = shapely.union_all([built.buffer(150), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 150) for v in geography["villages"])])
    plain = place.area(geography["valley"]).difference(water)
    tents = fabric.tents(geography, shapely.union_all([shape for shape, _, end in taken if end > 1950]), rows_of)
    made = [*fabric.towns(geography, features, wet, closed), *fabric.villages(geography, wet, closed.union(built)),
            *waters.on_land(hamlets(plain, away, NoRiver(), 12, fabric.HAMLETS), wet), *tents]
    before = landmarks.replaced(landmarks.cleared(made, [*taken, *squares, *strips]), standing)
    houses = [*standing, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    earlier = waters.write(folder, ages, ([water], [s for s, _ in green], [*fields, *cairo_modern.fields(plain, water, present)]))

    last = [b for b in standing if b.end == place.NOW]
    middles, starts = np.array([b.shape.centroid.coords[0] for b in last]), np.array([b.start for b in last])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1942, old_from=1770, motorways_from=2008,
                       water=water.buffer(-3), tolerance=1.5, earliest=1900)
    for road in roads:
        # A road on ground that was sea came after the ground.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if dry := wet.since(middle.x, middle.y):
            road["from"] = max(road["from"], dry + 2)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1995 and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, ages, away, houses + city.taken_land(taken), present, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"]), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Tyre", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(last):,} houses of today, {len(before):,} by rule, {len(tents):,} tents, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser mosques, {len(tiles)} tiles")
    return product


class NoRiver:
    """For the groups of farms, which wait for the land in waters.on_land instead."""

    def since(self, _at: shapely.Point) -> None:
        return None


STEPS = {"city": tyre}
