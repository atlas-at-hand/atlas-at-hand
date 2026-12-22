"""Herat: the citadel and its towers, the gates in the square wall, the minarets of the Musalla, and today's houses by the growth of the population."""

import numpy as np
import pytest
import shapely

from atlas.derivations import herat
from atlas.derivations.city import landmarks, place
from atlas.derivations.herat import modern
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HERAT):
        yield


def test_the_citadel_stands_on_its_mound_with_its_towers_on_the_walls():
    entries = place.content("landmarks")
    mound = herat.citadel(entries)
    assert mound.area == pytest.approx(14_700, rel=0.1)
    shape = next(e["shape"] for e in entries if e["id"] == "citadel")
    middle = mound.centroid
    placed = landmarks._placed(shape, middle.x, middle.y, None)
    ring = shapely.Polygon(placed["trace"])
    assert ring.exterior.is_ccw
    assert len(placed["towers"]) == len(shape["towers"]) == 14
    assert max(ring.exterior.distance(shapely.Point(t[:2])) for t in placed["towers"]) < 4
    # A tower that strays counts when the parts of a landmark are checked for their distance.
    assert landmarks.reach({**placed, "towers": [*placed["towers"], [5000, 0, 10, 9]]}) == pytest.approx(5000)


def test_the_five_gates_stand_in_the_gaps_of_the_wall():
    geography, entries = place.content("geography"), place.content("landmarks")
    wall = next(w for w in geography["walls"] if w["name"] == "City walls")
    parts = shapely.union_all([place.line(p) for p in wall["parts"]])
    gates = [shapely.Point(place.spot(e["at"])) for e in entries if e["id"].startswith("gate-")]
    assert len(gates) == 5
    assert all(10 < parts.distance(g) < 18 for g in gates)
    # 1,600 by 1,500 yards, as the engineers of 1885 measured it.
    x0, y0, x1, y1 = parts.bounds
    assert x1 - x0 == pytest.approx(1_460, rel=0.05)
    assert y1 - y0 == pytest.approx(1_370, rel=0.05)


def test_nine_minarets_outlive_1885_and_five_stand_today():
    entries = [e for e in place.content("landmarks") if e["shape"]["kind"] == "manar"]

    def standing(year):
        return [e["id"] for e in entries if any(place.year(p[0]) <= year < place.year(p[1]) for p in e["phases"])]

    assert len(standing(1886)) == 9
    # Of the mosque's last one only the foot is left.
    assert len(standing(2024)) == 6


def test_stream_beds_that_are_dry_most_of_the_year_are_left_out_but_not_the_river():
    line = shapely.LineString([(62.2, 34.3), (62.21, 34.3)])
    assert herat.ravine(Feature("w1", {"waterway": "stream", "intermittent": "yes"}, line))
    assert not herat.ravine(Feature("w2", {"waterway": "river", "intermittent": "yes"}, line))
    assert not herat.ravine(Feature("w3", {"waterway": "canal"}, line))


def test_houses_near_the_town_come_first_and_as_many_by_each_year_as_the_population_says():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(-9_000, 9_000, 4_000), rng.uniform(-9_000, 9_000, 4_000)
    area = [[34.330, 62.180], [34.330, 62.200], [34.350, 62.200], [34.350, 62.180]]
    geography = {"later": [{"year": 1965, "areas": [area]}], "villages": [{"at": [34.28, 62.25], "radius": 300}]}
    years = modern.order(x, y, np.full(len(x), 1975), geography)
    assert (years <= 1979).mean() == pytest.approx(0.24, abs=0.02)
    assert (years <= 2013).mean() == pytest.approx(0.76, abs=0.03)
    away = np.hypot(x + 850, y - 620)
    assert np.median(years[away < 1500]) < 1945 < 2000 < np.median(years[away > 9_000])
