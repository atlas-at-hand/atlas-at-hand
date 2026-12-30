"""Amarna in Middle Egypt, ancient Akhetaten, the city that Akhenaten founded for the Aten in an empty bay of the cliffs about 1346 BCE and that
was left about fifteen years later, with Hermopolis and Mallawi across the Nile, from about 2000 BCE to our time, for the map close
up (atlas/derivations/city).

The landmarks' dates and sizes, the river of each age, the walls and the quarters are written by hand in content/amarna. The
river is in river.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.amarna import fabric, modern, river, trees
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.memphis import plain
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_egypt
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_egypt.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew
# into today's towns and villages.
LATER = 1700
# The codes of the older cover have steps of 15 years, of which one is that of Akhenaten's city: from 1346 to 1331 BCE.
OLD_YEARS = (-2005, 15)
# When the villages had spread over the heaps of the old city beside them, a guess.
LEVELLED = 1960
# How far from the valley the ground changes from the smoothed one to that of the model, in metres.
BLEND = 90
# The walls of the ruins that OpenStreetMap's mappers drew, in metres.
FOOT = {"width": 0.7, "height": 0.8, "surface": "earth"}
# The names of the city: each is shown until its year, and today's after the last.
NAMES = [{"name": "The bay in the cliffs", "until": -1346}, {"name": "Akhetaten", "until": -1200}, {"name": "The ruins of Akhetaten", "until": 1700}]

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids: temples of the Aten with open courts full of altars, palaces, a bridge over "
    "the road, walled estates, rows of stores, the workers' village, tomb doors and the stelae in the cliffs. The enclosures of the two temples, the King's "
    "House, the North Palace, Kom el-Nana and the doors of the southern tombs stand where OpenStreetMap's mappers drew their ruins, and the feet of the walls that are "
    "seen today are their lines. The other places are read from the descriptions of the Amarna Project and from the house numbers, which name a square "
    "of 200 metres of the German survey. No published plan was copied. Houses are laid out by rule in quarters drawn by hand: walled estates, and small "
    "houses of about 120 square metres between them. The Nile runs some hundred metres nearer to the city until about 600 CE than today. "
    "Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs of Microsoft and Google drew from satellite "
    "pictures; they take their height from the mean of their hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground "
    "since 1975, or from hand-drawn outlines of the older towns. The land that the summer flood reached is what lies less than 48 metres above the sea west of the "
    "low desert. Trees are laid out by chance, thickest near the river and the villages."
)
UNCERTAINTY = (
    "Scholars date Akhenaten's reign and the founding of the city some years differently; the years here follow a founding in 1346 BCE. When each building was begun and "
    "left within those fifteen years is mostly a guess. No ordinary house is evidence of a house in that place: their number, their size and the edges of the quarters are "
    "estimates, and houses that are known by number can be a hundred metres off. The part of the city by the river, with the front of the Great Palace, most of the "
    "North Riverside Palace, the harbour and the stores, lies under fields and is an estimate. Heights of walls and roofs are estimates, since little stands above the shoulder. "
    "Where the Nile ran then is uncertain. The places of the boundary stelae except U, of the cemeteries, the Desert Altars, the Stone Village and Maru-Aten are read from "
    "descriptions and can be hundreds of metres off. A heap in a cemetery stands for about ten graves. When the stones of the temples were carried away, and how "
    "much of the ruins stood in each later century, is not known. Hermopolis, Mallawi and the villages before our time are drawn as signs of towns "
    "whose houses nobody knows. The flood that covered the fields each summer until the 1960s is not drawn. The ground is today's at all dates; it comes from a model of the "
    "surface and can be wrong by several metres, and cliffs look less steep than they are."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def amarna(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.AMARNA):
        return [_amarna(record, data_dir, data_dir / "web" / release)]


def cliffs(surface: ground.Ground, smooth: ground.Ground, low: BaseGeometry) -> ground.Ground:
    """The smoothed ground in the valley, where houses and palms stand in the model of heights, and the model's own in the desert,
    where nothing stands and smoothing would wear down the cliffs."""
    shapely.prepare(low)
    grids = []
    for raw, soft, half, middle in ((surface.all, smooth.all, place.HALF, (0.0, 0.0)), (surface.inner, smooth.inner, place.INNER, surface.fine)):
        x, y = ground.centres(half, raw.shape[0], middle)
        inside = shapely.contains_xy(low, x.ravel(), y.ravel()).reshape(x.shape)
        share = np.clip(ndimage.gaussian_filter(inside.astype(float), BLEND / (2 * half / raw.shape[0]) / 2), 0, 1)
        grids.append(share * soft + (1 - share) * raw)
    return ground.Ground(*grids, surface.fine)


def sloping(marks: list[dict], heights: ground.Ground, forms: tuple[str, ...] = ("graves",)) -> None:
    """Gives each cemetery, or each field of another of these forms, the heights of the ground under it, every 20 metres or so from its back left corner, so that its graves lie on the slope."""
    for mark in marks:
        shape, (x, y, z), a = mark["shape"], mark["at"], np.radians(mark["turn"])
        if shape.get("form") not in forms:
            continue
        right, ahead = np.meshgrid(*(np.linspace(-size / 2, size / 2, max(2, round(size / 20) + 1)) for size in (shape["width"], shape["depth"])))
        under = heights.at((x + np.cos(a) * right + np.sin(a) * ahead).ravel(), (y - np.sin(a) * right + np.cos(a) * ahead).ravel()) - z
        shape["relief"] = np.round(under.reshape(right.shape), 1).tolist()


def ruined(features: list[Feature], geography: dict) -> list[dict]:
    """The walls of the ruins on OpenStreetMap, as entries of `walls`."""
    walls = [place.plane(f.shape) for f in features if f.tags.get("barrier") == "wall" and f.shape.geom_type == "LineString"]
    out = []
    for entry in geography["walls_of_today"]:
        box = place.area(entry["area"])
        shapely.prepare(box)
        out.append({"name": entry["name"], "from": entry["from"], "to": entry["to"], **FOOT, "lines": [w for w in walls if box.contains(w)]})
    return out


def irrigated(features: list[Feature], valley: BaseGeometry) -> list[shapely.Polygon]:
    """The fields that pumps water since the 1960s, on ground that the flood never reached."""
    fields = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("landuse") in ("farmland", "orchard") and f.shape.geom_type.endswith("Polygon")]
    return [part for part in place.polygons(shapely.union_all(fields).difference(valley.buffer(5))) if part.area > 2000]


def _amarna(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_egypt.SOURCE_ID, osm_egypt.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    # The map has parts of the ruins as cemeteries and parks, but nothing grows there.
    ruins = shapely.union_all([place.area(area) for area in geography["site"]])
    green = [(shape, dense) for shape, dense in green if shape.intersection(ruins).area < shape.area / 2]
    nile, water = river.today(features, inland)
    waters = river.waters(geography, nile, water, river.arm(features))
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    smooth = relief(surface, terrain.bare(surface, nile), nile, shapely.Polygon())
    desert = shapely.union_all([place.area(area) for area in geography["desert"]])
    bank = shapely.union_all([place.area(area) for area in geography["bank"]])
    valley = plain(smooth, geography["plain"]).union(bank).difference(desert).buffer(0)
    heights = cliffs(surface, smooth, shapely.union_all([valley, nile]).buffer(60).buffer(0))
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    sloping(marks, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *ruined(features, geography)]}, features, heights, nile)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    akhetaten = fabric.city(geography, closed)
    towns = fabric.towns(geography, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in [*geography["city"], *geography["towns"]]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, closed)
    before = landmarks.cleared([*river.on_land(akhetaten.houses, waters), *akhetaten.ruins, *towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # Today's villages were built over the heaps that lay in their place.
    under = shapely.union_all([b.shape.buffer(20) for b in standing])
    shapely.prepare(under)
    houses = [replace(b, end=LEVELLED) if b.end == place.NOW and not b.paved and under.intersects(b.shape) else b for b in houses]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    tilled = cairo_modern.fields(valley, water, standing)
    ground.write_land(folder / "land.webp", [water], [*(s for s, _ in green), *irrigated(features, valley)], tilled, valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1875, old_from=1880, motorways_from=1985, water=water.buffer(-3), tolerance=1.5)
    # A street ends at the water of its own age, which is today's after the last one.
    last = waters.ages[-1][0]
    streets = [way for s in geography["streets"] for way in city.streets([s], waters.today if place.year(s["from"]) > last else waters.before(max(place.year(s["from"]), place.here().first + 1)))]
    planted = trees.plant(green, geography, valley, waters, houses, city.taken_land(taken), akhetaten.trees)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "names": NAMES, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Amarna", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(akhetaten.houses):,} of Akhetaten), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": amarna}
