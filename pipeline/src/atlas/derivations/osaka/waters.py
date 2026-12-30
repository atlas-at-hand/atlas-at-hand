"""The sea, the bay of Kawachi, the rivers and the canals of Osaka through time.

Today's outlines are OpenStreetMap's. content/osaka/geography.yaml holds the water of older times (`shores`), the land
won from the bay since the harbour works (`fills`), and the waters that were dug or led away (`dug`), which Tokyo's
code turns into the water of each age (tokyo/waters.py).
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
from affine import Affine
from rasterio import features as raster_features
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place, shores, terrain
from atlas.derivations.tokyo import waters as tokyo
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (-2000, -50, 430, 785, 1200, 1583, 1586, 1615, 1621, 1704, 1760, 1860, 1910, 1930, 1960, 1980, 2005)
# Metres between the heights looked at for a shore that follows the ground, and how far they are smoothed.
STEP, SMOOTH = 25.0, 70.0
# Islands and ponds smaller than this many square metres in such a shore come from houses and hills of today.
SPECKS = 600_000
# Ponds larger than this are waters with a history of their own, which the lists name.
POND = 120_000
# Waters whose banks lie higher than this are above the sea: the moats of the castle and ponds on the hills. The metres that
# such a water lies below its banks at least and at most.
HIGH, BELOW = 5.0, (1.0, 12.0)


def low_ground(heights: ground.Ground, level: float) -> BaseGeometry:
    """All ground lower than a height, with the heights smoothed so that no single building counts."""
    n = int(2 * place.HALF / STEP)
    middles = -place.HALF + (np.arange(n) + 0.5) * STEP
    x, y = np.meshgrid(middles, -middles)
    smoothed = ndimage.gaussian_filter(heights.at(x.ravel(), y.ravel()).reshape(x.shape), SMOOTH / STEP)
    corner = Affine(STEP, 0, -place.HALF, 0, -STEP, place.HALF)
    mask = smoothed < level
    parts = [shapely.geometry.shape(s) for s, v in raster_features.shapes(mask.astype(np.uint8), mask=mask, transform=corner) if v]
    parts = [shapely.Polygon(p.exterior, [h for h in p.interiors if shapely.Polygon(h).area > SPECKS]) for p in parts if p.area > SPECKS]
    return shapely.union_all(parts).buffer(60).buffer(-120).buffer(60).simplify(8)


def older(entries: list[dict], heights: ground.Ground) -> list[tuple[int, BaseGeometry]]:
    """The water of older times, each with the year until which it lay there."""
    out = []
    for entry in entries:
        shape = tokyo._winding(place.area(entry["area"]).buffer(120).buffer(-240).buffer(120))
        if "below" in entry:
            shape = shape.intersection(low_ground(heights, entry["below"]))
        out.append((place.year(entry["until"]), shape))
    return out


def fills(geography: dict) -> list[dict]:
    """The land won from the bay, cut to what the last of the old shores left as sea."""
    sea = place.area(max(geography["shores"], key=lambda s: place.year(s["until"]))["area"])
    return [{**entry, "shape": place.area(entry["area"]).intersection(sea)} for entry in geography["fills"]]


def _ponds(features: list[Feature], geography: dict) -> list[dict]:
    """Ponds and pools that the lists do not name: those for the fields from the first year of `ponds`, others from the second."""
    named = {name for entry in geography["dug"] for name in entry.get("osm", [])}
    fields, pools = [], []
    for f in features:
        if f.tags.get("natural") != "water" or not f.shape.geom_type.endswith("Polygon") or {f.id, f.tags.get("name")} & named:
            continue
        if f.tags.get("water") in ("river", "canal", "stream", "moat") or place.plane(f.shape).area > POND:
            continue
        (fields if f.tags.get("water") in ("pond", "reservoir") else pools).append(f.id)
    return [{"name": kind, "from": year, "osm": ids} for kind, year, ids in zip(("ponds", "pools"), geography["ponds"], (fields, pools), strict=True) if ids]


def waters(features: list[Feature], geography: dict, water: BaseGeometry, heights: ground.Ground) -> shores.Waters:
    # The corners of the islands are guesses, so they are rounded and their shores wind.
    islands = [{**i, "shape": tokyo._winding(place.area(i["area"]).buffer(-190).buffer(190))} for i in geography["islands"]]
    geography = {**geography, "islands": islands, "dug": [*geography["dug"], *_ponds(features, geography)]}
    return tokyo.waters(features, geography, water, AGES, older(geography["shores"], heights))


def raised(heights: ground.Ground, surface: ground.Ground, water: BaseGeometry) -> ground.Ground:
    """The ground with the waters of the hills at their own height, which the bare ground has at the sea's."""
    return ground.levelled(heights, [(part, level) for part, _, level in _hill_waters(heights, surface, water)], margin=7)


def _hill_waters(heights: ground.Ground, surface: ground.Ground, water: BaseGeometry) -> Iterator[tuple[shapely.Polygon, float, float]]:
    """Each water that lies high, with the heights of its banks and of the water."""
    for part in place.polygons(water):
        if not 60 < part.area < 400_000:
            continue
        banks = shapely.get_coordinates(part.buffer(22).exterior.segmentize(25))
        bank = float(np.percentile(heights.at(*banks.T), 30))
        if bank < HIGH:
            continue
        west, south, east, north = part.bounds
        x, y = (a.ravel() for a in np.meshgrid(np.arange(west, east, 6.0), np.arange(south, north, 6.0)))
        middle = shapely.contains_xy(part.buffer(-8), x, y)
        # The model of the surface has the water itself in the middle of the wider moats, and roofs and trees beside it.
        level = float(np.percentile(surface.at(x[middle], y[middle]), 15)) if middle.sum() > 20 else bank
        yield part, bank, float(np.clip(level, bank - BELOW[1], bank - BELOW[0]))


def walls(heights: ground.Ground, surface: ground.Ground, geography: dict, features: list[Feature]) -> list[dict]:
    """The stone walls that line the castle's moats, for the lines of the city, in the years the moats held water."""
    out = []
    for entry in geography["dug"]:
        if not entry.get("castle"):
            continue
        dug = moats(features, {"dug": [entry]})
        for start, end in entry.get("spans", [[entry.get("from"), "now"]]):
            for part, bank, level in _hill_waters(heights, surface, dug):
                rings = [shapely.LineString(ring) for ring in (part.exterior, *part.interiors) if ring.length > 60]
                out.append({"name": "Stone walls of the castle", "from": start, "to": end, "width": 4, "height": round(bank - level + 1.2, 1), "surface": "greybrick",
                            "joined": True, "lines": rings})
    return out


def filled(heights: ground.Ground, moats: BaseGeometry) -> ground.Ground:
    """The ground before the moats were dug: level with the land around them."""
    grids = []
    for grid, half, middle in ((heights.all, place.HALF, (0.0, 0.0)), (heights.inner, place.INNER, heights.fine)):
        x, y = ground.centres(half, grid.shape[0], middle)
        dug = shapely.contains_xy(moats.buffer(14), x.ravel(), y.ravel()).reshape(x.shape)
        land = terrain._smooth(np.where(dug, np.nan, grid), 45 * grid.shape[0] / (2 * half))
        grids.append(np.where(dug, land, grid))
    return ground.Ground(*grids, heights.fine)


def moats(features: list[Feature], geography: dict) -> BaseGeometry:
    """All moats of the castle."""
    named = {name for entry in geography["dug"] if entry.get("castle") for name in entry["osm"]}
    return shapely.union_all([shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("natural") == "water" and f.tags.get("name") in named])
