"""Meroë in today's Sudan, the royal city of Kush by the Nile, with the pyramids of its kings and queens on the edge of the hills, from
the round huts of the 10th century BCE to our time, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the old bed of the river, the walls and the quarters are written by hand in content/meroe. The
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
from atlas.derivations.memphis import plain
from atlas.derivations.meroe import fabric, modern, river, trees
from atlas.importers import copernicus_dem, osm_sudan
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_sudan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's villages.
LATER = 1700
# The codes of the older cover start with the first huts and have steps of 11 years, so that they reach LATER.
OLD_YEARS = (-960, 11)
# The names of the place: each is shown until its year, and today's after the last. The first is the city's own, as its people wrote it.
NAMES = [{"name": "Medewi (Meroë)", "until": 400}, {"name": "The ruins of Meroë", "until": 1899}]
# Landmarks without a name of their own: the small pyramids of nobles in the West Cemetery.
MINOR = "minor"

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids: steep pyramids with a chapel before each, temples with pylons and "
    "columns, palaces, the basin of the Royal Baths, furnaces and heaps of slag. The city's buildings stand where the plan in the nomination to "
    "UNESCO and John Garstang's plan of 1910 have them, fitted to OpenStreetMap within about 26 metres, and the pyramids of the North Cemetery within 3. "
    "Those of the South and the West Cemetery stand on outlines of today's maps. The kings and queens follow a list of 2021 by Josefine Kuckertz, as "
    "Wikipedia gives it. The Nile runs closer to the city until about 1955, after the plan of 1910 and an article by Pawel Wolf of 2015. Today's buildings "
    "are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs of Google and Microsoft drew from satellite pictures. "
    "Earlier houses are laid out by rule in quarters drawn by hand, as many in each century as each quarter is thought to have had. Trees are laid "
    "out by chance: thorn trees on the plain, thicker in ancient times, and groves by the Nile."
)
UNCERTAINTY = (
    "Only a small part of the city has been dug out. Its houses, streets and edges, how full it was in each century, and the villages around it are estimates, and no "
    "single house before today's is evidence of a house in that place. The dates of the kings and queens are uncertain by decades, and which pyramid "
    "belongs to whom is often disputed. Heights of pyramids and buildings are estimates from their width and from what stands. Which of today's outlines is "
    "which pyramid of the South Cemetery is our own guess. When each building fell into ruin is mostly unknown; the pyramids are drawn as damaged from the 5th century on "
    "and broken from 1834, when Giuseppe Ferlini took several apart, though some lost their tops before or after. The old bed of the Nile is drawn "
    "by hand, and some scholars think that an arm once ran east of the city and made it an island, which is not drawn. No satellite data on the growth of "
    "today's villages could be had, so the year of every modern house is an estimate from its distance to an old village. The ground is today's at all "
    "dates, estimated from a model of the surface, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved"
)


def meroe(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MEROE):
        return [_meroe(record, data_dir, data_dir / "web" / release)]


def ridges(geography: dict) -> BaseGeometry:
    """The ground of the cemeteries on their hills."""
    return shapely.union_all([place.area(area) for area in geography["ridges"]])


def with_hills(surface: ground.Ground, bare: ground.Ground, hills: BaseGeometry) -> ground.Ground:
    """The bare ground, but the measured surface on the narrow ridges of the pyramids, which the search for bare ground takes for houses."""
    grids = []
    for raw, low, half in ((surface.all, bare.all, place.HALF), (surface.inner, bare.inner, place.INNER)):
        x, y = ground.centres(half, raw.shape[0])
        points = shapely.points(x.ravel(), y.ravel())
        share = np.clip(1 - shapely.distance(hills, points) / 90, 0, 1).reshape(raw.shape)
        grids.append(low * (1 - share) + raw * share)
    return ground.Ground(*grids, surface.fine)


def watered(heights: ground.Ground, top: float) -> BaseGeometry:
    """The plain by the Nile. The land rises so little here that its edge would run dead straight along the pixels, so the height it ends at sways."""
    sway = ndimage.gaussian_filter(np.random.default_rng(350).normal(size=heights.all.shape), 5)
    land = plain(ground.Ground(heights.all + sway / sway.std() * 0.45, heights.inner, heights.fine), top)
    return land.buffer(25).buffer(-50).buffer(25)


def line_of_rails(features: list[Feature]) -> list[Feature]:
    """Sudan's railway has a narrow gauge, which `today.ways` leaves out unless it is named a railway like any other."""
    return [Feature(f.id, {**f.tags, "railway": "rail"}, f.shape) if f.tags.get("railway") == "narrow_gauge" else f for f in features]


def _meroe(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = line_of_rails(city.osm(data_dir, osm_sudan.SOURCE_ID, osm_sudan.FILE))
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, _, _ = city.land(features)
    nile, water = river.today(features, inland)
    waters = river.waters(geography, nile, water)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    hills = ridges(geography)
    heights = relief(surface, with_hills(surface, terrain.bare(surface, nile), hills), nile, shapely.Polygon())
    valley = watered(heights, geography["plain"])
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    nameless = {e["id"] for e in entries if e.get(MINOR)}
    small = [{key: mark[key] for key in ("at", "turn", "shape", "phases")} for mark in marks if mark["id"] in nameless]
    marks = [mark for mark in marks if mark["id"] not in nameless]
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, nile)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    standing = landmarks.cleared(modern.buildings(rows, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 120) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, closed)
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    ruins = shapely.union_all([place.area(area) for area in geography["site"]])
    tilled = cairo_modern.fields(valley.difference(ruins), water, standing)
    ground.write_land(folder / "land.webp", [water], [], tilled, valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old = lots.outlines(geography["later"])[0][1]
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1899, old_from=1900, motorways_from=1990, water=water.buffer(-3), tolerance=1.5, earliest=1900)
    streets = city.streets(geography["streets"], waters.before(0))
    planted = trees.plant(geography, valley, waters, houses + city.taken_land(taken), shapely.union_all([quarters, hills]))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "minor": small, "lines": lines,
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Meroë", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": meroe}
