"""The city of Tokyo and Edo before it, from 1000 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the land won from the bay, the canals, the districts of Edo, the edge of the town and the
great fires are written by hand in content/tokyo. The water through time is in waters.py, today's buildings with their
years in modern.py, and the houses before them in fabric.py.
"""

from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.city.lots import Growth
from atlas.derivations.london import _along_names
from atlas.derivations.paris.fabric import until
from atlas.derivations.tokyo import early, fabric, modern, trees, waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_kanto, plateau
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_kanto.SOURCE_ID, plateau.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Edo", "until": 1868}]
# Houses from before this year belong to the villages before Edo, and later ones to the city that Tokugawa Ieyasu began.
LATER = 1590

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a "
    "plain reconstruction. Today's buildings in the 23 wards have their outlines and measured heights from PLATEAU, and beyond the wards from OpenStreetMap "
    "with the mean height of their hectare from satellites. Their years are estimates by rule from their kind and height, never before the ground was land "
    "or built up and never before 1946 where the fires of 1945 burned. More than 3.8 km from the palace, low houses close together are drawn as one block. "
    "Houses before today's are laid out by rule within about 3.3 km of the palace and around Asakusa and Shiba: rows of shops along today's streets in the "
    "townspeople's quarters of Edo, lots with long houses and a hall in the warriors' estates, and rows of wooden houses after the estates were cut up. "
    "Farther out, low blocks of wooden houses stand where today's houses stand until those replace them. All of them start in the year the town reached "
    "a place, which is drawn by hand for twelve dates. The fires of 1657, 1923 and 1945 end the houses in their areas, and others go up a few years later. "
    "The shore, the canals and the land won from the bay are drawn by hand for each year in which they changed. Small pieces of land in the bay that are "
    "not drawn one by one become land in 1965."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place: their sizes, looks and years are estimates, and the edges of Edo's districts and "
    "of the burned areas can be wrong by several hundred metres. Most streets of the low city still run where Edo's did, but many were straightened after 1923, "
    "so the rows along them are an assumption. Before 1590 the town's houses are low ones with thatched roofs on the same lots, and the castles, "
    "shell mounds, rice fields and hamlets before Edo are placed and shaped by guess. The blocks farther out show where the town was, not its houses. The years of today's buildings are guesses "
    "that can be wrong by decades. The shores and canals before 1900 can be wrong by a hundred metres or more. The ground is today's, estimated from a model "
    "of roofs, and can be wrong by several metres; the land of the delta has sunk by up to four metres since 1900, which the map does not show."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings of the 23 wards: PLATEAU (Ministry of Land, Infrastructure, Transport and Tourism, and the Tokyo "
    "Metropolitan Government), as converted by Pacific Spatial Solutions (Flateau, CC BY 4.0), edited; heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def tokyo(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    # Millions of outlines are made and stay in memory to the end. Python's collector would look through them again and
    # again, and in each forked worker it would copy the memory that holds them. Nothing here makes reference cycles
    # worth collecting, so it is off until the end.
    collecting = gc.isenabled()
    gc.disable()
    try:
        with place.visit(place.TOKYO):
            return [_tokyo(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.unfreeze()
        if collecting:
            gc.enable()


def _tokyo(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_kanto.SOURCE_ID, osm_kanto.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["streets"] = _along_names(geography["streets"], features)
    inland, green, fields = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    first = shapely.union_all(inland)
    heights = terrain.bare(surface, first)
    sea, water = waters.today(features, inland, heights)
    heights = terrain.bare(surface, water)
    water_ages = waters.waters(features, geography, water)
    # The banks and rice fields before Edo take their shape from the ground.
    early.banks(geography["walls"], heights, water_ages.before)
    early.paddies(entries, heights, water_ages.before(0))
    # The water of each age is written while the rest goes on.
    earlier = waters.write(folder, water_ages)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    growth = Growth(geography["growth"], np.random.default_rng(1590), before=60)
    fires = fabric.Fires(geography["burned"])
    fills = [(made, shape.difference(water)) for made, shape in waters.won(geography)]
    context = modern.Context(growth, fills, fires.burned(1945))
    found = modern.rows(data_dir, features)
    standing = modern.buildings(found, data_dir, context, modern.worship(features), [*taken, *squares])

    # The houses before today's, inside the core.
    middle = fabric.core()
    parks = shapely.union_all([s for s, _ in green if s.area > 12_000])
    closed = shapely.union_all([*(place.area(c) for c in geography["closed"]), parks, water_ages.before(1700), water])
    edo = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1880 for a in g.get("areas", [])])
    chonin = shapely.union_all([place.area(a) for a in geography["chonin"]]).intersection(middle)
    holy = shapely.union_all([place.area(a) for a in geography["temples"]])
    town_ground = fabric.streets(features, middle)
    warriors = edo.intersection(middle).difference(shapely.union_all([chonin, holy]))
    made = fabric.lay_out(
        growth, fires,
        shops=fabric.blocks(chonin.difference(town_ground), closed),
        estates=place.polygons(warriors.difference(shapely.union_all([closed, town_ground]))),
        wooden=fabric.blocks(middle.difference(shapely.union_all([chonin, holy])).difference(town_ground), closed),
        older=fabric.before_blocks(standing),
    )
    lords, outer = made["estates"], made["older"]
    standing = fabric.after_older(standing, outer)
    halls = fabric.temples(geography["temples"], growth, fires)
    old = landmarks.cleared([*made["shops"], *lords, *halls, *made["wooden"]], [*taken, *squares, *strips])
    shapely.prepare(middle)
    old = until(old, [b for b in standing if shapely.intersects(middle, b.shape)], [])
    old, outer = fabric.medieval(old, LATER), fabric.medieval(outer, LATER)
    farms = fabric.villages([*geography["villages"], *geography["early"]], water_ages.before(1600).buffer(5))
    farms = landmarks.replaced(landmarks.cleared(farms, [*taken, *strips]), [*old, *outer, *standing])
    # Nothing stands in the water of its time.
    houses = waters.on_land(water_ages, [*standing, *old, *outer, *farms])
    ground.write_cover(folder / "cover.webp", _spread_out(houses), squares, later=LATER)
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1872, old_from=1900, motorways_from=1962,
                       water=water.buffer(-3), tolerance=2.0)
    # The lesser roads only where the map comes close, and the others with fewer points far out.
    roads = [r for r in roads if r["width"] != 8.5 or np.hypot(*r["points"][0]) < modern.FAR]
    for r in roads:
        if np.hypot(*r["points"][0]) > modern.FAR and len(r["points"]) > 2:
            r["points"] = [[round(x, 1), round(y, 1)] for x, y in shapely.LineString(r["points"]).simplify(5.0).coords]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1925) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = waters.trees_on_land(water_ages, trees.plant(green, avenues, lords, water.simplify(1.0), houses + city.taken_land(taken)))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Tokyo", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older inside the core, {len(outer):,} older outside it, {len(farms):,} farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _spread_out(houses: list[Building], spacing: float = 25.0) -> list[Building]:
    """The houses for the ground's cover, with a large block standing for as many houses as its ground would hold.

    The cover paves ground where several houses stand close together, and one block of a hundred metres is one house
    to it."""
    out = []
    for b in houses:
        if b.shape.area < 2 * spacing**2:
            out.append(b)
            continue
        x0, y0, x1, y1 = b.shape.bounds
        x, y = (v.ravel() for v in np.meshgrid(np.arange(x0 + spacing / 2, x1, spacing), np.arange(y0 + spacing / 2, y1, spacing)))
        inside = shapely.contains_xy(b.shape, x, y)
        out += [Building(shapely.box(px - 1, py - 1, px + 1, py + 1), b.kind, b.height, b.start, b.end) for px, py in zip(x[inside], y[inside], strict=True)]
    return out


STEPS = {"city": tokyo}
