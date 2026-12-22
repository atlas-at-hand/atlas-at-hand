"""The row of cities of Merv, from Erk Kala to Bayramaly, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the ramparts, the old canals and the towns through time are written by hand in content/merv. The
ramparts are taken out of the ground and drawn as lines with years (relief.py), and the canals come and go with the towns (water.py).
The houses before ours, the pools of the quarters, the villages and the orchards of the oasis are laid out as Samarkand's
(samarkand/fabric.py and trees.py). Today's houses are in modern.py.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.damascus import river
from atlas.derivations.merv import modern, relief, water
from atlas.derivations.samarkand import fabric, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_turkmenistan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkmenistan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's towns.
LATER = 1885
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach today.
OLD_YEARS = (-550, 10)
# The years in which the oasis lay empty: the Mongols broke the dam in 1221, and the emir of Bukhara in 1788. This share of the trees
# of the oasis died each time, and others were planted between the two years after it.
EMPTY = ((1221, 0.85, (1409, 1480)), (1789, 0.85, (1858, 1930)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids, on their outlines in OpenStreetMap. Where only the place "
    "or a description is known, the rest is a plain reconstruction. The ramparts of Erk Kala, Gyaur Kala, Sultan Kala and Abdullah Khan Kala follow the lines in OpenStreetMap. They are "
    "taken out of the model of heights and drawn as walls while their town lived and as banks of earth since. Houses before ours are laid out by rule, as many in each century as a quarter is thought to have "
    "had, wall to wall around courts, and whole patches of a quarter fill or empty together. Today's houses are the outlines that Overture Maps joins from OpenStreetMap and from "
    "programs that read pictures from the air. Their years come from hand-drawn outlines of the older town, and outside them from the growth of the population: houses near the town and the villages, "
    "and those that satellites saw early, come first. Their heights are the mean of each hectare. The Murghab keeps today's bed at all dates. The canals Majan and Hurmuzfarra follow ridges of silt in the "
    "model of heights, and Razik, As'adi and the canals after 1409 are drawn by hand after descriptions. Today's canals and drains appear in 1895, when the works of the Tsar's estate were finished, and the Karakum Canal in "
    "1959. The orchards of the oasis are laid out by chance over the watered land, with the trees further apart and larger than in a real orchard, so that "
    "there are fewer to draw. Villages are houses along a few winding lanes, each with a walled garden behind it."
)
UNCERTAINTY = (
    "How much of each town was built on in each century is an estimate, and so are nearly all its houses. Few parts have been excavated. Four gates and the crossing streets of Gyaur Kala, the canals "
    "outside the ridges, the pool where they parted, the town of Shaim Kala and all villages before ours can be wrong by hundreds of metres. The libraries, colleges, mosques and palaces of the written sources are "
    "gone, and stand at guessed places. The heights of the walls when new are published for some parts and estimated for others. The mounds of old houses inside the walls are part of the ground at "
    "all dates, although they grew over the centuries. When each small canal of today was dug is not known. Overture's "
    "programs join houses that share a wall and miss or double some, and the years and heights of most houses of today are estimates. No ordinary house, orchard or pool here is evidence of one in "
    "that place. The ground is estimated from a model of roofs and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors and Overture Maps Foundation, with Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def merv(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MERV):
        return [_merv(record, data_dir, data_dir / "web" / release)]


def oasis(rows: np.ndarray, valley: shapely.Geometry, parks: shapely.Geometry, seed: int = 1221) -> np.ndarray:
    """The trees, of which most died when a dam was broken, and grew again with the next canals."""
    rng = np.random.default_rng(seed)
    shapely.prepare(parks)
    for year, share, (soon, late) in EMPTY:
        dies = (rows[:, 4] < year) & (rows[:, 5] > year) & shapely.contains_xy(valley, rows[:, 0], rows[:, 1]) & (rng.random(len(rows)) < share)
        again = rows[dies].copy()
        rows[dies, 5] = year + rng.integers(0, 6, dies.sum())
        again[:, 4] = rng.integers(soon, late, len(again))
        # Nobody planted in the ruins again.
        again = again[(again[:, 5] - again[:, 4] > 20) & ~shapely.contains_xy(parks, again[:, 0], again[:, 1])]
        rows = np.concatenate([rows, again])
    return rows


def sown(fields: list[shapely.Geometry], ruins: shapely.Geometry, seed: int = 1895, share: float = 0.68) -> list[shapely.Geometry]:
    """The fields of today outside the ruins, less patches of salty and fallow ground laid out by chance. These and the ruins dry up in the years in which the oasis lies empty."""
    step = 25.0
    noise = ndimage.gaussian_filter(np.random.default_rng(seed).normal(size=(int(2 * place.HALF / step),) * 2), 6.0)
    kept = (noise < np.quantile(noise, share)).astype(np.uint8)
    found = [shapely.geometry.shape(s) for s, value in shapes(kept, transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if value == 1]
    soft = shapely.union_all([s.simplify(step) for s in found])
    return [part for part in shapely.get_parts(shapely.union_all(fields).intersection(soft).difference(ruins.buffer(30))) if part.area > 2_000]


def _merv(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkmenistan.SOURCE_ID, osm_turkmenistan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    waters, running, canals = water.waters(features, inland, geography)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    valley = river.valley(geography).intersection(window)
    dry = Dry(waters)
    # terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    heights = relief.without(heights, relief.ramparts(geography))
    heights = relief.lowered(heights, shapely.union_all([running, *(shape for shape, _, _ in canals)]))
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    wet = shapely.prepared.prep(running.buffer(-2))
    known = {e["osm"] for e in entries if "osm" in e}
    rows = [r for r in modern.outlines(data_dir, features, known, geography) if not wet.contains(r.middle)]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns, lost = fabric.towns(geography, features, dry, closed)
    # The map gives rammed earth a grey roof. Here roofs were of mud.
    towns = [replace(house, kind="mudbrick") if house.kind == "rammed" else house for house in towns]
    village = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    # The pools of the quarters, each with the ground around it kept open while it was there.
    free = shapely.union_all([closed, *(shape for shape, _, _ in [*taken, *squares, *strips, *canals])])
    found, beside = fabric.pools(geography, place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Old city")).difference(free))
    small = [{"at": [round(x, 1), round(y, 1), round(float(heights.at(x, y)[0]), 1)], "turn": 0, "shape": {"kind": "basin", "width": round(side, 1), "depth": round(side, 1), "height": 0.5},
              "phases": [{"from": first, "to": last, "look": "whole"}]} for x, y, side, first, last in found]
    open_ = [(place.rectangle(x, y, side + 14, side + 14, 0), first, last) for x, y, side, first, last in found]
    before = landmarks.cleared([*towns, *village.houses, *village.walls, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips, *open_])
    before += fabric.ruins(geography, [*before, *standing], dry)
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ruins = shapely.union_all([place.area(points) for points in geography["site"]])
    ground.write_land(folder / "land.webp", [waters.today], [s for s, _ in green], sown(cairo_modern.fields(valley, waters.today, standing), ruins), valley=[valley])
    # Weeds grow where houses lie in ruins.
    wild = [(place.area(t["area"]), *(place.year(y) for y in t["ruins"])) for t in geography["towns"] if "ruins" in t]

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1886, old_from=1890, motorways_from=1970,
                       water=running.buffer(-3), tolerance=1.5)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 10) for r in roads if r["width"] >= 9 and r["from"] < 1990 and np.hypot(r["points"][0][0] + 1600, r["points"][0][1] + 4800) < 3500]
    # The low walls around the village gardens hold trees, so they do not keep the trees out.
    walls = {id(h) for h in houses if h.kind == "mudbrick" and h.height < fabric.GARDEN_WALL and h.shape.interiors}
    planted = trees.plant(green, geography, valley.difference(ruins.buffer(40)), waters, [h for h in houses if id(h) not in walls] + city.taken_land(taken),
                          [place.line(c["points"]) for c in geography["river"]["canals"] if c["to"] <= 1221], avenues, lost,
                          shapely.Polygon(), wild, village.gardens, beside)
    planted = oasis(planted, valley, ruins)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], waters.today), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Merv", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(found)} pools, {len(tiles)} tiles")
    return product


STEPS = {"city": merv}
