"""Today's farmland around Vijayanagara. OpenStreetMap has little of it, so it is every open, nearly level piece of the
plain without water, woods, rocks or houses."""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from scipy import ndimage

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building

# Ground steeper than this, as rise over run, is not ploughed. Fields smaller than this many square metres are left out.
LEVEL, SMALLEST = 0.055, 20_000
# Cells across the ground, and how many metres of houses make a cell a part of a town.
CELLS = 650


def fields(heights: ground.Ground, water: shapely.Geometry, green: list, standing: list[Building], farmland: list, ruins: shapely.Geometry) -> list[shapely.Polygon]:
    """`ruins` is the ground of the monuments, which stays open."""
    step = 2 * place.HALF / CELLS
    x, y = ground.centres(place.HALF, CELLS)
    high = ndimage.gaussian_filter(heights.at(x.ravel(), y.ravel()).reshape(x.shape), 1.2)
    dy, dx = np.gradient(high, step)
    level = np.hypot(dx, dy) < LEVEL
    houses = np.zeros((CELLS, CELLS))
    for b in standing:
        at = b.shape.centroid
        houses[int(np.clip((place.HALF - at.y) // step, 0, CELLS - 1)), int(np.clip((at.x + place.HALF) // step, 0, CELLS - 1))] += b.shape.area
    town = ndimage.uniform_filter(houses, 5) > step * step * 0.03
    closed = ground.mask([water.buffer(20), *(s for s, _ in green)], CELLS)
    open_land = ndimage.binary_opening(level & ~town & ~closed, iterations=1) | ground.mask(list(farmland), CELLS)
    open_land &= ~ground.mask([ruins], CELLS)
    found = [shapely.geometry.shape(s) for s, value in shapes(open_land.astype(np.uint8), mask=open_land, transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if value]
    return [p.buffer(25).buffer(-25).simplify(12) for p in found if p.area > SMALLEST]


def farmed(geography: dict) -> dict:
    """What city/fields.py reads: the fields drawn by hand, and the villages and suburbs whose people ploughed the land around
    them, from the first year in which they had houses. The two old towns had farmers of their own."""
    found = [{"name": v["name"], "at": v["at"], "levels": [[v["from"], 1]]} for v in geography["villages"]]
    for town in geography["towns"]:
        if town["style"] in ("village", "town"):
            middle = place.area(town["area"]).centroid
            lon, lat = place.to_globe(middle.x, middle.y)
            found.append({"name": town["name"], "at": [float(lat), float(lon)], "levels": [level for level in town["levels"] if level[1] > 0]})
    return {"villages": found, "fields": geography["fields"]}


def monuments(entries: list[dict], excavated: shapely.Geometry) -> shapely.Geometry:
    """The palaces that were dug out, the temple streets with the ground beside them, and the courts of the other landmarks."""
    out = [excavated]
    for e in entries:
        shape = e["shape"]
        wide = shape.get("width", 20)
        if shape["kind"] == "salu":
            out.append(place.rectangle(*place.spot(e["at"]), shape["length"] + 60, wide + 160, e["turn"]))
        else:
            out.append(place.rectangle(*place.spot(e["at"]), wide + 50, shape.get("depth", wide) + 50, e["turn"]))
    return shapely.union_all(out)
