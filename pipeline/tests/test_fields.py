"""The fields of each age that a city may give its ground instead of noise (atlas/derivations/city/fields.py)."""

import numpy as np
import pytest
import shapely
from PIL import Image

from atlas.derivations.city import fields, ground, place


@pytest.fixture(autouse=True)
def uppsala():
    with place.visit(place.UPPSALA):
        yield


def at(x: float, y: float) -> list[float]:
    """A place on the plane as [lat, lon], as geography.yaml writes it."""
    lon, lat = place.to_globe(np.array([x]), np.array([y]))
    return [float(np.asarray(lat).ravel()[0]), float(np.asarray(lon).ravel()[0])]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [at(x + dx * side / 2, y + dy * side / 2) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def farmed(pixels: np.ndarray, x: float, y: float, year: int) -> bool:
    step = 2 * place.HALF / ground.COVER_CELLS
    first, last = (codes[int((place.HALF - y) // step), int((x + place.HALF) // step)] for codes in fields.read(pixels))
    now = fields.code(year)
    return bool(first > 0 and first <= now < last)


def test_years_keep_their_order_in_twelve_bits():
    years = np.array([-4000, -1000, 0, 1299, 1300, 1301, 1700, 2026])
    codes = fields.code(years)
    assert (np.diff(codes) >= 0).all() and codes.max() < fields.LAST and codes.min() >= 1
    assert fields.code(place.NOW) == fields.LAST and fields.year(fields.LAST) == place.NOW
    # Up to two years early, never late.
    assert ((years - fields.year(codes) >= 0) & (years - fields.year(codes) < fields.STEP)).all()
    # The map's own code of a year (fieldCode in web/src/gl/cityLayer.ts) is the same.
    assert [min(4094, max(1, (y + 4002) // 2)) for y in years.tolist()] == codes.tolist()


def test_today_s_fields_near_a_village_and_drawn_fields_hold_their_years(tmp_path):
    today = [shapely.box(-1000, -200, 1000, 200), shapely.box(6000, -200, 7000, 200), shapely.box(-1000, 3000, 1000, 3400)]
    geography = {
        "villages": [
            {"name": "Near", "at": at(0, 0), "radius": 150, "levels": [[600, 0], [800, 0.2], [1700, 0.3], [1960, 0]]},
            {"name": "Left out", "at": at(0, 3200), "radius": 150, "fields": 0, "levels": [[600, 0.2]]},
        ],
        "fields": [
            # Fields on an old map, from 1300 until the town took them in 1900, over part of today's.
            {"name": "On a map", "from": 1300, "to": 1900, "area": square(4000, 0, 400)},
            {"name": "Marsh until it was drained", "from": 1880, "to": "now", "area": square(800, 0, 200)},
        ],
    }
    path = fields.write(tmp_path, geography, today)
    assert path == "uppsala/fields.webp"
    pixels = np.asarray(Image.open(tmp_path / "fields.webp"))
    assert pixels.shape == (ground.COVER_CELLS, ground.COVER_CELLS, 3)
    # Today's fields count from the first year with houses in the village, and until today, though the village is gone.
    assert not farmed(pixels, 0, 0, 700) and farmed(pixels, 0, 0, 800) and farmed(pixels, 0, 0, 2024)
    # Too far from any village, and near one that leaves its fields out.
    assert not farmed(pixels, 6500, 0, 1500) and not farmed(pixels, 0, 3200, 1500)
    assert not farmed(pixels, 4000, 0, 1200) and farmed(pixels, 4000, 0, 1300) and not farmed(pixels, 4000, 0, 1900)
    # A drawn area counts over today's farmland.
    assert not farmed(pixels, 800, 0, 1800) and farmed(pixels, 800, 0, 1900)
    # The phones' copy picks codes, as for the cover.
    half = np.asarray(Image.open(tmp_path / ground.write_half(tmp_path, "fields.webp", "codes")))
    assert set(map(tuple, half.reshape(-1, 3).tolist())) <= set(map(tuple, pixels.reshape(-1, 3).tolist()))


def test_large_fields_end_along_a_wandering_line_and_small_ones_count_whole():
    big = shapely.box(-5000, -5000, 5000, 5000)
    small = shapely.box(1200, -100, 1600, 100)
    geography = {"villages": [{"name": "Middle", "at": at(0, 0), "radius": 150, "levels": [[500, 0.2]]}]}
    (shape, start, end, by_hand), = fields.spans(geography, [big])
    assert (start, end, by_hand) == (500, place.NOW, False)
    radii = [shapely.Point(0, 0).distance(shapely.Point(p)) for p in shape.exterior.coords]
    assert fields.REACH * 0.6 < min(radii) < max(radii) < fields.REACH * 1.4 and max(radii) - min(radii) > fields.REACH * 0.3
    (shape, *_), = fields.spans(geography, [small])
    assert shape.area == pytest.approx(small.area)
