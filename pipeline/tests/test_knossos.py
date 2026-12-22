"""What Knossos has that other cities do not: a palace drawn room by room, a coast that stood farther out before the Bronze
Age, and towns of six ages on the same hill."""

import numpy as np
import pytest
import shapely

from atlas.derivations import knossos
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.knossos import fabric, water


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.KNOSSOS):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [spot(x0, y0), spot(x1, y0), spot(x1, y1), spot(x0, y1)]


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return height(x, y).astype(float)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 512))


def test_the_coast_lay_farther_out_before_the_bronze_age_and_the_harbour_came_later():
    sea = shapely.box(-13_000, 3_600, 13_000, 13_000)
    geography = {"waters": [{"name": "Mole", "water": [["7000 BCE", 1523]], "area": ring(-1_900, 3_400, -1_700, 3_560)}]}
    ages, sunk = water.ages(geography, sea, sea)
    assert ages.years == [-2999, 1, 1523]
    beach = shapely.Point(0, 3_650)
    # The strip along the shore is land until the first century, and wider still before 3000 BCE.
    assert not ages.before(-4_000).contains(beach) and not ages.before(-1_000).contains(beach) and ages.before(1_500).contains(beach)
    assert ages.before(-4_000).distance(shapely.Point(0, 3_700)) > ages.before(-1_000).distance(shapely.Point(0, 3_700))
    # The mole is water until it was built, and land after it.
    mole = shapely.Point(-1_800, 3_500)
    assert ages.before(1_500).contains(mole) and not ages.today.contains(mole)
    assert sunk.contains(beach)


def test_a_town_of_six_ages_builds_in_the_style_of_each_year():
    shape = shapely.box(-8, -8, 8, 8)
    rng = np.random.default_rng(3)
    kinds = {year: fabric.house(style, shape, year, year + 100, rng).kind
             for style, year in (("hut", -6_500), ("minoan", -1_500), ("minoan", -400), ("minoan", 150),
                                 ("minoan", 700), ("candia", 1_400), ("candia", 1_750), ("candia", 1_900), ("village", 1_600))}
    assert kinds[-6_500] == "mudbrick" and kinds[-1_500] == "minoan"
    assert kinds[-400] == "house" and kinds[150] in ("house", "domus") and kinds[700] == "byzantine"
    assert kinds[1_400] == "venetian" and kinds[1_750] in ("plastered", "whitewashed") and kinds[1_900] in ("neoclassical", "plastered")
    assert kinds[1_600] in ("whitewashed", "mudbrick")


def test_a_burned_town_leaves_heaps_and_the_dug_ground_keeps_its_footings():
    geography = {
        "towns": [{"name": "The town on the hill", "style": "minoan", "lot": 200, "area": ring(-80, -80, 80, 80),
                   "levels": [["1700 BCE", 0], ["1690 BCE", 0.9], ["1352 BCE", 0.9], ["1348 BCE", 0]]}],
        "excavated": [{"area": ring(-80, -80, 0, 80), "from": 1900}], "streets": [],
    }
    houses = fabric.towns(geography, _ground(lambda x, _: x * 0 + 60))
    heaps = [h for h in houses if h.kind == "ruin"]
    footings = [h for h in houses if h.kind == "inca"]
    lived = [h for h in houses if h.kind == "minoan"]
    assert lived and heaps and footings
    assert max(h.end for h in lived) <= -1349 + 62
    assert all(h.start == 1900 and h.end == place.NOW and h.shape.centroid.x < 1 for h in footings)


def test_the_rooms_of_the_palace_take_their_ground_and_the_pits_are_round():
    wing = {"kind": "minoan", "width": 22, "depth": 11, "height": 7, "blocks": [[0, 0, 22, 11, 7]]}
    assert landmarks.footprint(wing, "whole", 0, 0, 0, None).area == pytest.approx(22 * 11)
    pit = landmarks.footprint({"kind": "kouloura", "diameter": 5.2, "height": 0.8}, "whole", 0, 0, 0, None)
    assert pit.area == pytest.approx(np.pi * 2.6**2, rel=0.05)
    assert {"minoan", "kouloura", "theatral", "horns", "lobed"} <= landmarks.KINDS
    assert "minoan" in landmarks.LEVEL and "theatral" in landmarks.LEVEL


def test_the_city_s_names_and_its_oldest_cover_reach_its_first_years():
    assert [n["until"] for n in knossos.NAMES] == sorted(n["until"] for n in knossos.NAMES)
    first, step = knossos.OLD_YEARS
    assert first < place.KNOSSOS.first and first + 254 * step >= knossos.LATER
