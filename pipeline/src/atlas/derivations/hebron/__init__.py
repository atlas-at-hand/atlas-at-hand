"""The city of Hebron, al-Khalil in Arabic, from the first people on Tell er-Rumeideh about 3300 BCE to today, for the map
close up (atlas/derivations/city).

The landmarks' dates and sizes, the pools, the walls and the quarters through time are written by hand in
content/hebron. The houses before ours are in fabric.py, today's in modern.py, and the vineyards and olive groves of the
hills in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.baghdad import mosques
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.hebron import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_israel_palestine
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_israel_palestine.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came
# later grew into today's city, which spread over the hills from the 1890s on.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 21 years, so that they reach today.
OLD_YEARS = (-3310, 21)
# Mecca lies to the south-southeast, so the front of a mosque looks this way.
FRONT = 338.0
# Today's water on the map counts only from this year, since the ponds of today are new.
PONDS_FROM = 1950
# The crusaders called the town after Abraham. In Arabic it has been al-Khalil, the friend, since the Middle Ages.
NAMES = [{"name": "Hebron", "until": 1099}, {"name": "Saint Abraham", "until": 1187}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, the "
    "rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures, with pieces of one house joined. They take their height from their tags or from the "
    "mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from "
    "outlines of the older town drawn by hand. In the old town, outlines larger than 1,200 square metres that cover a whole block of houses "
    "are left out, and where no house is mapped, one laid out by rule stays. Earlier houses are laid out by rule, as many in each century as "
    "a quarter is thought to have had. The quarters follow Conrad Schick's plan of 1898 and the map of the Survey of Palestine of the 1940s. "
    "The walls on Tell er-Rumeideh are drawn from descriptions of the digs. Old country roads follow today's roads and are estimates. "
    "Vineyards and olive groves are laid out by chance on the hills west of the desert, with the plants further apart and larger than in a "
    "real one, so that there are fewer to draw."
)
UNCERTAINTY = (
    "Only small parts of Tell er-Rumeideh have been dug, so the lines of its walls between those spots, the number of its houses and the "
    "years in which it lay empty are estimates, and scholars argue over the Late Bronze Age and the time of David. Nothing found tells of "
    "Abraham, and the caves under the tombs may not be studied freely. The town of the Romans, the first Muslims and the crusaders lies under "
    "the old town and is a guess. The outlines of the quarters can be wrong by tens of metres. No single house, vineyard or grove before 1950 "
    "is evidence of one in that place, and the years and heights of most houses since then are estimates. The ground is today's, estimated "
    "from a model of roofs, and can be wrong by several metres. Lesser mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def hebron(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.HEBRON):
        return [_hebron(record, data_dir, data_dir / "web" / release)]


def waters(geography: dict, inland: list[shapely.Polygon]) -> Waters:
    """Today's water, and the pools and reservoirs of each age. Pools that are dry today are taken out of today's map."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    pools = [(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography["pools"]]
    gone = shapely.union_all([shape.buffer(15) for shape, _, end in pools if end < place.NOW])
    ponds = shapely.union_all([p for p in inland if p.area > 300]).difference(gone).intersection(window)
    lasting = shapely.union_all([shape for shape, _, end in pools if end >= place.NOW])
    first = place.here().first
    turns = sorted({y for _, start, end in pools for y in (start, end) if first < y < place.NOW} | {PONDS_FROM})
    ages = []
    for at, then in zip([first, *turns], [*turns, place.NOW], strict=True):
        if then >= place.NOW:
            break
        parts = [shape for shape, start, end in pools if start <= at < end]
        if at >= PONDS_FROM:
            parts.append(ponds)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(shapely.union_all([ponds, lasting]).intersection(window), ages)


def _hebron(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_israel_palestine.SOURCE_ID, osm_israel_palestine.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The graves here are stones without trees, and the map's cemeteries would get a park's.
    graves = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] in ("graves", "tombs")])
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(graves)) if part.area > 300]
    water = waters(geography, inland)
    dry = Dry(water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.Polygon())
    earlier = shores.write(folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, old)
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites, front=FRONT, minaret="syrian", oldest=1320, tiled=0.05)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed, [s for s, _ in green])
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [*(s for s, _ in green), *_orchards(features)], [])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=place.NOW, old_from=1900, motorways_from=1990,
                       water=water.today.buffer(-3), tolerance=1.5)
    # Trees line the wide streets of the quarters of the Mandate and after.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1925) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1970 and np.hypot(r["points"][0][0] - trees.MIDDLE[0], r["points"][0][1] - trees.MIDDLE[1]) < 4000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), standing)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Hebron", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


def _orchards(features: list) -> list[shapely.Polygon]:
    """Today's orchards and olive groves on the map, which read as wood from far away."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    shapes = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features
              if f.tags.get("landuse") == "orchard" and f.shape.geom_type.endswith("Polygon")]
    return [part for shape in shapes for part in place.polygons(shape) if part.area > 2000]


STEPS = {"city": hebron}
