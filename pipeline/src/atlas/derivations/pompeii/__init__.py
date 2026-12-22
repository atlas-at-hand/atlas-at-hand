"""Pompeii, Herculaneum, Oplontis, Stabiae and the towns under Vesuvius, from the pile village of Longola to today, for the
map close up (atlas/derivations/city).

The landmarks, the wall, the shore of 79, the digs and the size of the towns through time are written by hand in
content/pompeii. The streets, houses and room walls of the ancient town come from OpenStreetMap, and what is not dug out
is laid out by rule (ancient.py). Today's houses come from OpenStreetMap with years from Istat's census of 2011
(modern.py). The other ancient places and the farms are laid out by rule (fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.lisbon import quays
from atlas.derivations.naples import churches
from atlas.derivations.naples import census
from atlas.derivations.pompeii import ancient, fabric, modern, trees
from atlas.derivations.rome import rasters
from atlas.importers import ghsl_built, ghsl_height, istat_2011_campania, osm_sud, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_sud.SOURCE_ID, tinitaly.SOURCE_ID, istat_2011_campania.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# In the Middle Ages the fields over the town were called Civita, until an inscription of 1763 named it.
NAMES = [{"name": "Oscan villages", "until": -600}, {"name": "Pompeii", "until": 79}, {"name": "Civita", "until": 1763}]
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 5
# What began after this year belongs to the towns of today, and the years the map can tell in the older ground.
LATER, OLD_YEARS = 80, (-1001, 5)
# Land lies at least this far above the sea.
SHORE = 0.6

METHOD = (
    "The streets of the ancient town, the outlines of some three hundred of its houses and the walls of their rooms are OpenStreetMap's. Until 79 the houses "
    "stand on these outlines, and where none is mapped on lots cut from the blocks by rule. About a third of the town is not dug out: its streets carry the dug "
    "ones on, and its houses are examples. How much of the town was built on in each century is an estimate for three parts of it. Since the digs the walls "
    "stand without roofs, each part from the years in which it was dug out. Known houses are drawn with their courts and gardens inside the mapped outline by "
    "rule. Today's buildings are OpenStreetMap's, with years shared out as Istat's census of 2011 counted the homes of their section, and before 1919 by the size "
    "that their town had, drawn by hand for a few years. The shore of 79 is drawn by hand."
)
UNCERTAINTY = (
    "Single houses before 79 are evidence only where the town was dug out, and then for the town of its last years: that the lots were the same centuries before "
    "is a guess. The ground is today's at all times. In truth the town lay on a spur that ash and pumice covered four to six metres deep, Herculaneum up to "
    "twenty-five, and Vesuvius had another shape before 79, which nobody knows for sure: here the mountain always has its cone of today. The shore of 79 can "
    "be wrong by some hundred metres, and the size of the towns in the Middle Ages by half. Lava streams are named in the texts and not drawn."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0); "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def pompeii(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.POMPEII):
        return [_pompeii(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """TINITALY's bare ground, with the sea, where it has no heights, at 0."""
    measured = ground.heights(rasters(data_dir, tinitaly.NAPLES), gaps=True)
    return ground.Ground(*(np.nan_to_num(grid, nan=0.0) for grid in (measured.all, measured.inner)))


def _sea_level(heights: ground.Ground, water: shapely.Geometry) -> ground.Ground:
    """The water at 0 and the land just above it, as OpenStreetMap draws the coast."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, 0.0, np.maximum(grid, SHORE)))
    return ground.Ground(*grids)


def _pompeii(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_sud.SOURCE_ID, osm_sud.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    measured = _heights(data_dir)
    inland, green, fields = city.land(features)
    water = shores.sea(features, inland, measured)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(water)) if part.area > 300]
    shore = shores.shores(water, geography["fills"])
    first_sea = shore.before(shore.years[0])
    ponds = [p for p in inland if p.area > 4000 and p.distance(water) > 30]
    heights = _sea_level(measured, water)
    ground.write_land(folder / "land.webp", [water, *ponds], [s for s, _ in green], fields)
    earlier = shores.write(folder, shore)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    quay_walls, quay_land = quays.quays(geography, water, heights)
    lines += quay_walls

    # The ancient town, and its ruins.
    town = ancient.wall(geography)
    streets, street_ground = ancient.streets(features, geography)
    drawn_ruins = shapely.union_all([shape for (shape, start, _), look in zip(taken, _looks(entries), strict=True) if start > 1500 and look != "floor"])
    old_houses, plots = ancient.houses(features, geography, street_ground, taken)
    ruins = ancient.ruins(features, geography, plots, drawn_ruins.buffer(-1.0))
    dug, site = ancient.herculaneum(features, geography, shapely.union_all([shape for shape, _, _ in taken]))
    early = fabric.early(geography, shapely.union_all([first_sea.buffer(8), site]))
    ancient_ground = shapely.union_all([town, site, *(place.area(e["area"]) for e in geography["early"])])
    antique = landmarks.cleared([*old_houses, *early, *ancient.huts(geography)], [*taken, *[s for s in squares if s[2] == 79]])

    # The towns since.
    found = modern.towns(geography)
    rows = modern.rows(features, {e["osm"] for e in entries if "osm" in e}, shapely.union_all([town.buffer(4), site]))
    old = modern.ground(found, 1800)
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    lanes = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("highway") and f.shape.geom_type == "LineString"])
    small, drawn, small_land = churches.minor(rows, heights, old, sites, lanes)
    taken += small_land
    today_rows = [r for r in rows if r.name not in drawn]
    standing = landmarks.cleared(modern.buildings(today_rows, data_dir, geography, shore, census(data_dir)), [*taken, *squares])
    crater = shapely.Point(place.spot([40.8214, 14.4260])).buffer(2600)
    farms = fabric.countryside(first_sea.buffer(20), ancient_ground, old, crater)
    before = landmarks.replaced(landmarks.cleared(farms, [*taken, *squares]), standing)
    houses = [*antique, *ruins, *dug, *before, *standing]
    port = [(place.area(f["area"]).difference(water), place.year(f["year"]), place.NOW) for f in geography["fills"] if f.get("paved")]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *port, *quay_land], later=LATER, old_years=OLD_YEARS, gaps=GAPS)

    last = [b for b in standing if b.end == place.NOW]
    middles = np.array([b.shape.centroid.coords[0] for b in last])
    starts = np.array([b.start for b in last])
    roads = today.ways(modern.roads(features), shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1844, old_from=1700, motorways_from=1929, water=water.buffer(-3),
                       tolerance=1.6)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 2)
    rails = modern.railways(features, water.buffer(-3))
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 6) for r in roads if r["width"] == 13 and np.hypot(*r["points"][0]) < 9000]
    # Trees keep off the streets and the ruins.
    lanes_land = [(piece, -600, place.NOW) for piece in shapely.get_parts(street_ground)]
    planted = trees.plant(green, avenues, geography, water, shore, houses + city.taken_land([*taken, *lanes_land]))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier, "minor": small, "old_years": OLD_YEARS,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first_sea.buffer(4), every=12), *streets, *roads, *rails],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Pompeii", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(antique):,} houses until 79, {len(ruins):,} pieces of ruined wall, {len(dug):,} in Herculaneum, {len(standing):,} houses of the towns, "
          f"{len(before):,} farms, {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser churches, {len(streets)} pieces of ancient street, {len(tiles)} tiles")
    return product


def _looks(entries: list[dict]) -> list[str]:
    """The look of each phase of the landmarks, in the order of the land they take."""
    return [look for entry in entries for _, _, look, *_ in entry["phases"]]


STEPS = {"city": pompeii}
