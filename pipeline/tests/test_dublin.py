"""Dublin: the water of each year from the land won and the waters dug, the inventory's records, and the years of
today's houses that nobody recorded."""

import datetime as dt
import hashlib
import json

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.dublin import fabric, modern, waters
from atlas.derivations.london import fabric as london
from atlas.fetch import LockedFile, SourceLock, raw_path
from atlas.importers import niah
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.DUBLIN):
        yield


def globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def latlon(points):
    lon, lat = place.to_globe(*np.array(points, float).T)
    return np.column_stack([lat, lon]).tolist()


def water(name, shape, kind="canal", **tags):
    return Feature(name, {"natural": "water", "water": kind, **tags}, globe(shape))


# A river along y = 0, a canal north of it and a pond far away.
RIVER = shapely.box(-3000, -60, 3000, 60)
CANAL = shapely.box(-2000, 400, 2000, 430)
POND = shapely.box(5000, 5000, 5100, 5100)


def test_land_won_is_water_before_its_year_and_a_dug_canal_only_after_its_own():
    geography = {
        "fills": [{"name": "Quay", "year": 1700, "area": latlon([(-500, 60), (500, 60), (500, 200), (-500, 200)])}],
        "dug": [{"name": "Canal", "from": 1796, "water": "canal", "box": latlon([(-2500, 300), (2500, 500)])}],
    }
    features = [water("w1", RIVER, "river"), water("w2", CANAL), water("w3", POND, "pond")]
    today = shapely.union_all([RIVER, CANAL, POND])
    ages = waters.ages(today, geography, features)
    quay, canal, pond = shapely.Point(0, 150), shapely.Point(0, 415), shapely.Point(5050, 5050)
    # The water until a year: a picture shows it for the years before that one.
    assert ages.before(1700).contains(quay) and not ages.before(1701).contains(quay)
    assert not ages.before(1796).contains(canal) and ages.before(1797).contains(canal)
    # A pond that the geography does not name holds water from OTHERS on, and the river always.
    assert not ages.before(waters.OTHERS).contains(pond) and ages.before(waters.OTHERS + 1).contains(pond)
    assert ages.before(-1000).contains(shapely.Point(0, 0))
    assert ages.years == [1700, 1796, waters.OTHERS]
    assert ages.land_since(quay) == 1700 and ages.land_since(shapely.Point(0, 1000)) is None
    assert ages.dug_in(shapely.Point(0, 432), reach=5) == 1796


def test_a_wall_into_the_bay_is_land_from_its_year():
    line = shapely.LineString([(0, -500), (0, -1500)])
    wall = Feature("w9", {"man_made": "breakwater"}, globe(line))
    sea = shapely.box(-2000, -3000, 2000, -100).difference(line.buffer(10))
    ages = waters.ages(sea, {"fills": [{"name": "Wall", "year": 1790, "osm": ["w9"], "buffer": 15}], "dug": []}, [wall])
    assert ages.before(1700).contains(shapely.Point(0, -1000))
    assert not ages.before(1791).contains(shapely.Point(0, -1000))


def test_a_water_that_is_not_there_is_named():
    with pytest.raises(ValueError, match="Canal"):
        waters.ages(RIVER, {"fills": [], "dug": [{"name": "Canal", "from": 1796, "osm": ["w404"]}]}, [water("w1", RIVER, "river")])


