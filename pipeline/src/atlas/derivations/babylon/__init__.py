"""Babylon, from the small town of the kings of Akkad to the ruins, and the city of Hillah beside them, for the map close
up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the canals and the quarters of each age are written by hand in
content/babylon. The river in its old and its new bed is in river.py, the houses before ours in fabric.py, today's in
modern.py, and the palms in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.babylon import fabric, modern, river, trees
from atlas.derivations.baghdad.river import valley as watered
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iraq
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iraq.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's Hillah and its villages.
LATER = 1700
# The codes of the older cover start before the first town and have steps of 16 years, so that they reach LATER.
OLD_YEARS = (-2310, 16)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: walls of mud brick or baked brick with buttresses "
    "and battlements around courts, gates of two towers, and a temple tower in steps. Where only the place or a description is known, the "
    "rest is a plain reconstruction. The places of the palaces, the temple tower, the theatre and several temples are OpenStreetMap's. The "
    "walls, the old bed of the Euphrates, the bridge and the Processional Way follow plans on Wikimedia Commons by Projectstudy (CC BY-SA "
    "4.0), Zunkir and Jona Lendering (CC BY-SA 3.0) and Robert Koldewey (1919, public domain), set on the ground by those places. Today's "
    "buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from satellite "
    "pictures; they take their height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of "
    "the built-up ground since 1975, or from hand-drawn outlines of the older city. Earlier houses are laid out by rule in the quarters "
    "that the old list of temples names, as many in each century as each quarter is thought to have had. The houses that ended when the city "
    "was sacked, destroyed or left become low heaps of clay, and those that the excavators cleared keep the feet of their walls. Palms are "
    "laid out by chance, thickest near the water of their age."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. Only one quarter, Merkes, was dug, and "
    "only from the time of Nebuchadnezzar on: older layers lie under the ground water, so everything before the 7th century BCE is drawn from "
    "texts and by comparison. Years before 1000 BCE follow the middle chronology and can be up to a century too early. The walls can be wrong "
    "by 20 to 50 metres and the whole western city by a hundred or more, since it was never dug. When the Euphrates left its old bed is not "
    "known; the map moves it about 700 CE. Its bed north and south of the city, the canals and most streets are estimates. How much "
    "Sennacherib destroyed in 689 BCE, how high the temple tower was, what Xerxes did to it, and whether there were Hanging Gardens in Babylon "
    "are debated, and the texts say so. Heights of walls are estimates. How many people lived in the city is not known. The ground is today's, "
    "with its mounds of ruins at all dates, estimated from a model of the surface, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; city walls and "
    "old river after plans by Projectstudy (Wikimedia Commons, CC BY-SA 4.0), Zunkir and Jona Lendering (Wikimedia Commons, CC BY-SA 3.0); heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def babylon(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BABYLON):
        return [_babylon(record, data_dir, data_dir / "web" / release)]


def _babylon(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iraq.SOURCE_ID, osm_iraq.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    euphrates, water = river.today(features, inland)
    waters, valley = river.waters(geography, euphrates, water), watered(geography)
    ancient = waters.before(place.year("560 BCE"))
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, euphrates), euphrates, shapely.Polygon())
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    # The old bridge crossed the old river, and today's cross today's.
    lines = landmarks.lines(geography, features, heights, shapely.union_all([ancient, euphrates]))
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, closed)
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1917, old_from=1880, motorways_from=1985, water=water.buffer(-3), tolerance=1.5)
    # A street ends at the water of its own age.
    gone = [s for s in geography["streets"] if place.year(s["to"]) <= place.year(geography["river"]["old"]["until"])]
    streets = [*city.streets(gone, ancient), *city.streets([s for s in geography["streets"] if s not in gone], water)]
    planted = trees.plant(green, [], geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Babylon", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": babylon}
