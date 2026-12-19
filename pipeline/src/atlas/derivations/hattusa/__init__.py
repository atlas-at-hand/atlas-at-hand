"""Hattusa, the capital of the Hittites, from the first farmers on Büyükkaya to the open-air site and the village of
Boğazkale today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the ponds and the quarters of each age are written by hand in
content/hattusa. The houses before ours are in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city, jerusalem
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hattusa import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_turkey
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkey.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. The village of
# Boğazköy, which grew into today's town, counts as later.
LATER = 1500
# The codes of the older cover start before the Hattian town and have steps of 16 years, so that they reach the village.
OLD_YEARS = (-2520, 16)
# The name of the place in each age: Hattush of the Hattians and the Assyrian merchants, Hattusa of the Hittites and of
# its ruins, the village of Boğazköy below them from the 17th century, and Hattusa again since Winckler's tablets showed
# in 1906 that the ruins were the Hittite capital.
NAMES = [{"name": "Hattush", "until": -1650}, {"name": "Hattusa", "until": 1650}, {"name": "Boğazköy", "until": 1906}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: rooms of mud brick on footings of stone under "
    "flat roofs around courts, storerooms in rows, gates of two towers, and rocks. Where only the place or the ground plan is known, the "
    "rest is a plain reconstruction. The places of Temple 1, the gates, Yerkapı, Büyükkale and many temples of the Upper City are "
    "OpenStreetMap's. The city walls follow the outline of Klaus-Peter Simon's plan on Wikimedia Commons (CC BY-SA 3.0), set on the ground "
    "by Büyükkale and the gates, with the excavators' published plans as a guide. Today's buildings are the outlines of Overture Maps, which "
    "joins OpenStreetMap's with those that Microsoft's programs drew from satellite pictures; they take their year from the growth of the "
    "built-up ground since 1975. Earlier houses are laid out by rule in quarters drawn by hand, as many in each century as each quarter is "
    "thought to have had, fewer at their edges and on steep ground. The houses that stood when the town or the city burned become heaps of burned brick, "
    "and those of the quarters the excavators cleared keep their footings of stone from the year of the digging. Oaks on the hills are laid "
    "out by chance."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. The lines of the walls can be wrong by "
    "tens of metres, as they follow a sketch set on the ground by a few points. When the Upper City and its walls were built is debated: Peter "
    "Neve dated them to the 13th century BCE, Jürgen Seeher and others to the 16th. How many people lived in the city, how full each quarter "
    "was, and how much of it was empty before the fire are estimates. The temples' upper walls, roofs and gate buildings are reconstructions "
    "from their footings. The ponds are drawn full. When the oaks were cut and grew back is a guess. The ground is today's, estimated from a "
    "model of the surface, and can be wrong by a few metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; city walls after "
    "a plan by Klaus-Peter Simon (Wikimedia Commons, CC BY-SA 3.0); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © "
    "Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def hattusa(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HATTUSA):
        return [_hattusa(record, data_dir, data_dir / "web" / release)]


def _hattusa(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkey.SOURCE_ID, osm_turkey.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The national park around the site is open steppe, not a park of trees.
    reserve = shapely.union_all([place.plane(f.shape) for f in features if f.tags.get("leisure") == "nature_reserve" and f.shape.geom_type.endswith("Polygon")])
    green = [(shape, dense) for shape, dense in green if shape.intersection(reserve).area < 0.5 * shape.area]
    water = jerusalem.waters(geography, inland)
    dry = Dry(water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    earlier = shores.write(folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    site = place.area(geography["site"])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, site)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    old = fabric.towns(geography, dry, closed, heights)
    before = landmarks.cleared([*old, *fabric.villages(standing, site, geography)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, [s for s, e in zip(squares, geography["squares"], strict=True) if e.get("paved", True)],
                       later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], [])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    village = shapely.prepared.prep(place.area(geography["village"]["area"]))
    roads = today.ways(features, village, cKDTree(middles), starts, rail_from=9999, old_from=1930, motorways_from=9999,
                       water=water.today.buffer(-3), tolerance=1.5, earliest=1930)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    planted = trees.plant(green, water, houses + city.taken_land(taken), standing, town, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Hattusa", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": hattusa}
