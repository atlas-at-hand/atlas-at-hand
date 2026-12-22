"""Palmyra, from the first town by the spring Efqa to the ruins and the new town Tadmur beside them, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the groves of the oasis and the quarters of each age are written by hand in
content/palmyra. The houses before ours are in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.city import ground, landmarks, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.palmyra import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_syria
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_syria.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later is
# the new town.
LATER = 1928
# The codes of the older cover start before the first town and have steps of 18 years, so that they reach LATER.
OLD_YEARS = (-2510, 18)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: temples, streets and courts with rows of columns, tower "
    "tombs, the arch, the tetrapylon and the theatre, whole, as ruins, and as the war of 2015 to 2017 left them. Where only the place or a "
    "description is known, the rest is a plain reconstruction. The places of most ruins are OpenStreetMap's. The late Roman wall, the outer wall, "
    "the village around the Temple of Bel, the first new town, the palm groves and the gardens follow the map 1:10,000 by the Bureau "
    "topographique des troupes du Levant of 1939 (Bibliothèque nationale de France, public domain), set on the ground by those places. Today's "
    "buildings are Overture Maps' outlines; they take their height from the mean of their hectare, as satellites measured it in 2018, and their "
    "year from the map of 1939 or from the growth of the built-up ground since 1975. Earlier houses are laid out by rule in quarters, as many in "
    "each century as each quarter is thought to have had. Those that ended when the city was sacked in 273 or emptied after 745 become low heaps. "
    "Trees are laid out by chance inside the groves."
)
UNCERTAINTY = (
    "Every house before about 1930 is an estimate: no single one is evidence of a house in that place. Most of the ancient city, above all its "
    "southern part by the spring, has not been dug, and nearly nothing is known of the town before the 1st century BCE. How full the quarters were, "
    "most side streets, the caravan roads, and the size of the oasis in each age are estimates. The older outer wall is only known in stretches and "
    "its course between them is a guess. Walls and places read from the map of 1939 can be wrong by 10 to 40 metres. Heights of buildings that "
    "fell are estimates, and so are the years in which most columns fell: the ruins are drawn with about as many columns as stood, not with the "
    "very ones. How much was destroyed in 273 is debated. The damage of 2015 to 2017 is drawn roughly from what the articles report. The ground "
    "is today's at all dates, estimated from a model of the surface, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; walls, village and groves after the map \"Palmyre\" of the Bureau topographique des troupes du Levant, 1939 "
    "(Gallica, Bibliothèque nationale de France, public domain); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def palmyra(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PALMYRA):
        return [_palmyra(record, data_dir, data_dir / "web" / release)]


def _palmyra(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_syria.SOURCE_ID, osm_syria.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # OpenStreetMap has the Valley of the Tombs as a cemetery, and those count as parks. It is bare ground.
    valley = place.spot(geography["valley"])
    green = [(s, dense) for s, dense in green if not s.contains(shapely.Point(valley))]
    water = shapely.union_all(inland)
    oasis = shapely.union_all([place.area(g["area"]) for g in geography["oasis"]["groves"]]).buffer(12).buffer(-12)
    # terrain.bare puts water at the level of the sea, so it is given none.
    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, closed)
    before = landmarks.cleared(towns.pop(None), [*taken, *squares, *strips])
    for court, village in towns.items():
        before += fabric.within(village, court, entries, taken)
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(oasis, water, standing), valley=[oasis])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1980, old_from=1932, motorways_from=1985,
                       water=water.buffer(-3), tolerance=1.5, earliest=1932)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1990 and _in_town(r, middles)]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], water), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Palmyra", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(before):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _in_town(road: dict, houses: np.ndarray) -> bool:
    """Whether houses stand along the whole road. Outside the town the roads run through bare desert."""
    near = cKDTree(houses).query_ball_point([p[:2] for p in road["points"]], 110, return_length=True)
    return bool((near >= 8).all())


STEPS = {"city": palmyra}
