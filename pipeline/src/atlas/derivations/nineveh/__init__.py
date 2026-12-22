"""Nineveh, from the first village to the capital of Assyria and its ruins, and Mosul beside them, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the canal and the quarters of each age are written by hand in content/nineveh. The
river in its old and its new bed is in river.py, the houses before ours in fabric.py, today's in modern.py, and the trees in
trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.baghdad.river import valley as watered
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.nineveh import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iraq
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iraq.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew
# into today's Mosul.
LATER = 1900
# The codes of the older cover start before the first village and have steps of 32 years, so that they reach LATER.
OLD_YEARS = (LATER - 32 * 250, 32)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, the rest is a "
    "plain reconstruction. The walls of Nineveh follow their mounds on a model of the surface and OpenStreetMap, and the gates a plan by Fredarch "
    "(Wikimedia Commons, CC BY-SA 3.0). The palaces and temples on the mound of Kuyunjik lie where OpenStreetMap has them. The wall of Mosul follows the "
    "streets that replaced it, compared with Carsten Niebuhr's plan of 1766. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that Microsoft's programs drew from satellite pictures; they take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. "
    "Earlier houses are laid out by rule, as many in each century as each quarter is thought to have had. Houses that ended when a city was sacked or in "
    "the war of 2016 and 2017 become heaps. Trees are laid out by chance, thickest near the water of their age."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. Nearly all digging at Nineveh was in the palaces, "
    "the temples and some gates, so the lower town, its streets and how many people lived there are estimates, and nothing of the time before Sennacherib "
    "is known well outside the mound. Years before 1000 BCE follow the middle chronology and can be up to a century too early. The Tigris ran beside the "
    "western wall, but its old bed is an estimate and nobody knows when it moved; the map moves it about 300 CE. The canal, the moat outside the east and "
    "the older walls are estimates too. The ground is today's, with its mounds at all dates, estimated from a model of the surface, and can be wrong by "
    "several metres. The mound of Kuyunjik was much lower when the first village stood there. Because the walls stand on the mounds that fell from them, "
    "they are drawn lower than the 16 metres they probably had. Gates can be wrong by 50 metres. Some of Mosul's mosques, shrines and houses have no published "
    "place and are set in the quarter that the texts name. Which houses of the old town fell in 2017, and which were built again, is laid out by chance."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; gates of Nineveh after a plan "
    "by Fredarch (Wikimedia Commons, CC BY-SA 3.0) and buildings on Kuyunjik after one by Zunkir (Wikimedia Commons, CC BY-SA 3.0); heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def nineveh(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.NINEVEH):
        return [_nineveh(record, data_dir, data_dir / "web" / release)]


def _nineveh(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iraq.SOURCE_ID, osm_iraq.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    tigris, water = river.today(features, inland, geography)
    waters, valley = river.waters(features, geography, tigris, water), watered(geography)
    ancient = waters.before(place.year("690 BCE"))
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, tigris), tigris, shapely.Polygon())
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    # The bridges of the Assyrians crossed the moat, and today's cross today's river.
    lines = broken(landmarks.lines(geography, features, heights, shapely.union_all([ancient, water])), geography["broken"])
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    towns = fabric.towns(geography, features, waters, shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]]))
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, shapely.Polygon())
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1930, old_from=1935, motorways_from=1985, water=water.buffer(-3), tolerance=1.5, earliest=1920)
    # A street ends at the water of its own age.
    moved = place.year(geography["river"]["old"]["until"])
    gone = [s for s in geography["streets"] if place.year(s["to"]) <= moved]
    streets = [*city.streets(gone, ancient), *city.streets([s for s in geography["streets"] if s not in gone], water)]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Nineveh and Mosul", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def broken(lines: list[dict], entry: dict) -> list[dict]:
    """The bridges over the Tigris in two spans of years, before the war that broke them and after they were mended."""
    out = []
    for line in lines:
        if line["kind"] == "bridge" and line["name"] in entry["names"]:
            out += [{**line, "to": entry["from"]}, {**line, "from": entry["to"]}]
        else:
            out.append(line)
    return out


STEPS = {"city": nineveh}
