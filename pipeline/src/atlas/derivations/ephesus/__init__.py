"""Ephesus, from the farmers of Çukuriçi Höyük to the towns of today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores of the old bay and the towns of each age are written by hand in
content/ephesus. The sea, the harbour and the river are in water.py, the houses before ours in fabric.py, today's in
modern.py, and the trees in trees.py.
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
from atlas.derivations.ephesus import fabric, modern, trees, water
from atlas.importers import copernicus_dem, ghsl_built, osm_turkey
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkey.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1500
# The codes of the older cover start before Çukuriçi Höyük and have steps of 34 years, so that they reach the Ottoman towns.
OLD_YEARS = (-6710, 34)
# Water lies at the sea's height below this many metres, and on the plain's own ground above it, where the bay silted up.
SEA_BELOW = 3.0
# The name of the place in each age. That Ayasuluk was the Hittites' Apasa is likely, not certain.
NAMES = [{"name": "Çukuriçi Höyük", "until": -2745}, {"name": "Perhaps Apasa", "until": -1050}, {"name": "Ephesos", "until": -129},
         {"name": "Ephesus", "until": 1090}, {"name": "Hagios Theologos", "until": 1304}, {"name": "Ayasuluk", "until": 1914}]
# Country houses of the Greek and Roman city, and of the Ottoman plain: when they began and ended, how many, and the length of their sides.
FARMS = (((-420, -200, 260, 615), 260, (11, 20)), ((1450, 1700, 1850, 1960), 70, (8, 13)))

# Kuşadası and its hills, where the towns of the geography are the only old houses.
KUSADASI = shapely.box(-2 * place.HALF, -2 * place.HALF, -3000, -5000)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. The city's walls and those buildings that OpenStreetMap lacks follow a plan of Marsyas on "
    "Wikimedia Commons (CC BY 3.0, after P. Scherrer), set on the ground by the monuments that OpenStreetMap's mappers drew. The bay is "
    "drawn by hand for each age: a line where the land ended, after what Brückner, Stock, Kraft, Delile and others write about their cores, "
    "and the low ground beyond it as water. The harbour basin and its canal are OpenStreetMap's outline of the marsh that is left of "
    "them. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite "
    "pictures; they take their year from hand-drawn outlines of the towns and from the growth of the built-up ground since 1975. Earlier "
    "houses are laid out by rule in areas drawn by hand, as many in each century as each is thought to have had. The houses that fell "
    "about 262 and about 614 become heaps. Trees before today are laid out by chance."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place. The shores of the bay are known "
    "from drill cores at some places and in some centuries, and can be wrong by hundreds of metres near the city and by kilometres "
    "elsewhere. The bay is drawn on today's ground, which the river's silt has raised by several metres, so its water lies higher than the "
    "sea did, and the river keeps the course of its last old arm before 1934 in every age. Most of the city is not dug: many side streets, the northern wall of "
    "Lysimachus and how full each quarter was are guesses. How many people lived here is debated, from about 30,000 to over 200,000. "
    "Whether Ayasuluk was Apasa, when and how the great temple ended, and what destroyed the city about 262 and about 614 are debated too. "
    "The ground is estimated from a model of the surface and is today's in every age."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; city plan after "
    "Marsyas (Wikimedia Commons, CC BY 3.0); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and "
    "Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def close(streets: list[dict], step: float = 1e-4) -> list[dict]:
    """The streets with a point every 9 to 11 metres. The map lays a street on the ground at its points only, and these slopes would hide it between."""
    out = []
    for street in streets:
        points = np.array(street["points"], float)
        cuts = np.maximum(1, np.ceil(np.abs(np.diff(points, axis=0)).max(axis=1) / step)).astype(int)
        fine = [np.linspace(a, b, n, endpoint=False) for a, b, n in zip(points, points[1:], cuts)]
        out.append({**street, "points": np.concatenate([*fine, points[-1:]]).tolist()})
    return out


def ephesus(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.EPHESUS):
        return [_ephesus(record, data_dir, data_dir / "web" / release)]


def _ephesus(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkey.SOURCE_ID, osm_turkey.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, _ = city.land(features)
    # The nature reserves around the ruins are fields and open hills, not parks of trees.
    reserve = shapely.union_all([place.plane(f.shape) for f in features if f.tags.get("leisure") == "nature_reserve" and f.shape.geom_type.endswith("Polygon")])
    green = [(shape, dense) for shape, dense in green if shape.area < 1e6 or shape.intersection(reserve).area < 0.5 * shape.area]
    sea = shores.sea(features, inland, surface)
    still = shapely.union_all([p for p in inland if p.area > water.SMALLEST and not p.within(sea.buffer(5))])
    heights = terrain.bare(surface, sea)
    waters = water.ages(geography, sea, still, features, heights)
    wet = Wet(waters)
    old_bay = shapely.union_all([shape for _, shape in waters.ages[:3]]).difference(sea)
    heights = water.levelled(heights, old_bay)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(waters.today)) if part.area > 300]
    # The map has fields in one corner of the plain only, so none of them are drawn as such.
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], []))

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
    made = on_land(landmarks.cleared([*old, *countryside, *fabric.villages(standing, site.union(KUSADASI), geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    # The wide paved streets are painted on the ground too, because the slopes hide parts of the strips the map lays on them.
    paving = [(place.line(s["points"]).buffer(s["width"] / 2 + 2), place.year(s["from"]), place.year(s["to"]))
              for s in geography["streets"] if s.get("surface") == "stone" and s["width"] >= 7]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *paving], later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    village = shapely.prepared.prep(place.area(geography["village"]["area"]))
    roads = today.ways(features, village, cKDTree(middles), starts, rail_from=1866, old_from=1930, motorways_from=1990,
                       water=sea.buffer(-3), tolerance=1.5, earliest=1930)
    now, before = water.streams(geography, features)
    planted = trees.plant(green, trees.orchards(features), waters, houses + city.taken_land(taken), standing, town, now.union(before).difference(old_bay), heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(close(geography["streets"])), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Ephesus", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": ephesus}
