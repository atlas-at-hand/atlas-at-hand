"""Troy, the nine cities on the mound of Hisarlık, from the fishers of Kumtepe to the museum of today, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores of the old bay and the towns of each age are written by hand in
content/troy. The sea is in water.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Wet, on_land, write as write_waters
from atlas.derivations.city import ground, landmarks, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.troy import fabric, modern, trees, water
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_turkey
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkey.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1500
# The codes of the older cover start before Troy I and have steps of 18 years, so that they reach the villages.
OLD_YEARS = (-3010, 18)
# Water lies at the sea's height below this many metres, and on the plain's own ground above it, where the bay silted up.
SEA_BELOW = 3.0
# The name of the place in each age. What its people called it in the Bronze Age is not known for certain.
NAMES = [{"name": "Troy", "until": -700}, {"name": "Ilion", "until": -85}, {"name": "Ilium", "until": 1100}, {"name": "Hisarlık", "until": 1871}]
# Country houses of the Greek and Roman city: when they began and ended, how many, and the length of their sides.
FARMS = (((-420, -200, 180, 520), 170, (11, 19)),)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. The walls and buildings of the citadel follow a plan of Bibi Saint-Pol on Wikimedia Commons "
    "(public domain), set on the ground by the walls that OpenStreetMap's mappers drew. The lower city's ditches, palisades and the wall of "
    "the Greek city are drawn by hand from published distances, areas and lengths. The bay north of the city is drawn by hand for each age: "
    "a line where the rivers' flats ended, after what Kayan, Kraft, Erol and others write about their cores, and the low ground beyond it "
    "as water. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite "
    "pictures; they take their year from the growth of the built-up ground since 1975. Earlier houses are laid out by rule in areas drawn "
    "by hand, as many in each century as each is thought to have had. The houses that a fire or an earthquake ended become heaps, and those "
    "of the areas that the excavators cleared keep their footings. Trees before today are laid out by chance."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. Dates of the Bronze Age are known to "
    "some decades at best. Whether there was a Trojan War is not known. How large and how full the lower city of Troy VI and VII was is "
    "debated: estimates run from about 1,000 to 10,000 people. Its ditch is traced over some 600 metres, and the rest of its line, the "
    "palisades and most of the Greek city's wall can be wrong by tens of metres or more. Nothing is left of the palace of Troy VI, and "
    "the one drawn is a guess. The shores of the old bay can be wrong by a kilometre, as scholars differ about them. The bay is drawn on "
    "today's ground, which the rivers' silt has raised by several metres, so its water lies higher than the sea did. The rivers keep "
    "today's courses in every age. The ground is estimated from a model of the surface, and Schliemann's trench is drawn on it, not cut into it."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; citadel after a "
    "plan by Bibi Saint-Pol (Wikimedia Commons, public domain); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © "
    "Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def troy(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TROY):
        return [_troy(record, data_dir, data_dir / "web" / release)]


def _troy(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkey.SOURCE_ID, osm_turkey.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    # The national park around the site is fields and open hills, not a park of trees.
    reserve = shapely.union_all([place.plane(f.shape) for f in features if f.tags.get("leisure") == "nature_reserve" and f.shape.geom_type.endswith("Polygon")])
    green = [(shape, dense) for shape, dense in green if shape.intersection(reserve).area < 0.5 * shape.area or shape.area < 1e6]
    sea = shores.sea(features, inland, surface)
    lakes = shapely.union_all([p for p in inland if p.area > water.SMALLEST and not p.within(sea.buffer(5))])
    streams = water.beds(features, geography["rivers"])
    heights = terrain.bare(surface, sea)
    waters = water.ages(geography, sea, lakes, streams, heights)
    wet = Wet(waters)
    old_bay = waters.ages[0][1].difference(sea)
    heights = water.levelled(heights, old_bay)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(waters.today)) if part.area > 300]
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, waters.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    site = place.area(geography["site"])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, site)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    old = fabric.towns(geography, heights)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    countryside = quarters.farms(waters.today.union(old_bay), town, FARMS)
    made = on_land(landmarks.cleared([*old, *countryside, *fabric.villages(standing, site, geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    village = shapely.prepared.prep(place.area(geography["village"]["area"]))
    roads = today.ways(features, village, cKDTree(middles), starts, rail_from=9999, old_from=1930, motorways_from=9999,
                       water=sea.buffer(-3), tolerance=1.5, earliest=1930)
    beds = shapely.union_all([streams[name] for name in streams]).difference(old_bay)
    planted = trees.plant(green, trees.orchards(features), waters, houses + city.taken_land(taken), standing, town, beds, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Troy", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": troy}
