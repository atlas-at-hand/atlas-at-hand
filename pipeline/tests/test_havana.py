"""Havana: the land won from the sea, the reservoirs that were valleys, the old roads, and the houses of each age."""

from types import SimpleNamespace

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


def test_a_small_house_of_the_suburbs_is_low_beside_blocks_of_flats():
    house, block = (Outline(name, {"building": "yes"}, shape, shape.centroid) for name, shape in (("small", shapely.box(0, 0, 10, 12)), ("large", shapely.box(0, 0, 20, 30))))
    rng = np.random.default_rng(5)
    assert max(modern.looks(house, 1950, 14.0, None, rng)[1] for _ in range(100)) < 8
    assert max(modern.looks(block, 1950, 14.0, None, rng)[1] for _ in range(100)) > 13


def test_nothing_stands_on_new_land_before_it_was_land():
    row = Outline("w9.0", {"building": "yes"}, shapely.box(0, 0, 15, 25), shapely.Point(7, 12))
    assert modern._building(row, 1975, 8.0, float("nan"), 1912, "old").start > 1912


def test_the_land_wall_has_nine_bastions():
    wall = next(w for w in place.content("geography")["walls"] if w["name"] == "City wall")
    points = list(place.line(wall["points"]).coords)
    # A bastion has five points: its foot on the wall, a shoulder, the tip, the other shoulder and the other foot.
    tips = [p for a, p, b in zip(points, points[2:], points[4:], strict=False) if np.hypot(b[0] - a[0], b[1] - a[1]) < 75 and shapely.LineString([a, b]).distance(shapely.Point(p)) > 45]
    assert len(tips) == 9


def test_houses_by_rule_come_only_where_no_house_is_near():
    house = shapely.box(20, 20, 80, 80)
    ground = modern.near([Outline("w1", {"building": "yes"}, house, house.centroid)])
    assert ground.equals(shapely.box(-100, -100, 200, 200))


def test_microsofts_outlines_fill_the_gaps_and_keep_off_streets_and_closed_ground(monkeypatch, tmp_path):
    street = Feature("w1", {"highway": "residential"}, globe(shapely.LineString([(4000, -4000), (4000, -3000)])))
    mapped = shapely.box(4020, -3500, 4032, -3490)
    drawn = {"same": shapely.box(4021, -3501, 4033, -3491), "new": shapely.box(4060, -3500, 4072, -3490), "shed": shapely.box(4080, -3500, 4085, -3495),
             "street": shapely.box(3998, -3400, 4008, -3390), "park": shapely.box(4210, -3500, 4222, -3490), "around": shapely.box(4100, -3500, 4140, -3470), "old city": shapely.box(400, 1500, 412, 1510)}
    monkeypatch.setattr(modern.microsoft_buildings, "read", lambda path, box: map(globe, drawn.values()))
    monkeypatch.setattr(modern.city, "lock", lambda name: SimpleNamespace(files=[SimpleNamespace(name="032.csv.gz", sha256="0" * 64)]))
    old = {"zones": {"old": [square(300, 1400, 300)]}}
    inside = shapely.box(4110, -3490, 4115, -3485)
    known = [Outline(f"w{i}.0", {"building": "yes"}, shape, shape.centroid) for i, shape in enumerate((mapped, inside), 2)]
    land = modern.unmapped_land([street], shapely.box(4200, -3600, 4300, -3400), old)
    rows = modern.traced(known, land, tmp_path)
    assert [r.name for r in rows] == ["032-1.0"]
    assert rows[0].shape.symmetric_difference(drawn["new"]).area < 0.1
