"""Abydos in Upper Egypt, ancient Abdju, the cemetery of the first kings and the city of Osiris, with the temples of Seti I and Ramesses II, the towns and
tombs of Senusret III and Ahmose, and el-Balyana on the Nile, from about 4000 BCE to our time, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the canal, the walls and the quarters are written by hand in content/abydos. The river is in river.py, the houses
before ours in fabric.py, and today's in modern.py. The trees are laid out as at Memphis (memphis/trees.py).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import affinity
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.abydos import fabric, modern, river
from atlas.derivations.amarna import cliffs, irrigated, sloping
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.memphis import plain, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_egypt
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_egypt.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew
# into today's towns and villages.
LATER = 1700
# The codes of the older cover start before the first graves and have steps of 23 years, so that they reach LATER.
OLD_YEARS = (-4005, 23)
# When the villages had spread over the heaps of the old town beside them, a guess.
LEVELLED = 1950
# Fields of these forms lie on slopes: graves, and the chapels along the way of the procession.
ON_SLOPES = ("graves", "chapels")
# How far the fields on the desert are turned from east, in degrees against the clock, after satellite pictures.
TILT = 38
# The names of the city: each is shown until its year, and today's after the last.
NAMES = [{"name": "The cemetery of the first kings", "until": -2700}, {"name": "Abdju", "until": -332}, {"name": "Abydos", "until": 700}, {"name": "The ruins of Abydos", "until": 1700}]

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids: tombs of kings with small graves in rows, walled enclosures, boat graves, chapels, "
    "temples with pylons, courts and halls of columns, and the sunken Osireion. Their places are those of the ruins that OpenStreetMap's mappers drew, or were read by eye, "
    "point by point, from descriptions, from small published maps and from satellite pictures; no plan was copied. Houses before ours are laid out by rule "
    "in quarters drawn by hand, as many in each century as each quarter is thought to have had. The Nile runs in its bed of today at all dates, because its older beds "
    "are not known here. The canal to the temples is one that Strabo tells of, on a line that is a guess. Today's buildings are the outlines of Overture Maps, "
    "which joins OpenStreetMap's with those that programs of Microsoft and Google drew from satellite pictures; they take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older villages. The land that the "
    "summer flood reached is what lies less than 69.5 metres above the sea on the river's side of the desert edge. Trees are laid out by chance, thickest near the river and the villages."
)
UNCERTAINTY = (
    "Most of the ancient town lies under the village of today or was dug away for its earth, so its edges, how full it was in each century and all its streets are estimates, and "
    "no single house before about 1975 is evidence of a house in that place. Scholars date the kings before 664 BCE some years to a century differently. The places of the "
    "tombs of Iry-Hor, Ka, Narmer, Aha, Djer, Djet and Anedjib, of tomb U-j, of the smaller enclosures, the chapels, the boats and the brewery can be off by tens of metres, that of the brewery by hundreds. "
    "How the tombs looked above the ground is debated, and their mounds are drawn after one idea. The number of small graves around each royal tomb is close to the published one, but not the place of each. Of the temple of Osiris "
    "only foundations are known, and its form in each age is an estimate, as are most heights of walls and roofs. How much of each ruin stood in each century is mostly not known. A heap in a cemetery stands for many graves. "
    "The flood that covered the plain each summer until the 1960s is not drawn. The ground is today's at all dates, but for the pit of the Osireion before it was dug out; it comes from a model of the surface and "
    "can be wrong by several metres, and cliffs look less steep than they are."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def abydos(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ABYDOS):
        return [_abydos(record, data_dir, data_dir / "web" / release)]


def dug_out(heights: ground.Ground, entry: dict, top: float) -> ground.Ground:
    """The finer ground with the pit of the Osireion, whose rim lies `top` metres above the sea. The coarser grid has cells of 20 metres and keeps the ground as it was."""
    shape, (x, y) = entry["shape"], place.spot(entry["at"])
    # The walls of the pit stand inside its edge, so that the ground falls behind them.
    pit = place.rectangle(x, y, shape["width"] - 8, shape["depth"] - 8, entry["turn"])
    lower = ground.levelled(heights, [(pit, top - shape["sunk"] - 1.5)], margin=1.0)
    return ground.Ground(heights.all, lower.inner, heights.fine)


def plots(area: BaseGeometry, seed: int = 1985) -> list[shapely.Polygon]:
    """A stretch of desert that pumps water, cut into fields with tracks of sand between them, of which some lie dry."""
    rng, middle = np.random.default_rng(seed), area.centroid
    turned = affinity.rotate(area, -TILT, origin=middle)
    left, low, right, high = turned.bounds
    found, y = [], low
    while y < high:
        deep, x = rng.uniform(130, 260), left - rng.uniform(0, 100)
        while x < right:
            wide = rng.uniform(120, 420)
            # Whole stretches lie dry together, and single plots among the others.
            if rng.random() < 0.9 and np.sin(x / 430 + 1.3 * seed) * np.sin(y / 390) < 0.72:
                found.append(shapely.box(x + 3, y + 3, x + wide - 3, y + deep - 3))
            x += wide
        y += deep
    return place.polygons(affinity.rotate(shapely.union_all(found), TILT, origin=middle).intersection(area))


def _abydos(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_egypt.SOURCE_ID, osm_egypt.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The map has parts of the ruins as cemeteries and parks, but nothing grows there.
    ruins = shapely.union_all([place.area(area) for area in geography["site"]])
    green = [(shape, dense) for shape, dense in green if shape.intersection(ruins).area < shape.area / 2]
    nile, water = river.today(features, inland)
    waters = river.waters(geography, nile, water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    smooth = relief(surface, terrain.bare(surface, nile), nile, shapely.Polygon())
    desert = shapely.union_all([place.area(area) for area in geography["desert"]])
    valley = plain(smooth, geography["plain"]).difference(desert).buffer(0)
    heights = cliffs(surface, smooth, shapely.union_all([valley, nile, *(place.area(area) for area in geography["smoothed"])]).buffer(60).buffer(0))
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    sloping(marks, heights, ON_SLOPES)
    sunken = next(e for e in entries if e["id"] == "osireion")
    now = dug_out(heights, sunken, next(m["at"][2] for m in marks if m["id"] == "osireion"))
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", now.all)
    ground.write_heights(folder / "inner.webp", now.inner)
    ground.write_heights(folder / "ground-before.webp", heights.all)
    ground.write_heights(folder / "inner-before.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, nile)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, closed)
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # Today's villages were built over the heaps that lay in their place.
    under = shapely.union_all([b.shape.buffer(20) for b in standing])
    shapely.prepare(under)
    houses = [replace(b, end=LEVELLED) if b.end == place.NOW and not b.paved and b.start < LEVELLED and under.intersects(b.shape) else b for b in houses]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    tilled = cairo_modern.fields(valley, water, standing)
    ground.write_land(folder / "land.webp", [water], [*(s for s, _ in green), *irrigated(features, valley), *(plot for area in geography["watered"] for plot in plots(place.area(area)))], tilled, valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1897, old_from=1880, motorways_from=1985, water=water.buffer(-3), tolerance=1.5)
    # A street ends at the water of its own age, which is today's after the last one.
    last = waters.ages[-1][0]
    streets = [way for s in geography["streets"] for way in city.streets([s], waters.today if place.year(s["from"]) > last else waters.before(max(place.year(s["from"]), place.here().first + 1)))]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ground_before": {"until": place.year(geography["pit"]), "path": f"{record.id}/ground-before.webp", "inner": f"{record.id}/inner-before.webp"},
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Abydos", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": abydos}
