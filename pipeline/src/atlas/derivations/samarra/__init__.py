"""Samarra on the Tigris, from the villages of painted pottery to the caliphs' city, the town around the shrine and today, for the map
close up (atlas/derivations/city).

The landmarks' dates and sizes, the avenues, the racecourses, the canals and the quarters of each age are written by hand in
content/samarra. The river, the canals and the lake are in river.py, the houses before ours in fabric.py, today's in modern.py, and the
palms in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.baghdad import mosques
from atlas.derivations.baghdad.river import valley as watered
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.samarra import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iraq
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iraq.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's town.
LATER = 1900
# The codes of the older cover have steps of 6 years, so that they reach past 1900. They start in 598, so that 838, when the new capital
# was going up, is a step of its own.
OLD_YEARS = (598, 6)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, the rest is a "
    "plain reconstruction. The places, sizes and dates of the palaces, mansions, racecourses and canals of the caliphs' city follow the site catalogue "
    "of Alastair Northedge and Derek Kennet, Archaeological Atlas of Samarra (British Institute for the Study of Iraq, 2015), which is cited as a "
    "reference; none of its plans is copied. The mosques, the shrine, the palaces that show from the air and today's streets are OpenStreetMap's. "
    "Avenues, blocks and quarters are laid out by rule between those places. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that Microsoft's programs drew from satellite pictures; they take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older town. "
    "When the caliphs' houses were left, a low bank stays on each lot until something new takes the ground. Palms are laid out by chance, thickest near "
    "the river."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. Four fifths of the caliphs' city was never dug, so "
    "most palaces and mansions are known only from air photographs, and what stood inside their walls is drawn by rule. Their places can be wrong by 50 to "
    "200 metres, and those of avenues, blocks and quarters by more. Heights of walls are estimates. Which ruin belongs to which name in the old texts "
    "is debated for many, and the texts say so. The Tigris is drawn in today's bed at all dates before the barrage, but it moved over its low land; "
    "its bed under the lake, the canals and the palms are estimates. How many people lived in the city is not known. The ground is "
    "today's, with its mounds of ruins at all dates, estimated from a model of the surface, and can be wrong by several metres. The caliphs' city went "
    "on for 10 kilometres to the south and 3 to the north of the land that is drawn."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; places and sizes of "
    "ruins after A. Northedge and D. Kennet, Archaeological Atlas of Samarra (2015); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 "
    "and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def samarra(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SAMARRA):
        return [_samarra(record, data_dir, data_dir / "web" / release)]


def _samarra(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iraq.SOURCE_ID, osm_iraq.FILE)
    (geography, courses), entries = fabric.tracks(place.content("geography")), place.content("landmarks")
    inland, green, _ = city.land(features)
    tigris, water = river.today(features, inland)
    waters, valley = river.waters(geography, water), watered(geography)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, tigris), tigris, shapely.Polygon())
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [*courses, *((place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"])]
    paved = [square for square, s in zip(squares, [*({} for _ in courses), *geography["squares"]], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, tigris)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old = lots.outlines(geography["later"])[0][1]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites, front=17.0)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, waters, closed)
    near = shapely.union_all([*(place.area(t["area"]).buffer(60) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    before = landmarks.cleared([*towns, *fabric.villages(geography, waters, closed), *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    fabric.built_over(before, standing)
    houses = [*standing, *landmarks.replaced(before, standing)]
    for house in houses:
        # The cover has no codes for years before its first, and would pave the ground of the oldest villages at all dates.
        house.paved = house.paved and house.start >= OLD_YEARS[0]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1914, old_from=1936, earliest=1925, motorways_from=1985, water=water.buffer(-3), tolerance=1.5)
    planted = trees.plant(green, [], geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], waters.before(900)), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Samarra", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": samarra}
