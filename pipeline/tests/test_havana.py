"""Havana: the land won from the sea, the reservoirs that were valleys, the old roads, and the houses of each age."""

import numpy as np
import pytest
import shapely

from atlas.derivations import havana
from atlas.derivations.city import place
from atlas.derivations.city.today import Outline
from atlas.derivations.havana import fabric, modern, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HAVANA):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(x, y), spot(x + side, y), spot(x + side, y + side), spot(x, y + side)]


def globe(shape) -> shapely.Geometry:
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def test_land_won_from_the_sea_was_water_and_a_band_keeps_to_the_shore():
    sea = shapely.box(-5000, 1000, 5000, 9000)
    entries = [{"name": "Wharf", "year": 1912, "area": square(0, 500, 300)}, {"name": "Road", "year": 1902, "band": 40, "area": square(1000, 700, 300)}]
    wharf, road = water.fills(entries, sea)
    assert wharf.wet and wharf.end == 1912 and wharf.shape.contains(shapely.Point(150, 650))
    assert road.shape.contains(shapely.Point(1150, 980)) and not road.shape.contains(shapely.Point(1150, 800))
    assert water.land_since([wharf, road], shapely.Point(150, 650)) == 1912


def test_reservoirs_were_dry_ground_and_rivers_were_not():
    lake = Feature("w1", {"natural": "water"}, globe(shapely.box(0, -3000, 400, -2600)))
    river = Feature("w2", {"natural": "water", "water": "river"}, globe(shapely.box(1000, -3000, 1100, -2000)))
    whole = shapely.box(-9000, -9000, 9000, -1000)
    dry = water.lakes([lake, river], whole, 1970)
    assert not dry.wet and dry.end == 1970
    assert dry.shape.contains(shapely.Point(200, -2800)) and not dry.shape.intersects(shapely.Point(1050, -2500))


def test_an_old_road_is_of_earth_then_of_stone_until_the_asphalt():
    line = globe(shapely.LineString([(0, 0), (500, 0)]))
    street = Feature("w3", {"highway": "primary", "name": "Calzada"}, line)
    earth, stone = havana.calzadas([street], [{"names": ["Calzada"], "from": 1690, "stone": 1845}])
    assert (earth["from"], earth["to"], earth["surface"]) == (1690, 1845, "earth")
    assert (stone["from"], stone["surface"]) == (1845, "stone")
    with pytest.raises(ValueError, match="no street"):
        havana.calzadas([street], [{"names": ["Prado"], "from": 1772, "stone": 1834}])


def test_the_first_houses_are_huts_of_palm_and_later_ones_are_not():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 14, 22)
    early = [b.kind for _ in range(200) for b in fabric.house("old", lot, 1525, 1555, rng)]
    late = [b.kind for _ in range(200) for b in fabric.house("old", lot, 1780, 1900, rng)]
    assert sum(kind in ("hut", "wooden") for kind in early) > 0.9 * len(early)
    assert late and not {"hut", "wooden"} & set(late)


def test_houses_of_the_old_city_are_older_than_1960_and_low_before_1915():
    rng = np.random.default_rng(3)
    years = [modern.by_zone("old", rng) for _ in range(400)]
    assert 1700 <= min(years) and max(years) < 1960
    for i in range(60):
        row = Outline(f"w{i}.0", {"building": "yes"}, shapely.box(0, 0, 15, 25), shapely.Point(7, 12))
        house = modern._building(row, 1975, 12.0, float("nan"), -9999, "centro")
        assert house.start < 1960 and (house.start >= 1915 or house.height <= 18)


def test_nothing_stands_on_new_land_before_it_was_land():
    row = Outline("w9.0", {"building": "yes"}, shapely.box(0, 0, 15, 25), shapely.Point(7, 12))
    assert modern._building(row, 1975, 8.0, float("nan"), 1912, "old").start > 1912


def test_the_land_wall_has_nine_bastions():
    wall = next(w for w in place.content("geography")["walls"] if w["name"] == "City wall")
    points = list(place.line(wall["points"]).coords)
    # A bastion has five points: its foot on the wall, a shoulder, the tip, the other shoulder and the other foot.
    tips = [p for a, p, b in zip(points, points[2:], points[4:], strict=False) if np.hypot(b[0] - a[0], b[1] - a[1]) < 75 and shapely.LineString([a, b]).distance(shapely.Point(p)) > 45]
    assert len(tips) == 9


def test_houses_by_rule_come_only_where_the_map_lacks_most_roofs():
    house = shapely.box(20, 20, 80, 80)
    x, y = np.array([50.0, 250.0, 450.0]), np.array([50.0, 50.0, 50.0])
    assert modern.thin([Outline("w1", {"building": "yes"}, house, house.centroid)], x, y, np.array([4000.0, 4000.0, 0.0])).tolist() == [False, True, False]
