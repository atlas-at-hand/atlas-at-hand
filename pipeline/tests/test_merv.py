"""Merv: ramparts that are lines and not ground, canals that end with their city, gates in the gaps, and an oasis that lies empty twice."""

import numpy as np
import pytest
import shapely

from atlas.derivations import merv
from atlas.derivations.city import landmarks, place
from atlas.derivations.merv import modern, relief, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MERV):
        yield


def test_a_rampart_leaves_the_ground_and_the_slope_under_it_stays():
    y, x = np.mgrid[0:120, 0:120]
    slope = 230 + 0.02 * x
    hidden = (np.abs(x - 60) < 6) & (y > 20)
    out = relief.filled(np.where(hidden, slope + 20, slope), hidden)
    assert np.abs(out - slope).max() < 0.3
    assert np.array_equal(out[~hidden], slope[~hidden])
    assert np.array_equal(relief.filled(slope, np.zeros_like(hidden)), slope)


def test_the_ramparts_of_every_town_are_taken_out():
    hidden = relief.ramparts(place.content("geography"))
    # On the ramparts of Erk Kala, Gyaur Kala and Sultan Kala, and in the middle of each.
    for x, y in ((850, 957), (1845, -200), (-2234, 722), (-1230, -3560)):
        assert hidden.contains(shapely.Point(x, y))
    for x, y in ((1064, 1102), (600, 200), (-1300, 300), (-1390, -3240)):
        assert not hidden.contains(shapely.Point(x, y))


def test_the_five_cities_lie_side_by_side():
    towns = {t["name"]: place.area(t["area"]) for t in place.content("geography")["towns"]}
    row = [towns[name] for name in ("Erk Kala", "Gyaur Kala by the walls", "Edges of Sultan Kala", "Abdullah Khan Kala", "Bayramaly")]
    assert all(not a.buffer(-10).intersects(b.buffer(-10)) for i, a in enumerate(row) for b in row[i + 1:])
    # 20 hectares inside Erk Kala's rampart and some 340 inside the wall of Sultan Kala with its citadel, as they are published.
    assert towns["Erk Kala"].area / 1e4 == pytest.approx(13, rel=0.25)
    assert (towns["Edges of Sultan Kala"].area + towns["Shahriyar Ark"].area) / 1e4 == pytest.approx(345, rel=0.08)


def test_gates_stand_in_gaps_of_the_walls():
    geography, entries = place.content("geography"), place.content("landmarks")
    for wall, ids in (("Walls of Sultan Kala", ("gate-west", "gate-east", "gate-south", "gate-north")), ("Walls of Abdullah Khan Kala", ("abd-gate-ne", "abd-gate-sw")),
                      ("Walls of Gyaur Kala", ("gyaur-gate-west", "gyaur-gate-north", "gyaur-gate-east", "gyaur-gate-south"))):
        parts = shapely.union_all([place.line(p) for w in geography["walls"] if w["name"] == wall for p in w["parts"]])
        gates = [shapely.Point(place.spot(e["at"])) for e in entries if e["id"] in ids]
        assert len(gates) == len(ids)
        assert all(8 < parts.distance(g) < 26 for g in gates), wall


def test_canals_end_when_the_dam_breaks_and_the_karakum_canal_comes_in_1959():
    def line(y):
        return shapely.LineString([(62.1, y), (62.26, y)])

    features = [Feature("w1", {"waterway": "river", "name": "Murgap"}, line(37.60)), Feature("w2", {"waterway": "canal", "name": "Garagum kanaly"}, line(37.61)),
                Feature("w3", {"waterway": "drain"}, line(37.70)), Feature("r4", {"boundary": "administrative", "name": "Garagum etraby"}, shapely.box(62.1, 37.7, 62.3, 37.75))]
    waters, running, canals = water.waters(features, [], place.content("geography"))
    drain, karakum, murghab, majan = (shapely.Point(place.spot(p)) for p in ((37.70, 62.2), (37.61, 62.2), (37.60, 62.2), (37.66438, 62.16441)))

    def wet(at, year):
        shape = next((shape for until, shape in waters.ages if year <= until), waters.today)
        return shape.distance(at) < 6

    assert [wet(murghab, y) for y in (-500, 1300, 2000)] == [True, True, True]
    assert [wet(drain, y) for y in (1200, 1880, 1900, 2000)] == [False, False, True, True]
    assert [wet(karakum, y) for y in (1900, 1957, 1960, 2000)] == [False, False, True, True]
    assert [wet(majan, y) for y in (-500, 1000, 1220, 1230, 1900)] == [False, True, True, False, False]
    assert not running.intersects(shapely.Point(place.spot((37.73, 62.2))))
    assert all(end <= 1895 for _, _, end in canals)
    assert waters.ages[0][0] >= place.here().first


def test_most_trees_die_with_the_dam_and_none_come_back_in_the_ruins():
    valley, parks = shapely.box(-5000, -5000, 5000, 5000), shapely.box(0, -5000, 5000, 5000)
    rng = np.random.default_rng(3)
    rows = np.column_stack([rng.uniform(-6000, 5000, 4000), rng.uniform(-5000, 5000, 4000), np.full(4000, 8), np.zeros(4000), np.full(4000, -699), np.full(4000, place.NOW)])
    out = merv.oasis(rows, valley, parks)

    def alive(year, where):
        return ((out[:, 4] <= year) & (out[:, 5] > year) & shapely.contains_xy(where, out[:, 0], out[:, 1])).sum()

    assert alive(1230, valley) < 0.2 * alive(1200, valley)
    fields = valley.difference(parks)
    assert alive(1600, fields) == alive(1200, fields)
    assert alive(1600, parks) == alive(1230, parks)
    assert alive(1800, fields) < 0.25 * alive(1700, fields)
    outside = shapely.box(-6000, -5000, -5000, 5000)
    assert alive(1230, outside) == alive(1200, outside)
    assert (out[:, 5] > out[:, 4]).all()


def test_houses_near_the_town_come_first_and_as_many_by_each_year_as_the_population_says():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(-9_000, 9_000, 4_000), rng.uniform(-9_000, 9_000, 4_000)
    years = modern.order(x, y, np.full(len(x), 1975), place.content("geography"))
    assert (years <= 1989).mean() == pytest.approx(0.55, abs=0.02)
    assert years.min() >= 1890


def test_landmarks_of_the_new_shapes_take_their_ground():
    koshk = landmarks.footprint({"kind": "koshk", "width": 36, "depth": 46, "height": 16, "base": 2}, "whole", 0, 0, 0, None)
    assert koshk.bounds == pytest.approx((-21.2, -26.2, 21.2, 26.2))
    assert landmarks.footprint({"kind": "sanjar", "side": 27, "wall": 14, "height": 38, "dome": 18}, "whole", 0, 0, 0, None).area == pytest.approx(729)
    assert landmarks.footprint({"kind": "yurts", "radius": 100, "count": 9, "height": 3}, "whole", 0, 0, 0, None).area == pytest.approx(31_416, rel=0.01)
    assert landmarks.footprint({"kind": "icehouse", "diameter": 20, "height": 11}, "whole", 0, 0, 0, None).area == pytest.approx(314, rel=0.03)


def test_the_ruins_and_patches_of_salt_are_no_fields_of_today():
    ruins = shapely.box(-2000, -2000, 2000, 2000)
    fields = shapely.union_all(merv.sown([shapely.box(-10_000, -10_000, 10_000, 10_000)], ruins))
    assert not fields.intersects(ruins)
    assert fields.area / (20_000**2 - 4_060**2) == pytest.approx(0.68, abs=0.06)
