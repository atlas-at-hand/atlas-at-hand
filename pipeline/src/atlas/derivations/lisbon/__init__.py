"""The city of Lisbon, from the hill over the Tagus to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the land won from the river, the edge of the town through time, the Baixa
before the earthquake of 1755 and the villages around are written by hand in content/lisbon. Today's houses come from
OpenStreetMap, with the houses before them on the same lots (modern.py). The town before about 900, the Baixa before the
earthquake and the villages are laid out by rule (fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.athens import gaps
from atlas.derivations.lisbon import bridges, churches, fabric, modern, quays, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_portugal
from atlas.sources import SourceRecord, get_source

# Overture fills in the houses that OpenStreetMap lacks, most of all south of the Tagus and at the northern edge.
OVERTURE = "overture-lisbon-2026"
INPUTS = (osm_portugal.SOURCE_ID, OVERTURE, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Olisipo", "until": 714}, {"name": "al-Ushbuna", "until": 1147}]
# Houses from before this year belong to the town laid out by rule, and later ones to the town on today's lots.
LATER = 900
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Their years are estimated: the Baixa's "
    "from the rebuilding after 1755, those of the old quarters mostly from the 17th to the 19th century, and others from hand-drawn "
    "outlines of the growing town and from the built ground that satellites saw since 1975. Houses before today's stand on today's lots "
    "from the year the town reached a place. The town before about 900, the Baixa before the earthquake and the villages are laid out "
    "by rule, as many in each century as they are thought to have had. Earlier shores are today's without the land that was won "
    "from the river, drawn by hand."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place, and the years of nearly all of today's houses are estimates. "
    "How large Olisipo and the Moorish town were, and where their walls ran, is known only in part. The old shores and the bay of the "
    "Baixa can be wrong by a hundred metres or more. The ground is today's, estimated from a model of roofs and treetops, and the "
    "Baixa lay a few metres lower before it was filled with the rubble of 1755."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); Overture Maps Foundation, with Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def lisbon(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LISBON):
        return [_lisbon(record, data_dir, data_dir / "web" / release)]


def _lisbon(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_portugal.SOURCE_ID, osm_portugal.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    water = shores.sea(features, inland, surface)
    # The nature reserve of the estuary covers the Mar da Palha: only its land is green.
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    shore = shores.shores(water, geography["fills"])
    first_sea = shore.before(shore.years[0])
    ponds = [p for p in inland if p.area > 4000 and p.distance(water) > 30]
    heights = terrain.bare(surface, water)
    ground.write_land(folder / "land.webp", [water, *ponds], [s for s, _ in green], fields)
    earlier = shores.write(folder, shore)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    walls = shapely.union_all([shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3) for w in lines if w["kind"] == "wall"])
    # Upright quays where land won from the river meets the water, and the viaducts of the Vasco da Gama Bridge.
    quay_walls, quay_land = quays.quays(geography, water, heights)
    lines += [*quay_walls, *bridges.viaducts(features)]

    castle = place.area(geography["castle"])
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, castle)
    rows += gaps.missing(rows, data_dir, shapely.union_all([castle, water]), source_id=OVERTURE)
    old = place.area(geography["old"]["area"])
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography, shore), [*taken, *squares])

    closed = shapely.union_all([walls, castle])
    early = fabric.early(geography, shapely.union_all([closed, shore.before(0).buffer(6)]))
    baixa = fabric.baixa(geography, shapely.union_all([closed, shore.before(1300).buffer(4)]))
    lost = fabric.lost(geography, shapely.union_all([closed, water.buffer(4)]))
    spots = np.array([b.shape.centroid.coords[0] for b in standing if b.start < 1900 and b.end == place.NOW and np.hypot(*b.shape.centroid.coords[0]) > 2500])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1800 for a in g["areas"]])
    around = fabric.villages(geography["villages"], spots, shapely.union_all([first_sea.buffer(10), town, castle]))
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(first_sea, near, fabric.FARMS)
    made = fabric.dry(landmarks.cleared([*early, *baixa, *lost, *around, *countryside], [*taken, *squares]), shore)
    before = landmarks.replaced(made, standing)
    houses = [*standing, *before]
    port = [(place.area(f["area"]).difference(water), place.year(f["year"]), place.NOW) for f in geography["fills"] if f.get("paved")]
    # Gaps wider than about 60 m between houses stay gardens, olives and fields, as on the slopes outside the old town.
    ground.write_cover(folder / "cover.webp", houses, [*squares, *port, *quay_land], later=LATER, gaps=GAPS)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1856, old_from=1900, motorways_from=1966, water=water.buffer(-3), tolerance=1.6)
    for road in roads:
        # A road on land won from the river came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 2)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, water, shore, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first_sea.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Lisbon", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today and on their lots, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser churches, {len(tiles)} tiles")
    return product


STEPS = {"city": lisbon}