def test_the_inventory_keeps_each_record_once(tmp_path):
    def page(numbers):
        return json.dumps({"features": [{"properties": {"REG_NO": n, "NAME": "House", "ORIGINAL_TYPE": "house", "DATEFROM": 1790, "DATETO": 1810},
                                         "geometry": {"type": "Point", "coordinates": [-6.26, 53.345]}} for n in numbers]
                           + [{"properties": {"REG_NO": 9, "DATEFROM": None, "DATETO": None}, "geometry": {"type": "Point", "coordinates": [-6.26, 53.345]}}]}).encode()
    files = []
    for name, body in (("a.json", page([1, 2])), ("b.json", page([2, 3]))):
        digest = hashlib.sha256(body).hexdigest()
        path = raw_path(tmp_path, digest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        files.append(LockedFile(name=name, url="https://example.org", md5=None, md5_verified=False, sha256=digest, size=len(body), retrieved_on=dt.date(2026, 12, 19)))
    found = list(niah.read(SourceLock(source_id=niah.SOURCE_ID, files=tuple(files)), tmp_path))
    assert [r.number for r in found] == [1, 2, 3]
    assert (found[0].first, found[0].last) == (1790, 1810)


def test_a_house_outside_the_town_takes_the_satellites_year_and_one_on_won_land_comes_after_it():
    growth = Growth([{"year": 1800, "areas": [latlon([(-100, -100), (100, -100), (100, 100), (-100, 100)])]}], np.random.default_rng(1), before=40)
    shore = waters.Ages(shapely.Polygon(), [(1900, shapely.box(1000, 1000, 1200, 1200))], [])
    own = np.random.default_rng(2)
    assert modern._guessed(shapely.Point(5000, 5000), 1987, growth, shore, own) == 1987
    assert modern._guessed(shapely.Point(1100, 1100), 1850, growth, shore, own) >= 1903


def test_houses_where_the_civil_war_burned_end_with_it_and_todays_come_after():
    area = {"from": 1922, "area": latlon([(-50, -50), (50, -50), (50, 50), (-50, 50)])}
    old = [Building(shapely.box(-5, -5, 5, 5), "georgian", 10, 1780, 1990)]
    standing = [Building(shapely.box(-5, -5, 5, 5), "victorian", 12, 1880, place.NOW), Building(shapely.box(200, 200, 210, 210), "victorian", 12, 1880, place.NOW)]
    modern.burned_out(standing, old, area)
    assert old[0].end == 1922
    assert 1922 < standing[0].start < 1940 and standing[1].start == 1880


def test_burned_houses_leave_ruins_that_are_cleared_within_three_years():
    burned = {"from": 1916, "area": latlon([(-50, -50), (50, -50), (50, 50), (-50, 50)])}
    house, far = shapely.box(-6, -6, 6, 6), shapely.box(200, 200, 212, 212)
    old = [Building(house, "georgian", 12, 1790, 1916), Building(far, "georgian", 12, 1790, 1916), Building(shapely.box(20, 20, 32, 32), "georgian", 12, 1790, 1960)]
    walls = fabric.shells(old, [], burned)
    # Only the house that ended with the fire, inside the area, leaves walls. They are lower than it was and stand on its edge.
    assert walls and all(w.kind == "ruin" and w.start == 1916 and 1917 <= w.end < 1920 and w.height < 12 for w in walls)
    assert all(house.buffer(0.01).contains(w.shape) for w in walls) and sum(w.shape.area for w in walls) < house.area / 2
    # A new house on the ground takes the place of the walls.
    rebuilt = Building(house, "victorian", 14, 1918, place.NOW)
    assert all(w.end <= 1918 for w in fabric.shells(old, [rebuilt], burned))


def street(name, line, kind="tertiary"):
    return Feature(name, {"highway": kind, "name": name}, globe(shapely.LineString(line)))


def test_a_street_cut_through_the_town_gets_houses_on_both_sides_from_its_year_on():
    square = [(-150, -150), (150, -150), (150, 150), (-150, 150)]
    geography = {
        "growth": [{"year": 1700, "areas": [latlon(square)]}], "streets": [], "lost": {"areas": [], "streets": []},
        "opened": [{"street": "New Street", "year": 1757, "width": 12, "front": 15}],
        "burned": {"from": 1916, "area": latlon([(0, 0), (100, 0), (100, 100), (0, 100)])},
    }
    features = [street("New Street", [(0, -150), (0, 150)]), street("Old Street", [(-150, 0), (150, 0)])]
    # The blocks of the old town run across the new street, as it was not there yet.
    assert any(b.contains(shapely.Point(0, 60)) for b in london.blocks_today(features, geography, shapely.Point(900, 900).buffer(1)))
    houses = fabric.fronts(features, geography, shapely.Point(900, 900).buffer(1))
    sides = [h.shape.centroid.x for h in houses]
    assert min(sides) < 0 < max(sides) and all(14 < abs(x) < 40 for x in sides)
    assert all(1757 < h.start < 1770 for h in houses)
    assert {h.end for h in houses if h.shape.centroid.x > 0 and 0 < h.shape.centroid.y < 95} == {1916}
    assert {h.end for h in houses if h.shape.centroid.x < 0} == {place.NOW}


def test_land_won_earlier_stays_land_under_a_later_piece():
    line = shapely.LineString([(0, -500), (0, -1500)])
    wall = Feature("w9", {"man_made": "breakwater"}, globe(line))
    sea = shapely.box(-2000, -3000, 2000, -100).difference(line.buffer(10))
    geography = {"fills": [{"name": "Wall", "year": 1790, "osm": ["w9"], "buffer": 15},
                           {"name": "Port", "year": 1965, "area": latlon([(-300, -400), (300, -400), (300, -1600), (-300, -1600)])}], "dug": []}
    ages = waters.ages(sea, geography, [wall])
    assert not ages.before(1800).contains(shapely.Point(0, -1000)) and ages.before(1800).contains(shapely.Point(200, -1000))
    assert ages.land_since(shapely.Point(0, -1000)) == 1790
