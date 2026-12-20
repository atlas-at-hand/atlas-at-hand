"""Uppsala: the water of each age as the land rose, faster than at Stockholm, and the content inside the plane."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.stockholm import waters as stockholm
from atlas.derivations.uppsala import waters


@pytest.fixture(autouse=True)
def uppsala():
    with place.visit(place.UPPSALA):
        yield


def test_the_water_falls_faster_than_at_stockholm():
    levels = [stockholm.rise(year, waters.RISE) for year in (-1000, 0, 800, 1273, 1500, 1800, 2026)]
    assert levels == sorted(levels, reverse=True)
    assert levels[-1] == 0
    for year in (-1000, 500, 1000, 1300, 1700):
        assert stockholm.rise(year, waters.RISE) > stockholm.rise(year)
    # Stockholm's own curve is the default.
    assert stockholm.rise(1300) == stockholm.rise(1300, stockholm.RISE)


def _ramp() -> ground.Ground:
    """Ground that rises one metre for every 500 metres north of a lake in the south."""
    def grid(half, cells):
        x, y = ground.centres(half, cells)
        return np.clip((y + 8000) / 500, 0, None)
    return ground.Ground(grid(place.HALF, 260), grid(place.INNER, 64))


def test_the_lake_reached_further_north_with_uppsalas_curve():
    lake = shapely.box(-place.HALF, -place.HALF, place.HALF, -8000)
    # About 5.8 metres higher before 1000, so the shore lay 2.9 km further north.
    wet = stockholm.Rising(_ramp(), _ramp(), lake, waters.RISE).water(1000)
    assert wet.contains(shapely.Point(0, -5300)) and not wet.contains(shapely.Point(0, -4800))
    assert not stockholm.Rising(_ramp(), _ramp(), lake).water(1000).contains(shapely.Point(0, -5300))


def test_the_landmarks_and_stages_lie_in_the_plane():
    for entry in place.content("landmarks"):
        if "at" in entry:
            x, y = place.spot(entry["at"])
            assert max(abs(x), abs(y)) < place.HALF, entry["id"]
    for stage in place.content("stages"):
        x, y = place.spot(stage["view"]["at"])
        assert max(abs(x), abs(y)) < place.HALF, stage["title"]


def test_no_age_ends_more_than_half_a_metre_below_its_drawn_level():
    ages = [year for year in waters.AGES if year >= 0]
    for first, last in zip(ages, [*ages[1:], 1850], strict=True):
        assert stockholm.rise(first, waters.RISE) - stockholm.rise(last, waters.RISE) <= 0.5 + 1e-9, first


def test_roads_before_1900_were_of_earth_and_cobbled_in_the_town():
    from atlas.derivations.uppsala import _unpaved
    town = shapely.box(-100, -100, 100, 100)
    inside = {"from": 1280, "to": place.NOW, "width": 8.5, "surface": "asphalt", "points": [[-50, 0], [50, 0]]}
    outside = {**inside, "from": 1800, "points": [[500, 0], [600, 0]]}
    rail = {**inside, "surface": "rail", "from": 1866}
    roads = _unpaved([inside, outside, rail], town)
    assert [(r["from"], r["to"], r["surface"]) for r in roads] == [
        (1280, 1700, "earth"), (1700, 1900, "stone"), (1900, place.NOW, "asphalt"),
        (1800, 1900, "earth"), (1900, place.NOW, "asphalt"), (1866, place.NOW, "rail"),
    ]


def test_the_booths_along_the_river_end_in_1702():
    from atlas.derivations.uppsala import fabric
    water = shapely.box(-10, -300, 10, 300)
    geography = {"booths": [{"from": 1200, "to": 1702, "brick": 0.3, "area": [list(place.to_globe(x, y))[::-1] for x, y in ((-60, -200), (60, -200), (60, 200), (-60, 200))]}]}
    booths = fabric._booths(geography, water.buffer(4), np.random.default_rng(1))
    assert len(booths) > 40
    assert all(1200 <= b.start < 1702 and b.end == 1702 for b in booths)
    assert all(not b.shape.intersects(water) for b in booths)


def test_the_farms_of_the_iron_age_have_long_houses():
    from atlas.derivations.uppsala import fabric
    rng = np.random.default_rng(3)
    lot = shapely.box(0, 0, 40, 25)
    for start in (600, 900):
        house = fabric.farm(None, lot, start, start + 80, rng)
        a, b, _, d = fabric.box_around(house.shape)
        sides = sorted([np.hypot(*(b - a)), np.hypot(*(d - a))])
        assert 2.9 <= sides[1] / sides[0] <= 5.1 and house.kind == "hut"
    assert fabric.farm(None, lot, 1500, 1600, rng).kind == "swedish_log"


def test_the_parts_of_a_landmark_lie_beside_it():
    # The spires, domes and porches of a facade and the towers of a fort are given by latitude and longitude.
    for entry in place.content("landmarks"):
        x, y = place.spot(entry["at"]) if "at" in entry else (None, None)
        for shape in [entry["shape"], *(p[3] for p in entry["phases"] if len(p) > 3)]:
            parts = [p["at"] for key in ("spires", "domes") for p in shape.get(key, [])] if shape["kind"] == "facade" else []
            parts += [t[:2] for t in shape["towers"]] if shape["kind"] == "fort" else []
            for part in parts:
                assert 59.7 < part[0] < 60.0 and 17.3 < part[1] < 17.9, entry["id"]
                if x is not None:
                    px, py = place.spot(part)
                    assert np.hypot(px - x, py - y) < 300, entry["id"]
