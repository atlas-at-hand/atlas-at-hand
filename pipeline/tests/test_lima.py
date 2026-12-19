"""Lima: the land won from the sea and the Rímac's wild bed with their years, the watered valley, and the houses of each age."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place, today
from atlas.derivations.lima import fabric, modern, water


@pytest.fixture(autouse=True)
def here():
    with place.visit(place.LIMA):
        yield


def latlon(x: float, y: float) -> list[float]:
    return [float(v) for v in place.to_globe(x, y)][::-1]


def corners(box: tuple[float, float, float, float]) -> list[list[float]]:
    w, s, e, n = box
    return [latlon(w, s), latlon(e, s), latlon(e, n), latlon(w, n)]


SEA = shapely.box(-13_000, -13_000, -5_000, 13_000)
RIVER = shapely.box(-5_000, 990, 5_000, 1_010)


def test_fills_are_sea_until_their_year_and_a_band_keeps_only_the_beach():
    fills = [{"name": "Port", "year": 1934, "area": corners((-5_400, -500, -4_800, 500))},
             {"name": "Beach", "year": 1985, "band": 100, "area": corners((-5_500, -3_000, -4_000, -2_000))}]
    waters = water.waters(SEA, RIVER, fills)
    port, beach, cliff = shapely.Point(-4_900, 0), shapely.Point(-4_950, -2_500), shapely.Point(-4_500, -2_500)
    assert waters.before(1900).contains(port) and not waters.before(1950).contains(port)
    assert waters.before(1980).contains(beach) and not waters.today.contains(beach)
    # The band leaves the land above the beach to the land.
    assert not waters.before(1980).contains(cliff)
    assert waters.land_since(port) == 1934 and waters.land_since(shapely.Point(0, 0)) is None


def test_the_rimac_ran_wider_until_it_was_walled():
    waters = water.waters(SEA, RIVER, [])
    bank = shapely.Point(0, 1_018)
    assert waters.before(1900).contains(bank) and not waters.before(1950).contains(bank)
    assert water.WALLED in waters.years


def test_the_sea_lies_at_nought_and_the_land_above_it():
    size = 40
    heights = ground.Ground(np.full((size, size), -3.0), np.full((size, size), 0.2))
    level = water.sea_level(heights, SEA)
    assert level.all[size // 2, 0] == 0 and level.all[size // 2, -1] == 1.0
    assert level.inner.min() == 1.0


def test_only_low_flat_land_inside_the_area_is_watered():
    size = 200
    step = 2 * place.HALF / size
    x = np.linspace(-place.HALF + step / 2, place.HALF - step / 2, size)
    # A plain rising to the east and a steep hill in its north.
    grid = np.tile(100 + (x + place.HALF) / 2 * 0.03, (size, 1))
    grid[:40, 120:160] = 900
    valley = water.irrigated(ground.Ground(grid, grid[:10, :10]), shapely.box(-10_000, -10_000, 10_000, 10_000), shapely.Polygon(), 450, 6)
    assert valley.contains(shapely.Point(-5_000, 0))
    assert not valley.contains(shapely.Point(3_000, 11_000))
    assert not valley.contains(shapely.Point(12_000, 0))


def test_houses_before_the_spanish_are_compounds_of_adobe_and_after_them_patio_houses():
    rng = np.random.default_rng(3)
    lot = shapely.geometry.polygon.orient(shapely.box(0, 0, 24, 20))
    old = [b for _ in range(30) for b in fabric.house("village", lot, 1200, 1535, rng)]
    assert old and {b.kind for b in old} == {"adobe"} and all(not b.paved and b.height < 3 for b in old)
    core = [b for _ in range(30) for b in fabric.house("core", lot, 1700, 1746, rng)]
    assert {b.kind for b in core} <= {"bayed", "mudbrick"} and "bayed" in {b.kind for b in core}


def test_todays_houses_take_styles_by_age_and_height():
    square = shapely.box(0, 0, 12, 12)

    def kind(year: int, height: float, old: bool = False) -> str:
        row = today.Outline("w1", {"building": "yes", "height": str(height)}, square, square.centroid)
        return modern.looks(row, year, 6, old=old, rng=np.random.default_rng(year))[0]

    assert kind(1820, 8, old=True) == "bayed" and kind(1820, 8) in ("bayed", "mudbrick")
    assert kind(1930, 9) in ("villa", "khedival", "bayed")
    assert kind(1990, 80) in ("glass", "slab") and kind(1980, 24) in ("flats", "slab")
    assert kind(1990, 7) in ("redbrick", "painted", "dusty")
