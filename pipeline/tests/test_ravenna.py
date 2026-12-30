"""Ravenna: how houses look their age, the coast that moves away, the rivers of each time, the bombs and the pinewoods."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.ravenna import fabric, modern, waters


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.RAVENNA):
        yield


@pytest.fixture
def geography():
    return place.content("geography")


@pytest.mark.parametrize(("year", "kind"), [(-300, "hut"), (-100, "house"), (900, "house"), (1400, "cotto"), (1700, "milanese"), (1900, "umbertine"), (1960, "flats")])
def test_houses_look_their_age(year, kind):
    assert modern.kind_of(year, np.random.default_rng(0)) == kind


def test_tagged_heights_win_and_works_are_halls():
    rng = np.random.default_rng(0)
    assert modern.looks({"building": "apartments", "height": "31"}, 600, 1900, mean=0, rng=rng) == ("umbertine", 31.0)
    assert modern.looks({"building": "industrial"}, 3000, 1960, mean=0, rng=rng)[0] == "hall"
    # Ravenna is a low town.
    assert all(4 < modern.looks({"building": "yes"}, 250, 1500, mean=0, rng=rng)[1] < 9 for _ in range(50))


def test_houses_before_today_end_with_the_bombs_and_follow_the_share_of_built_lots():
    lot = shapely.box(0, 0, 12, 14)
    full, empty = [(np.array([-1000, 2000]), np.array([share, share])) for share in (1.0, 0.0)]
    houses = list(modern.before(lot, 1300, 1960, [1944], full, np.random.default_rng(3)))
    assert houses and all(h.start >= 1300 and h.end <= 1960 for h in houses)
    assert not any(h.start < 1944 < h.end for h in houses)
    assert list(modern.before(lot, 1300, 1960, [], empty, np.random.default_rng(3))) == []


def test_the_sea_leaves_the_town(geography):
    coast = waters.Coast(geography, shapely.box(9000, -13300, 13300, 13300))
    walls, porto_fuori, torraccia = shapely.Point(-60, 145), shapely.Point(2799, -1591), shapely.Point(5520, -3850)
    assert 250 < coast.sea(540).distance(walls) < 700
    away = [coast.sea(year).distance(walls) for year in (100, 540, 1000, 1350, 1670, 1850)]
    assert away == sorted(away) and away[-1] > 6000
    assert coast.sea(540).contains(porto_fuori) and not coast.sea(1100).contains(porto_fuori)
    assert coast.sea(1350).contains(torraccia) and coast.sea(1670).distance(torraccia) < 200


def test_every_street_that_meets_a_river_of_its_time_has_a_bridge(geography):
    bridges = [(shapely.Point(place.spot(b["at"])), place.year(b["from"]), place.year(b["to"]), b["length"]) for b in geography["bridges"]]
    rivers = [(w["name"], place.line(w["points"]), place.year(w["from"]), place.year(w["to"])) for w in geography["waters"] if "points" in w]
    missing = []
    for street in geography["streets"]:
        line, start, end = place.line(street["points"]), place.year(street["from"]), place.year(street["to"])
        for name, river, since, until in rivers:
            if max(start, since) >= min(end, until):
                continue
            for spot in shapely.get_parts(line.intersection(river)):
                if spot.geom_type == "Point" and not any(at.distance(spot) < 48 and first <= max(start, since) and last >= min(end, until) for at, first, last, _ in bridges):
                    missing.append((street["name"], name))
    assert missing == []


def test_classe_fills_with_the_court_and_empties_after_the_exarchs(geography):
    houses = fabric.early(geography, shapely.Polygon())
    town = place.area(next(e["area"] for e in geography["early"] if e["name"] == "Classe"))
    here = [h for h in houses if town.contains(h.shape.centroid)]
    count = {year: sum(h.start <= year < h.end for h in here) for year in (-100, 250, 550, 900)}
    assert count[-100] == count[900] == 0
    assert count[550] > count[250] > 100
