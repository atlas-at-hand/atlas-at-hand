"""Shiraz: the six gates in the ring of its wall, Karim Khan's citadel, the stages of the great shrines, and today's houses where the map has them and where it has none."""

import numpy as np
import pytest
import shapely

from atlas.derivations import shiraz
from atlas.derivations.city import landmarks, place
from atlas.derivations.city.today import Outline
from atlas.derivations.shiraz import modern
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SHIRAZ):
        yield


def test_the_six_gates_stand_in_the_gaps_of_a_wall_a_little_more_than_a_farsang_round():
    geography, entries = place.content("geography"), place.content("landmarks")
    walls = [w for w in geography["walls"] if "Abu Nasr" not in w["name"]]
    assert len(walls) == 3
    for wall in walls:
        parts = shapely.union_all([place.line(p) for p in wall["parts"]])
        gates = [shapely.Point(place.spot(e["at"])) for e in entries if e["id"].startswith("gate-")]
        assert len(gates) == 6
        assert all(10 < parts.distance(g) < 13 for g in gates)
        # A farsang is a little more than 6 kilometres.
        assert parts.length == pytest.approx(6_700, rel=0.03)


def test_the_great_buildings_of_the_old_city_lie_inside_the_wall_and_the_tombs_of_the_poets_outside():
    geography, entries = place.content("geography"), {e["id"]: e for e in place.content("landmarks")}
    city = place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Old city"))
    inside = ["arg-inner", "vakil-bazaar-south", "bab-house", "khodaye-khaneh", "adud-hospital"]
    assert all(city.contains(shapely.Point(place.spot(entries[i]["at"]))) for i in inside)
    outside = ["saadi-old", "hafez-dome", "quran-gate-old", "eram", "abesh-khatun"]
    assert not any(city.contains(shapely.Point(place.spot(entries[i]["at"]))) for i in outside if "at" in entries[i])


def test_the_citadel_is_a_square_with_a_tower_at_each_corner():
    shape = next(e["shape"] for e in place.content("landmarks") if e["id"] == "arg")
    ring = place.area(shape["trace"])
    middle = ring.centroid
    placed = landmarks._placed(shape, middle.x, middle.y, None)
    assert shapely.Polygon(placed["trace"]).exterior.is_ccw
    assert len(placed["towers"]) == 4
    assert ring.area == pytest.approx(11_500, rel=0.1)
    assert max(ring.exterior.distance(shapely.Point(place.spot(t[:2]))) for t in shape["towers"]) < 4


def test_one_tomb_at_a_time_stands_over_each_poet():
    entries = {e["id"]: e for e in place.content("landmarks")}

    def spans(*ids):
        return sorted((place.year(p[0]), place.year(p[1])) for i in ids for p in entries[i]["phases"])

    for poet in (("hafez-dome", "hafez"), ("saadi-old", "saadi-zand", "saadi"), ("quran-gate-old", "quran-gate")):
        found = spans(*poet)
        assert all(a[1] <= b[0] for a, b in zip(found, found[1:], strict=False))


def test_ravines_are_left_out_but_not_the_rivers():
    line = shapely.LineString([(52.5, 29.6), (52.51, 29.6)])
    assert shiraz.ravine(Feature("w1", {"waterway": "stream"}, line))
    assert not shiraz.ravine(Feature("w2", {"waterway": "stream", "name:en": "Soltanabad River"}, line))
    assert not shiraz.ravine(Feature("w3", {"waterway": "river", "name:en": "Khoshk River"}, line))


def test_a_hectare_whose_houses_are_mapped_gets_no_made_up_ones(monkeypatch):
    monkeypatch.setattr(modern.built, "shares", lambda _data, x, _y: np.full((len(x), 10), 6_000.0))

    def row(name, x, y, side):
        shape = shapely.box(x, y, x + side, y + side)
        return Outline(name, {"building": "yes"}, shape, shape.centroid)

    crowded = [row(f"w{i}", 1000 + 25 * (i % 4), 1000 + 25 * (i // 4), 20) for i in range(16)]
    ground = modern.mapped([*crowded, row("w99", 3010, 3010, 20)], None)
    assert ground.contains(shapely.Point(1050, 1050))
    assert not ground.contains(shapely.Point(3050, 3050))


def test_as_many_houses_stand_by_each_year_as_the_censuses_allow():
    rng = np.random.default_rng(1)
    away = np.where(rng.random(5_000) < 0.1, 0, rng.uniform(1, 9_000, 5_000))
    starts = np.clip(1920 + away / 90 + rng.normal(0, 15, 5_000), 1860, 2020).astype(int)
    years = modern.grown(starts, away)
    # The old city keeps its years.
    assert (years[away == 0] == starts[away == 0]).all()
    new = away > 0
    assert (years[new] <= 1976).mean() == pytest.approx(0.33, abs=0.02)
    assert (years[new] <= 1996).mean() == pytest.approx(0.71, abs=0.02)
    assert np.median(years[new & (away < 1500)]) < 1970 < 2000 < np.median(years[away > 7_500])
