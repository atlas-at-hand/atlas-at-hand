"""Thebes in Egypt, the Waset of the Egyptians and today's Luxor: its temples on both banks of the Nile, the tombs in the hills and
the town, from the first dry ground at Karnak to our time, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the river of each age, the walls and the quarters are written by hand in content/thebes. The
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
from atlas.derivations.thebes import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_egypt
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_egypt.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew
# into today's Luxor and its villages.
LATER = 1700
# The square on the rise where the first temple stood.
RISE = "Precinct of Amun"
# The codes of the older cover start before the first town and have steps of 17 years, so that they reach LATER.
OLD_YEARS = (-2610, 17)
# The names of the city: each is shown until its year, and today's after the last.
NAMES = [{"name": "Waset", "until": -332}, {"name": "Thebes (Diospolis)", "until": 640}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: pylons with sloping towers, halls and courts of papyrus "
    "columns, chapels under a hollow moulding, terraces, obelisks, giants, sphinxes and the doors of tombs in the hills. Their places and "
    "directions are those of the ruins that OpenStreetMap's mappers drew, and the parts of a temple are set along its axis by published "
    "measures, at Karnak those of the Digital Karnak project. Dates before 664 BCE follow that project's reigns, in which Ramesses II becomes "
    "king in 1279 BCE. The Nile runs in today's bed from Roman times on. Before that it lies closer to Karnak, with an arm on each side "
    "of the plain, after an article of 2025 on cores drilled there. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that programs of Microsoft and Google drew from satellite pictures; they take their height from the mean of "
    "their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn "
    "outlines of the older town. Earlier houses are laid out by rule in quarters drawn by hand, as many in each century as each quarter is "
    "thought to have had. The land that the summer flood reached is what lies less than 80 metres above the sea. Trees are laid out by "
    "chance, thickest near the river and the villages."
)
UNCERTAINTY = (
    "The living town of ancient Thebes lies under today's Luxor and Karnak and is hardly known. Its edges, how full it was and all its streets are "
    "estimates, and no single house before about 1975 is evidence of a house in that place; only at Deir el-Medina are the outer walls of the village "
    "known. The old courses of the Nile, its arms and the year each one silted up are estimates and can be wrong by hundreds of metres and "
    "by centuries. Other scholars set dates before 664 BCE some years to some decades differently. When each temple fell into ruin, and how many of "
    "its columns and walls stood in each century, is mostly not known. Heights of walls and roofs without a published figure are estimates. "
    "Of more than a thousand tombs the best known are drawn, by their doors. The flood that covered the plain each summer until the 1960s is not "
    "drawn. The ground is today's at all dates, although the plain has risen by several metres since the temples were built; it is estimated "
    "from a model of the surface and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def thebes(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.THEBES):
        return [_thebes(record, data_dir, data_dir / "web" / release)]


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


def _thebes(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_egypt.SOURCE_ID, osm_egypt.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The map has the valleys of the tombs as cemeteries, but nothing grows there.
    ruins = shapely.union_all([place.area(area) for area in geography["site"]])
    green = [(shape, dense) for shape, dense in green if shape.intersection(ruins).area < shape.area / 2]
    nile, water = river.today(features, inland)
    waters = river.waters(geography, nile, water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = relief(surface, terrain.bare(surface, nile), nile, shapely.Polygon())
    valley = plain(heights, geography["plain"])
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    bay = shapely.Point(place.spot(geography["bay"]["at"])).buffer(geography["bay"]["radius"])
    within = [f for f in floors if bay.intersects(f[0])]
    foot = shapely.convex_hull(shapely.union_all([shape for shape, _ in within]))
    heights = ground.levelled(heights, [(foot, min(z for _, z in within))], margin=geography["bay"]["slope"])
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
    # The precincts that are still kept open are no fields. That of Amun is bare earth, and was a rise above the flood before it.
    kept = [shape for shape, first, last in squares if first < LATER and last == place.NOW]
    rise = place.area(next(s["area"] for s in geography["squares"] if s["name"] == RISE))
    tilled = cairo_modern.fields(valley.difference(shapely.union_all(kept)), water, standing)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], tilled, valley=[valley.difference(rise)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1898, old_from=1880, motorways_from=1985, water=water.buffer(-3), tolerance=1.5)
    # A street ends at the water of its own age.
    streets = [way for s in geography["streets"] for way in city.streets([s], waters.before(max(place.year(s["from"]), place.here().first + 1)))]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Thebes (Luxor)", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": thebes}
