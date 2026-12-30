"""The Potomac, the Anacostia and the other waters of Washington through time.

Today's outlines are OpenStreetMap's. Before the Army's engineers dredged the Potomac flats into land from 1882 on, the
river came up to the foot of the Washington Monument, and the Anacostia was wide and shallow until its flats were filled
from 1902 on. `river` in content/washington/geography.yaml has these areas with the year until which each was water, and
`dug` has the canals, basins and pools with the years they held water, as London's waters.py reads them.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place, shores
from atlas.derivations.london import waters as london
from atlas.importers.osm import Feature

# The pictures of the water until each of these years: before the city, the canal through it, the flats before and while
# they were filled, the islands and the airport. Today's water comes after the last.
AGES = (1790, 1814, 1871, 1889, 1904, 1916, 1938)
# What the geography does not name shows from this year on.
OTHERS = 1900
# The water lies at about this height where the tide reaches, about half its range of a metre above NAVD88's zero.
TIDE = 0.4
# How many times finer than the ground the distance to the rivers is measured. Odd, so that cells share middles.
FINE = 5
# Square metres of the smallest pool that is water on the map.
BASIN = 5000
# Points in the tidal rivers. OpenStreetMap calls Rock Creek and parts of the C&O Canal rivers too, and only what
# touches these points is the river.
RIVERS = ((38.8650, -77.0450), (38.8000, -77.0350), (38.9000, -77.0650), (38.8700, -76.9950), (38.8700, -77.0230), (38.9200, -77.1050))


def rivers(features: list[Feature], points: tuple[tuple[float, float], ...] = RIVERS) -> BaseGeometry:
    """The Potomac, the Washington Channel and the Anacostia, or the rivers of another city that touch its `points`."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    parts = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features
             if f.shape.geom_type.endswith("Polygon") and f.tags.get("natural") == "water" and f.tags.get("water") == "river"]
    joined = shapely.union_all([p for p in parts if not p.is_empty]).buffer(4).buffer(-4)
    seeds = [shapely.Point(place.spot(p)) for p in points]
    return shapely.union_all([p for p in place.polygons(joined) if any(p.buffer(30).contains(s) for s in seeds)])


def basins(features: list[Feature]) -> list[BaseGeometry]:
    """Pools and basins larger than BASIN, such as the Reflecting Pool, which city.land leaves out as fountains."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    parts = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if f.shape.geom_type.endswith("Polygon")
             and f.tags.get("natural") == "water" and f.tags.get("water") in ("basin", "reflecting_pool")]
    return [p for part in parts for p in place.polygons(part) if p.area > BASIN]


def waters(features: list[Feature], geography: dict, river: BaseGeometry, inland: list[BaseGeometry]) -> shores.Waters:
    """The water of each age, by London's rules, with each canal of `canals` as a basin as wide as it was."""
    dug = [*geography["dug"], *({"name": c["name"], "from": c["from"], "to": c["to"], "area": canal(c)} for c in geography["canals"])]
    return london.waters(features, {**geography, "dug": dug}, river, inland, AGES, OTHERS)


def canal(entry: dict) -> list[list[float]]:
    """A canal's line, as wide as the canal, as places on the globe."""
    shape = place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="flat").simplify(1)
    lon, lat = place.to_globe(*np.array(shape.exterior.coords).T)
    return [[float(a), float(o)] for a, o in zip(lat, lon, strict=True)]


def floored(heights: ground.Ground, river: BaseGeometry, margin: float = 18.0) -> ground.Ground:
    """The ground with the rivers as a floor at the tide's height, sloping back beside them, since the source draws the
    banks smoothed into the water. It is London's levelling (city/ground.py) with each cell's distance to the water
    measured on a finer grid, because the Potomac's banks have tens of thousands of points."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        # On cells five times finer, whose middle ones lie on the grid's cells.
        fine = step / FINE
        water = rasterize([p for p in place.polygons(river) if p.area > 15_000], (grid.shape[0] * FINE, grid.shape[1] * FINE),
                          transform=Affine(fine, 0, -half, 0, -fine, half)).astype(bool)
        away = ndimage.distance_transform_edt(~water)[FINE // 2::FINE, FINE // 2::FINE] * fine
        beside = np.clip((away - step) / margin, 0, 1)
        beside = beside * beside * (3 - 2 * beside)
        grids.append(grid * beside + TIDE * (1 - beside))
    return ground.Ground(*grids)
