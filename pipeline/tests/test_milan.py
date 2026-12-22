"""Milan: how houses look their age, the two times the city was destroyed, heights from the city's survey, and the canals."""

import types

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import Outline
from atlas.derivations.milan import fabric, modern, single, waters
from atlas.importers import milan_dbt
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MILAN):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x, y, side):
    return [latlon(*p) for p in [(x, y), (x + side, y), (x + side, y + side), (x, y + side)]]


@pytest.mark.parametrize(("year", "kinds"), [(-400, {"hut"}), (-100, {"house"}), (200, {"domus", "insula", "house"}), (800, {"house"}), (1300, {"cotto"}), (1700, {"milanese"}),
                                             (1900, {"umbertine"}), (1975, {"flats"})])
def test_houses_look_their_age(year, kinds):
    assert {modern.kind_of(year, np.random.default_rng(i)) for i in range(60)} == kinds


def test_a_house_is_as_high_as_the_survey_says_unless_the_map_knows_better():
    rng = np.random.default_rng(0)
    assert modern.looks({"building": "yes"}, 600, 1900, high=23.4, mean=9, rng=rng) == ("umbertine", 23.4)
    assert modern.looks({"building": "apartments", "height": "31"}, 600, 1900, high=23.4, mean=0, rng=rng) == ("umbertine", 31.0)
    assert modern.looks({"building": "office"}, 900, 2012, high=140, mean=0, rng=rng) == ("glass", 140)
    assert modern.looks({"building": "yes"}, 3000, 1500, high=0, mean=0, rng=rng)[0] == "cotto"


def test_the_height_of_a_building_is_that_under_which_half_of_it_lies(monkeypatch):
    volumes = [(shapely.box(0, 0, 10, 10), 12.0), (shapely.box(10, 0, 14, 10), 30.0), (shapely.box(14, 0, 15, 10), 1.0), (shapely.box(100, 0, 101, 10), 9.0)]
    monkeypatch.setattr(modern, "_plane", lambda shapes: np.array(shapes, dtype=object))
    monkeypatch.setattr(milan_dbt, "read", lambda *_: [milan_dbt.Volume(shape, height) for shape, height in volumes])
    rows = [Outline("w1", {}, shape, shape.centroid) for shape in (shapely.box(0, 0, 14, 10), shapely.box(100, 0, 120, 10), shapely.box(300, 0, 310, 10))]
    # The second house only touches the edge of a volume, and the third has none.
    assert modern.measured(rows, None, None).tolist() == [12.0, 0.0, 0.0]


def test_houses_end_when_the_city_is_destroyed():
    lot, full = shapely.box(0, 0, 12, 14), (np.array([-1000, 2000]), np.array([1.0, 1.0]))
    houses = [h for seed in range(40) for h in modern.before(lot, -49, 1850, [modern.GOTHS, modern.RAZED], full, np.random.default_rng(seed))]
    assert all(-49 <= h.start < h.end <= 1850 for h in houses)
    for year in (modern.GOTHS, modern.RAZED):
        assert not any(h.start < year < h.end for h in houses)
        assert any(h.end == year for h in houses)
        assert not any(year <= h.start < year + modern.EMPTY[year][0] for h in houses)


def test_towers_are_of_the_commune():
    rng = np.random.default_rng(2)
    house = lambda start: Building(shapely.box(0, 0, 9, 9), "cotto", 12, start, start + 200, seed=1)  # noqa: E731
    assert modern.towered(house(1180), rng, 1.0).kind == "tower"
    assert modern.towered(house(1500), rng, 1.0).kind == "cotto"
    assert modern.towered(house(1180), rng, 0.0).kind == "cotto"


def canal(name, points):
    return Feature("w1", {"waterway": "canal", "name": name}, shapely.LineString([latlon(*p)[::-1] for p in points]))


def test_canals_are_dug_and_covered():
    features = [canal("Naviglio Grande", [(-500, 0), (0, 0)])]
    river, pond = shapely.box(1000, 0, 1040, 400), shapely.box(3000, 3000, 3100, 3100)
    features.append(Feature("w2", {"waterway": "river", "name": "Lambro"}, shapely.LineString([latlon(1020, 0)[::-1], latlon(1020, 400)[::-1]])))
    geography = {"waters": [{"name": "Naviglio Grande", "canals": ["Naviglio Grande"], "from": 1258},
                            {"name": "Ring", "from": 1171, "to": 1930, "width": 16, "points": [latlon(0, 0), latlon(0, 500)]}]}
    ages = waters.waters(features, [river, pond], geography)
    wet = lambda year, x, y: (ages.today if year > 1950 else ages.before(year + 1)).buffer(0.5).contains(shapely.Point(x, y))  # noqa: E731
    assert [wet(year, -250, 6) for year in (1200, 1300, 2020)] == [False, True, True]
    assert [wet(year, 6, 250) for year in (1100, 1200, 1929, 1940)] == [False, True, True, False]
    # The river always ran, and the pond is a gravel pit of our time.
    assert [wet(year, 1020, 200) for year in (-500, 2020)] == [True, True]
    assert [wet(year, 3050, 3050) for year in (1900, 2020)] == [False, True]


def test_an_unknown_canal_is_an_error():
    with pytest.raises(ValueError, match="no canal"):
        waters.waters([], [], {"waters": [{"name": "x", "canals": ["Naviglio Piccolo"], "from": 1300}]})


def test_the_village_of_the_insubres_ends_with_the_roman_town():
    geography = {"early": [{"name": "Medhelanon", "lot": 300, "levels": [[-600, 0], [-589, 0.2], [-300, 0.4], [-49, 0.4], [-48, 0]], "area": square(0, 0, 300)}]}
    houses = fabric.early(geography, shapely.Polygon())
    assert {h.kind for h in houses} == {"hut", "house"}
    assert all(h.kind == ("hut" if h.start < modern.CONQUEST else "house") for h in houses)
    assert max(h.end for h in houses) <= -30


def test_villages_are_built_of_brick_and_then_plastered():
    quarter, rng = types.SimpleNamespace(), np.random.default_rng(1)
    kinds = [fabric.village(quarter, shapely.box(0, 0, 12, 16), year, year + 50, rng).kind for year in (900, 1300, 1700, 1900)]
    assert kinds == ["house", "cotto", "milanese", "umbertine"]


def test_a_street_of_several_lanes_is_one_line():
    def lane(*points, **more):
        return {"name": "Main streets", "from": 1171, "points": [list(p) for p in points], **more}

    def lengths(lanes):
        return [round(place.line(found["points"]).length) for found in single(lanes)]

    # Two lanes side by side, and a street that crosses them.
    street, other, crossing = lane((45.46, 9.18), (45.47, 9.18)), lane((45.4601, 9.1802), (45.4699, 9.1802)), lane((45.465, 9.175), (45.465, 9.1845))
    assert len(lengths([street, other, crossing])) == 2
    assert lengths([crossing])[0] in lengths([street, other, crossing])
    # The short side lanes of an avenue lie farther from its middle.
    side = lane((45.461, 9.1808), (45.4618, 9.1808))
    assert len(lengths([street, side])) == 2
    assert len(lengths([{**street, "apart": 85}, {**side, "apart": 85}])) == 1
    # A lane that runs beside the street and then turns off starts from the street, without a gap.
    turning = lane((45.461, 9.1801), (45.464, 9.1801), (45.464, 9.186))
    long, off = [place.line(found["points"]) for found in single([street, turning])]
    assert off.distance(long) < 0.5 and off.length < place.line(turning["points"]).length
