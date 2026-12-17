"""The city of Samarkand, from Marakanda on the plateau of Afrasiab to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the gardens and the quarters through time are written by hand in
content/samarkand. The Zarafshan and the canals are in river.py, the houses before ours in fabric.py, today's in
modern.py, the lesser mosques in mosques.py, and the orchards of the oasis in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.samarkand import fabric, modern, mosques, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_uzbekistan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_uzbekistan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later
# grew into today's city.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 11 years, so that they reach today.
OLD_YEARS = (-710, 11)
# The water lies this many metres below its banks.
BELOW = 1.5
# The lakes of the park of the Silk Road complex at Konigil and its rowing canal, dug after the year in geography.yaml.
ROWING = {"r16887166", "r18293394", "w1083693575"}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures, with pieces of one house joined. They take their height from the mean of their hectare, "
    "as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older "
    "city. Earlier houses are laid out by rule, as many in each century as a quarter is thought to have had, with gardens between them that grow "
    "more common away from the bazaars. Afrasiab is OpenStreetMap's outline of the site, and its ramparts follow the plateau's edge. The walls "
    "of Timur's city, the citadel, the Russian town, Timur's gardens and the villages are drawn by hand. The Zarafshan, the Siab, the Dargom and "
    "the canals are today's, at all dates. The orchards of the oasis are laid out by chance over the watered land, with the trees further apart "
    "and larger than in a real orchard, so that there are fewer to draw."
)
UNCERTAINTY = (
    "Afrasiab's outline is known, but how much of it was built on in each century, where its quarters and gardens lay, and how high its walls "
    "stood are estimates; only a few of its buildings have been dug. The suburbs of the Samanids and Karakhanids south of it, the line of their "
    "wall and of Timur's wall, the citadel of Kok Saray and the Russian town are drawn from descriptions and today's streets and can be wrong by "
    "a hundred metres or more. Where Timur's gardens lay is known only roughly, and their outlines are guesses. Villages stand where places of "
    "the same name are today, but how large each was and when it began are guesses. The canals are today's: the oasis has been watered for more "
    "than two thousand years, but not each of today's canals is old, and the courses of the old ones moved. The Zarafshan's bed of gravel "
    "shifted from flood to flood. No single orchard or ordinary house before 1950 is evidence of one in that place, and the years and heights of "
    "most houses since then are estimates. The ground is today's, estimated from a model of roofs, and can be wrong by several metres. Lesser "
    "mosques have their true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def samarkand(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.SAMARKAND):
        return [_samarkand(record, data_dir, data_dir / "web" / release)]


def _outline(features: list, wanted: str) -> shapely.Polygon:
    """The largest area of an outline of OpenStreetMap, on the plane."""
    found = [place.plane(f.shape) for f in features if f.id == wanted and f.shape.geom_type.endswith("Polygon")]
    if not found:
        raise ValueError(f"OpenStreetMap has no area {wanted}")
    return max(place.polygons(shapely.make_valid(found[0])), key=lambda p: p.area)


def _mapped(geography: dict, features: list) -> tuple[shapely.Polygon, shapely.Geometry]:
    """Afrasiab's plateau and the hills, from OpenStreetMap, put into the geography where it names them."""
    plateau = None
    for town in geography["towns"]:
        if "osm" in town:
            shape = _outline(features, town["osm"]).simplify(4)
            plateau = shape
            lon, lat = place.to_globe(*np.array(shape.exterior.coords).T)
            town["area"] = [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lat, lon, strict=True)]
    for wall in geography["walls"]:
        if wall.get("plateau"):
            # The ramparts stand a little inside the plateau's edge.
            wall["lines"] = [shapely.LineString(plateau.buffer(-8).exterior.simplify(3).coords)]
    hills = shapely.union_all([_outline(features, name) for name in geography["hills"]])
    return plateau, hills


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    """The bare ground, with the rivers and canals a little below their banks.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here.
    """
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    bare = terrain.bare(surface, shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return ground.Ground(*grids)


def _canals(features: list, valley: shapely.Geometry) -> list:
    """The canals and streams that water the oasis, as lines, for the trees along them."""
    out = []
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("canal", "ditch", "stream", "river") and not f.tags.get("tunnel"):
            line = place.plane(f.shape)
            if line.length > 150 and valley.intersects(line):
                out.append(line)
    return out


def _samarkand(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_uzbekistan.SOURCE_ID, osm_uzbekistan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    plateau, hills = _mapped(geography, features)
    inland, green, _ = city.land(features)
    rowing = shapely.union_all([place.plane(f.shape) for f in features if f.id in ROWING and f.shape.geom_type.endswith("Polygon")])
    running, piped, water = river.today(features, inland, geography["river"], rowing)
    waters = river.waters(geography, running, piped, water, rowing)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # The watered land: not the hills, and not Afrasiab, which lies above the canals.
    valley = place.area(geography["valley"]).intersection(window).difference(hills).difference(plateau.buffer(-15))
    dry = Dry(waters)
    heights = _heights(data_dir, running)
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
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, old)
    # Some outlines lie over today's water, where a canal runs under a street.
    wet = shapely.prepared.prep(running.buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    standing = landmarks.cleared(modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns, lost = fabric.towns(geography, features, dry, closed)
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, dry)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1888, old_from=1871, motorways_from=1975,
                       water=running.buffer(-3), tolerance=1.5)
    # Trees line the wide streets of the Russian town and of the Soviet city.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1875) + 10) for r in roads if r["width"] >= 11 and r["from"] < 1970 and np.hypot(*r["points"][0][:2]) < 6000]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken), _canals(features, valley), avenues, lost, plateau)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Samarkand", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": samarkand}
