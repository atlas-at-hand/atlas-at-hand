"""What Aksum has that other cities do not: houses of stone and round ones side by side, reservoirs with years of their own, today's houses
without any year, and a stela that fell, left for Rome and came back."""

import numpy as np
import pytest
import shapely

from atlas.derivations import aksum
from atlas.derivations.aksum import fabric, farmland, modern, ways
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.today import Outline
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.AKSUM):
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


FLAT = _ground(lambda x, _: x * 0 + 2130.0)


def test_the_second_stela_stands_lies_leaves_and_comes_back():
    entries = {e["id"]: e for e in place.content("landmarks")}

    def there(name: str, year: int) -> bool:
        return any(place.year(a) <= year < place.year(b) for a, b, *_ in entries[name]["phases"])

    shown = {year: (there("stela-2", year), there("stela-2-fallen", year)) for year in (300, 400, 1500, 1900, 1950, 2006, 2020)}
    assert shown == {300: (False, False), 400: (True, False), 1500: (False, True), 1900: (False, True), 1950: (False, False), 2006: (False, False), 2020: (True, False)}


def test_every_name_on_the_ground_is_of_a_kind_that_the_map_knows():
    assert {q["kind"] for q in place.content("geography")["quarters"]} <= {"hill", "quarter", "water"}


def test_a_reservoir_is_as_old_as_the_content_says_and_the_others_are_recent():
    pool, lake, pond = shapely.box(0, 0, 60, 60), shapely.box(3000, 0, 3400, 400), shapely.box(-90, -90, -80, -80)
    geography = {"reservoirs": [{"name": "Old", "at": spot(30, 30), "from": 200}], "other_reservoirs": 1999}
    wet = aksum.water(geography, [pool, lake, pond])
    assert wet.before(100).area == 0
    assert wet.before(1500).contains(pool.centroid) and not wet.before(1500).contains(lake.centroid)
    assert wet.today.contains(lake.centroid) and not wet.today.intersects(pond)


def test_the_ancient_city_has_mostly_stone_houses_and_the_later_town_mostly_round_ones():
    geography = {"towns": [{"name": "City", "area": ring(-250, -250, 250, 250), "levels": [[300, 0.8], [600, 0.8], [700, 0], [1650, 0], [1700, 0.6], [1890, 0.6]]}]}
    houses = fabric.towns(geography, shapely.Polygon(), FLAT)

    def of(year: int) -> list[str]:
        return [b.kind for b in houses if b.start <= year < b.end]

    old, late = of(500), of(1800)
    assert len(old) > 300 and len(late) > 200
    assert old.count("hut") < 0.35 * len(old) and late.count("hut") > 0.6 * len(late)


def test_no_house_stands_on_a_cliff_and_no_two_in_one_place():
    cliff = _ground(lambda x, _: 2130 + np.clip(x, 0, 60) * 1.5)
    geography = {"towns": [{"name": "City", "area": ring(-150, -150, 150, 150), "levels": [[300, 0.9], [600, 0.9]]}]}
    houses = [b for b in fabric.towns(geography, shapely.Polygon(), cliff) if b.start <= 500 < b.end]
    x = np.array([b.shape.centroid.x for b in houses])
    assert (x < 0).any() and not ((x > 18) & (x < 42)).any()
    shapes = [b.shape for b in houses]
    assert sum(s.area for s in shapes) == pytest.approx(shapely.union_all(shapes).area, rel=0.01)


def test_a_house_of_today_is_younger_the_farther_it_lies_from_the_old_town():
    rng = np.random.default_rng(3)
    near, middle, far = (np.median([modern.drawn(modern.OLD[0] + away, modern.OLD[1], rng) for _ in range(300)]) for away in (100, 1200, 3200))
    assert near < middle < far <= 2025


def test_programs_do_not_make_houses_of_the_stones_but_a_named_year_counts():
    row = Outline("w1.0", {"building": "yes", "start_date": "1965"}, shapely.box(0, 0, 12, 9), shapely.Point(6, 4))
    (house,) = modern.buildings([row], {"later": []})
    assert house.start == 1965 and house.end == place.NOW


def test_a_paved_road_was_of_earth_before():
    road = Feature("w1", {"highway": "trunk"}, shapely.LineString([spot(0, 0)[::-1], spot(500, 0)[::-1]]))
    first, later = ways.today([road], {"ways": {"named": {}, "kinds": {"trunk": 1936}, "sealed": 2000}}, shapely.Polygon())
    assert (first["from"], first["to"], first["surface"]) == (1936, 2000, "earth")
    assert (later["from"], later["to"], later["surface"]) == (2000, place.NOW, "asphalt")


def test_the_shape_that_aksum_brought_takes_its_land():
    assert "aksumite" in landmarks.KINDS
    church = landmarks.footprint({"kind": "aksumite", "form": "basilica", "width": 41, "depth": 66, "height": 21}, "whole", 0, 0, 0, None)
    assert church.area == pytest.approx(41 * 66, rel=0.05)


def test_fields_lie_on_level_land_and_spread_with_the_city():
    hill = _ground(lambda x, _: 2130 + np.clip(x - 2000, 0, 1500) * 0.4)
    land = farmland.level(hill, shapely.box(-600, -600, -400, -400))
    assert land.contains(shapely.Point(-5000, 0).buffer(20)) or land.intersection(shapely.Point(-5000, 0).buffer(600)).area > 0.8 * np.pi * 600**2
    assert land.intersection(shapely.box(2300, -3000, 3300, 3000)).area < 0.02 * 1000 * 6000 and not land.contains(shapely.Point(-500, -500))
    farms = farmland.farms(place.content("geography"), [{"at": (4000.0, 4000.0), "from": 500, "to": 900}])["villages"]
    around = [f for f in farms if f["name"].startswith("Farm ")]
    far = [np.hypot(*place.spot(f["at"])) for f in around]
    assert np.corrcoef(far, [f["levels"][0][0] for f in around])[0, 1] > 0.7 and any(f["name"].startswith("Homestead") for f in farms)


def test_most_of_the_town_burns_in_1535():
    houses = fabric.towns(place.content("geography"), shapely.Polygon(), FLAT)
    before, after, later = (sum(b.start <= year < b.end for b in houses) for year in (1520, 1540, 1595))
    assert before > 600 and after < 0.15 * before and later > 1.5 * after
