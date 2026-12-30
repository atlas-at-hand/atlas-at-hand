"""What Guangzhou has that no other city has: a river that narrows, boats moored along it, and streets with arcades."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place, shores
from atlas.derivations.guangzhou import fabric, river
from atlas.derivations.xian import gaps


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.GUANGZHOU):
        yield


BANKS = [{"year": 0, "north": [[23.13, 113.25], [23.13, 113.28]], "south": [[23.11, 113.25], [23.11, 113.28]]},
         {"year": 1000, "north": [[23.12, 113.25], [23.12, 113.28]], "south": [[23.11, 113.25], [23.11, 113.28]]}]


def test_the_river_narrows_evenly_between_two_drawn_years():
    areas = [river.between(BANKS, year).area for year in (0, 500, 1000)]
    assert areas[0] > areas[1] > areas[2]
    assert areas[1] == pytest.approx((areas[0] + areas[2]) / 2, rel=0.02)


def test_each_age_of_the_river_shows_the_bank_of_its_middle():
    ages = river.ages({"river": {"banks": BANKS, "until": [251, 1000]}})
    assert [(a["from"], a["to"]) for a in ages] == [(place.here().first, 252), (252, 1001)]
    assert ages[0]["shape"].area == pytest.approx(river.between(BANKS, (place.here().first + 251) / 2).area)


def test_the_real_river_only_narrows_at_the_old_city():
    entry = place.content("geography")["river"]
    x, _ = place.spot([23.12, 113.2645])
    strip = shapely.box(x - 50, -5000, x + 50, 5000)
    widths = [river.between(entry["banks"], place.year(b["year"])).intersection(strip).area / 100 for b in entry["banks"]]
    # The widths that the Guangzhou Daily gives for the Qin, the Song and the Qing, to a tenth.
    assert widths[0] == pytest.approx(2020, rel=0.1)
    assert all(late <= early + 25 for early, late in zip(widths, widths[1:], strict=False))


def test_houses_are_on_posts_then_of_brick_then_of_concrete():
    rng, lot = np.random.default_rng(1), shapely.box(0, 0, 14, 20)
    kinds = [{fabric.house(style, lot, year, year + 80, rng).kind for _ in range(40)} for style, year in (("town", 100), ("tube", 1800), ("town", 1925), ("villa", 1925))]
    assert not kinds[0] & {"siheyuan", "plastered"}
    assert kinds[1:] == [{"siheyuan"}, {"plastered"}, {"villa"}]


def test_a_fire_takes_only_its_share_of_the_houses():
    rng = np.random.default_rng(2)
    lot = shapely.box(-20, -20, 20, 20)
    houses = [fabric.house("tube", lot, 1700, 1900, rng) for _ in range(200)]
    ring = [[place.here().lat + dy, place.here().lon + dx] for dy, dx in ((-0.01, -0.01), (0.01, -0.01), (0.01, 0.01), (-0.01, 0.01))]
    left = fabric.fires(houses, [{"year": 1822, "share": 0.5, "area": ring}], rng)
    assert 60 < sum(b.start <= 1821 and b.end > 1825 for b in left) < 140


def test_boats_lie_on_the_river_of_their_own_years():
    wide, narrow = shapely.box(-1000, -600, 1000, 600), shapely.box(-1000, -200, 1000, 200)
    c = place.here()
    area = [[c.lat - 0.02, c.lon - 0.009], [c.lat - 0.02, c.lon + 0.009], [c.lat + 0.02, c.lon + 0.009], [c.lat + 0.02, c.lon - 0.009]]
    geography = {"boats": {"area": area, "levels": [[1000, 0.8], [1900, 0.8]], "deep": [[1000, 2]]}}
    made = fabric.boats(geography, shores.Waters(narrow, [(1500, wide)]))
    early, late = [b for b in made if b.end <= 1501], [b for b in made if b.start >= 1500]
    assert early and late
    assert all(wide.contains(b.shape.centroid) for b in early)
    assert all(narrow.contains(b.shape.centroid) for b in late)


def test_closed_ground_cut_into_squares_is_the_same_ground():
    shape = shapely.union_all([shapely.box(-9000, y, 9000, y + 20) for y in range(-9000, 9000, 900)])
    squares = gaps._squares(shape, 500)
    whole = shapely.union_all(list(squares.values()))
    assert whole.symmetric_difference(shape).area < 1


def test_the_new_shapes_take_their_land():
    tower = landmarks.footprint({"kind": "canton", "width": 77, "depth": 59, "height": 454, "top": 604}, "whole", 0, 0, 0, None)
    hall = landmarks.footprint({"kind": "zhongshan", "width": 71, "height": 52}, "whole", 0, 0, 0, None)
    assert tower.area == pytest.approx(77 * 59)
    assert hall.area == pytest.approx(71 * 71)
