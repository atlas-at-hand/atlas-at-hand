"""Delphi, from the cave on Parnassus to today, with Krisa, Kirrha, Amfissa, Itea, Galaxidi and Arachova around it, for the map close
up (atlas/derivations/city).

The landmarks' dates and sizes, the terraces, the walls, the old shore and the towns of each age are written by hand in content/delphi.
The ground is in relief.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Wet, on_land, today as lakes_of, write as write_waters
from atlas.derivations.city import ground, landmarks, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.delphi import fabric, modern, relief, trees
from atlas.derivations.mycenae.relief import bare
from atlas.derivations.troy.water import beds
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1450
# The codes of the older cover have steps of 22 years, so that they reach from the first village to LATER.
OLD_YEARS = (-4010, 22)
# Water lies at the sea's height below this many metres, and on its own ground above it, as the rivers do.
SEA_BELOW = 3.0
# How far from the middle of the ruins the landmarks stand close together on terraces, in metres. Elsewhere their floors pass into the slope within WIDE.
STEEP_SITE, WIDE = 1600.0, 20.0
NAMES = [{"name": "Delphi", "until": 9999}]
# Farmhouses of the Greek and Roman valley: when they began and ended, how many, and the length of their sides.
FARMS = (((-450, -200, 100, 450), 90, (10, 17)),)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a "
    "plain reconstruction. The two sanctuaries and the gymnasium follow plans by Tomisti (CC BY-SA 4.0, Wikimedia Commons), set on the ground by "
    "what OpenStreetMap's mappers drew. The terraces of the sanctuaries are cut into the satellites' model of the slope by hand. Old roads run along "
    "today's roads and paths, chosen as the easiest way between two places. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that programs drew from satellite pictures; they take their year from hand-drawn outlines of the towns or from the "
    "growth of the built-up ground since 1975, and their height from the floors that the map knows or by estimate. Earlier houses are laid out by rule in "
    "areas drawn by hand, as many in each century as each is thought to have had. Trees before today are laid out by chance, and none on the plain that was "
    "Apollo's while it was."
)
UNCERTAINTY = (
    "Nearly every house before about 1975 is an estimate: no single one is evidence of a house in that place. The village of Kastri, which was taken "
    "down in the 1890s, is laid out by rule too. The heights of the terraces can be wrong by a few metres, and those of buildings of which only the "
    "foundations are left are reconstructions. What stood on most bases of gifts, and where exactly, is partly a guess. The sites of the hippodrome, "
    "the basilicas and the tomb called Heroon Blum are not known to us. The old shore at Kirrha, the city walls of Kirrha, Amphissa and Chaleion, "
    "the lanes and the old roads can be wrong by tens to hundreds of metres. The rivers keep today's courses in every age and are drawn with "
    "water and wider than they are, though they are dry for most of the year. The ground is estimated from a model of the surface with cells of 30 metres, "
    "so cliffs are less steep than in truth."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; plans of the "
    "sanctuaries by Tomisti (CC BY-SA 4.0), Wikimedia Commons; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def delphi(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.DELPHI):
        return [_delphi(record, data_dir, data_dir / "web" / release)]


def levelled(heights: ground.Ground, floors: list[tuple]) -> ground.Ground:
    """The ground made level under the landmarks. On the terraces of Delphi the nearest of them counts at each spot."""
    near = lambda floor: np.hypot(floor[0].centroid.x - 2800, floor[0].centroid.y - 2420) < STEEP_SITE  # noqa: E731
    heights = ground.levelled(heights, [f for f in floors if not near(f)], WIDE)
    return relief.seated(heights, [f for f in floors if near(f)])


def _delphi(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, surface)
    flat = shapely.union_all([place.area(c["area"]) for c in geography["cores"] if c["name"] in ("Amfissa", "Itea")])
    heights = relief.terraced(bare(surface, sea, flat), geography["terraces"])
    lakes, _ = lakes_of(features, inland, sea)
    streams = shapely.union_all(list(beds(features, geography["rivers"]).values()))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    now = shapely.union_all([sea, streams]).intersection(window)
    fills = [(place.year(f["until"]), place.area(f["area"])) for f in geography["fills"]]
    waters = Waters(shapely.union_all([now, *lakes]), [(until, now.union(shape)) for until, shape in fills])
    wet = Wet(waters)
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = [*landmarks.lines(geography, features, heights, waters.today), *relief.retaining(geography["retaining"], heights)]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    old = fabric.towns(geography, heights)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(25)
    before = shapely.union_all([waters.today, *(shape for _, shape in fills), place.area(geography["sacred_plain"]["area"])])
    # Farms stand on gentle ground only.
    countryside = [b for b in quarters.farms(before, town, FARMS) if _slope(heights, b) < 0.22]
    made = on_land(landmarks.cleared([*old, *countryside, *fabric.villages(standing, geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    tree, dry_land = cKDTree(middles), sea.buffer(-3)
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), tree, starts, rail_from=1900, old_from=1930, motorways_from=1990,
                       water=dry_land, tolerance=1.5, earliest=1930)
    shut = shapely.union_all([dry_land, *(place.area(s) for s in geography["sites"])])
    planted, stands = trees.plant(features, green, waters, houses + city.taken_land(taken), standing, town, geography["sacred_plain"], heights)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*draped([*city.streets(geography["streets"]), *modern.lanes(features, tree, starts, shut)]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Delphi", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def draped(ways: list[dict]) -> list[dict]:
    """Streets with a point every few metres where the ground is terraced, so that no part of them lies below it. The map itself puts one every 30."""
    site = shapely.Point(2800, 2420).buffer(STEEP_SITE)
    shapely.prepare(site)
    return [{**way, "points": np.round(shapely.get_coordinates(shapely.segmentize(line, 5 if site.intersects(line) else 15)), 1).tolist()}
            for way in ways for line in [shapely.LineString(way["points"])]]


def _slope(heights: ground.Ground, building) -> float:
    x, y = building.shape.centroid.coords[0]
    a, b, c, d = heights.at(np.array([x + 20, x - 20, x, x]), np.array([y, y, y + 20, y - 20]))
    return float(np.hypot(a - b, c - d) / 40)


STEPS = {"city": delphi}
