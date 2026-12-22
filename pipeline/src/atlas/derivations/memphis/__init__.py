"""Memphis in Egypt, the White Walls of the first kings, with the cemeteries on the edge of the desert west of it: Saqqara, Abusir and
Dahshur, and Helwan across the Nile, from about 3100 BCE to our time, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the river of each age, the walls and the quarters are written by hand in content/memphis. The
river is in river.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.memphis import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_egypt
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_egypt.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew
# into today's Luxor and its villages.
LATER = 1700
# Shapes that the model of heights has as hills, and how many metres beside them it still does: its cells are 30 metres wide.
MOUNDS, BESIDE = {"cased", "steppyramid", "bentpyramid", "heap"}, 45
# The codes of the older cover start before the first town and have steps of 19 years, so that they reach LATER.
OLD_YEARS = (-3110, 19)
# The names of the city: each is shown until its year, and today's after the last.
NAMES = [{"name": "Inebu-hedj (White Walls)", "until": -2280}, {"name": "Men-nefer", "until": -332}, {"name": "Memphis", "until": 640},
         {"name": "Manf", "until": 1799}]

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids: pyramids with steps, with smooth sides or fallen into heaps, tombs with "
    "niches, temples with courts of columns, giants, sphinxes and the doors of tombs under the ground. Their places are those of the ruins that "
    "OpenStreetMap's mappers drew, or the coordinates of articles on them. The Nile runs close to the eastern edge of the city until about "
    "700 CE and then moves east in two steps to its bed of today, after the Survey of Memphis of the Egypt Exploration Society. A western arm runs along the "
    "desert in the Old Kingdom and shrinks to a channel, after an article of 2024 on the Ahramat Branch. The oldest town is drawn on the bank of "
    "this arm below North Saqqara, where that survey looks for it, and the later city around the temple of Ptah. Today's buildings are the "
    "outlines of Overture Maps, which joins OpenStreetMap's with those that programs of Microsoft and Google drew from satellite pictures; they take "
    "their height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, "
    "or from hand-drawn outlines of the older towns. Earlier houses are laid out by rule in quarters drawn by hand, as many in each century as each "
    "quarter is thought to have had. The land that the summer flood reached is what lies less than 28 metres above the sea. Trees are laid out by "
    "chance, thickest near the river and the villages."
)
UNCERTAINTY = (
    "The living town of Memphis lies under fields, palms and villages and is hardly known. Where the oldest town lay, its wall, the first temple of Ptah, the edges of "
    "the city, how full it was in each century and all its streets are estimates, and no single house before about 1975 is evidence of a house in that "
    "place. Of the great temple of Ptah only the west hall is known; its court and its house of the god are drawn after other temples. The old beds of the "
    "Nile, its western arm, the harbours and the years in which they changed are estimates and can be wrong by hundreds of metres and by centuries. "
    "Scholars date the kings before 664 BCE some years to a century differently. When a pyramid or temple lost its casing and its stones, and how "
    "much of it stood in each century, is mostly not known. Heights of walls and roofs without a published figure are estimates. Fields of small tombs are "
    "drawn as signs, not grave by grave, and shafts, galleries and causeways cut into the ground only by their doors. The flood that covered the plain each "
    "summer until the 1960s is not drawn. The ground is today's at all dates, although the plain has risen by several metres since the pyramids were "
    "built; it is estimated from a model of the surface and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def memphis(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MEMPHIS):
        return [_memphis(record, data_dir, data_dir / "web" / release)]


def mounds(entries: list[dict], features: list) -> BaseGeometry:
    """The ground under each pyramid that still stands and beside it as far as the cells of the model reach."""
    outlines = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")}
    out = []
    for entry in entries:
        shape = entry["shape"]
        if shape["kind"] in MOUNDS:
            wide, deep = shape.get("side", shape.get("width")), shape.get("side", shape.get("depth"))
            at = landmarks.spot_of(entry, outlines.get(entry.get("osm")))
            out.append(place.rectangle(*at, wide, deep, entry["turn"]).buffer(BESIDE, join_style="mitre"))
    return shapely.union_all(out)


def plain(heights: ground.Ground, top: float) -> BaseGeometry:
    """The land of the valley that the flood of the Nile reached: all ground lower than `top` that hangs together with the river's."""
    from affine import Affine
    from rasterio.features import shapes

    grid = ndimage.gaussian_filter(heights.all, 2)
    step = 2 * place.HALF / grid.shape[0]
    low = ndimage.binary_opening(grid < top, iterations=3)
    found = [shapely.geometry.shape(s) for s, v in shapes(low.astype(np.uint8), transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if v == 1]
    # Mounds of towns, old and new, and the banks of the canals stand in the plain and belong to it.
    whole = shapely.union_all([shapely.Polygon(s.exterior).simplify(step) for s in found if s.area > 3_000_000])
    return shapely.make_valid(whole).buffer(0)


def _memphis(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_egypt.SOURCE_ID, osm_egypt.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The map has parts of the desert with the tombs as cemeteries, but nothing grows there.
    ruins = shapely.union_all([place.area(area) for area in geography["site"]])
    green = [(shape, dense) for shape, dense in green if shape.intersection(ruins).area < shape.area / 2]
    nile, water = river.today(features, inland)
    waters = river.waters(geography, nile, water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    # The model of heights holds the pyramids as hills. They are taken out before the ground is smoothed, or pits would stay around them.
    level = relief(surface, surface, nile, mounds(entries, features))
    heights = relief(surface, terrain.bare(level, nile), nile, shapely.Polygon())
    valley = plain(heights, geography["plain"])
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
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
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    # The ground around the ruins that is kept open today is no field.
    kept = [shape for shape, first, last in squares if first < LATER and last == place.NOW]
    tilled = cairo_modern.fields(valley.difference(shapely.union_all(kept)), water, standing)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], tilled, valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1875, old_from=1880, motorways_from=1985, water=water.buffer(-3), tolerance=1.5)
    # A street ends at the water of its own age, which is today's after the last one.
    last = waters.ages[-1][0]
    streets = [way for s in geography["streets"] for way in city.streets([s], waters.today if place.year(s["from"]) > last else waters.before(max(place.year(s["from"]), place.here().first + 1)))]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Memphis", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": memphis}
