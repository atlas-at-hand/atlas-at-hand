"""The fields around Aksum. OpenStreetMap marks only one, so all land that is level enough counts as farmland, but for today's town.

A field is farmed from the first year in which people lived near enough to it: around Kidane Mehret, on Beta Giyorgis, around the city
from the 1st century and ever farther out until about 500, around each village, and everywhere by the end of the 19th century. All of it is an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from scipy import ndimage

from atlas.derivations.city import ground, place

# Land steeper than this, as rise over run, is not ploughed.
STEEP = 0.13
CELL = 50.0
# Metres from the middle of a settlement to the edge of its fields.
FARMS, TOWN, VILLAGE, HOMESTEAD = 700, 1_300, 1_900, 480
# The first fields of the city, and then so many farms around it, each with its reach. They lie by chance, and the farther out the later:
# a farm at the edge (SPREAD metres, more to the south, where the plain is) starts about 500 CE.
CITY, AROUND, REACH, SPREAD = 1_400, 110, 520, 4_600
# So many homesteads from before 1700 get fields of their own. More would take minutes to draw.
HOMESTEADS = 120
EVERYWHERE = 1890


def level(heights: ground.Ground, water: shapely.Geometry, seed: int = 1906) -> shapely.Geometry:
    """The level land, with gaps by chance that stay pasture."""
    count = int(2 * place.HALF / CELL)
    x, y = ground.centres(place.HALF, count)
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(heights.at(x.ravel(), y.ravel()).reshape(x.shape), 1), CELL))
    waste = ndimage.gaussian_filter(np.random.default_rng(seed).normal(0, 1, slope.shape), 3.5)
    flat = (slope + 0.035 * waste / waste.std() < STEEP).astype(np.uint8)
    found = shapes(flat, transform=Affine(CELL, 0, -place.HALF, 0, -CELL, place.HALF))
    land = shapely.union_all([shapely.geometry.shape(s).buffer(0) for s, value in found if value == 1])
    return land.simplify(CELL * 0.4).buffer(0).difference(water)


def _spread(seed: int = 60) -> list[tuple[float, float, int]]:
    """The places of the farms around the city, with the year in which each starts."""
    rng = np.random.default_rng(seed)
    turn, far = rng.uniform(0, 2 * np.pi, AROUND), np.sqrt(rng.uniform(0.04, 1, AROUND))
    year = 40 + 440 * far + rng.normal(0, 45, AROUND)
    return [(float(np.cos(a) * f * SPREAD), float(np.sin(a) * f * SPREAD - 900), int(max(60, y))) for a, f, y in zip(turn, far, year)]


def kept_free(marks: list[shapely.Geometry]) -> shapely.Geometry:
    """The ground of the monuments, the graves and the churches, and between those that stand close together, which nobody ploughs."""
    return shapely.union_all([m.buffer(70) for m in marks]).buffer(-40)


def farms(geography: dict, homesteads: list[dict]) -> dict:
    """The settlements in the form that city/fields.py reads. `homesteads` has the place and the first year of each."""
    def around(name: str, at: list[float], first: int, reach: float) -> dict:
        return {"name": name, "at": at, "levels": [[first, 1]], "fields": reach}

    def spot(x: float, y: float) -> list[float]:
        lon, lat = place.to_globe(x, y)
        return [float(lat), float(lon)]

    old = [h for h in homesteads if h["from"] < 1700]
    old = old[::max(1, len(old) // HOMESTEADS)]
    middles = {t["name"]: shapely.Polygon(t["area"]).centroid.coords[0] for t in geography["towns"]}
    return {"villages": [
        around("Kidane Mehret", list(middles["Early farms of Kidane Mehret"]), -760, FARMS), around("Ona Nagast", list(middles["Ona Nagast on Beta Giyorgis"]), -400, TOWN),
        around("Aksum", list(middles["Malake Aksum"]), 60, CITY), *(around(f"Farm {i}", spot(x, y), year, REACH) for i, (x, y, year) in enumerate(_spread())),
        *(around(f"Homestead {i}", spot(*h["at"]), h["from"], HOMESTEAD) for i, h in enumerate(old)), *(around(v["name"], v["at"], place.year(v["from"]), VILLAGE) for v in geography["villages"]),
        around("All the country", [place.here().lat, place.here().lon], EVERYWHERE, 4 * place.HALF),
    ]}
