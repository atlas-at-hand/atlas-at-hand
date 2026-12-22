"""Aleppo: the hill of the citadel with its moat, the walls and gates of each age, the aqueduct, the houses that the war ended, and today's houses."""

import numpy as np
import pytest
import shapely

from atlas.derivations import aleppo
from atlas.derivations.aleppo import fabric, modern, war
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.ALEPPO):
        yield


def house(x=0.0, y=0.0, start=1880, end=place.NOW, kind="baghdadi"):
    return Building(shapely.box(x, y, x + 12, y + 12), kind, 8.0, start, end, seed=5)


def test_the_hill_has_a_flat_top_over_a_slope_and_a_moat_below_the_streets():
    foot = shapely.Point(0, 0).buffer(170)
    shapes = (shapely.Point(0, 0).buffer(110), foot, foot.buffer(24))
    x, y = np.meshgrid(np.arange(-500, 501, 10.0), np.arange(-500, 501, 10.0))
    # Streets that rise to the east, and a hill that the satellites blurred.
    street = 395 + x * 0.01
    away = np.hypot(x, y)
    ground = aleppo.raised(street + 25 * np.exp(-((away / 150) ** 2)), x, y, shapes)
    assert np.allclose(ground[away < 100], aleppo.CITADEL)
    assert ground[(away > 172) & (away < 184)].max() < aleppo.MOAT + 1
    ring = (away > 205) & (away < 260)
    assert np.abs(ground[ring] - street[ring]).max() < 1.5
    slope = (away > 120) & (away < 160)
    assert ground[slope].min() > aleppo.MOAT and ground[slope].max() < aleppo.CITADEL
    assert np.allclose(ground[away > 480], (street + 25 * np.exp(-((away / 150) ** 2)))[away > 480])


def test_each_gate_stands_on_the_wall_of_its_time():
    geography, entries = place.content("geography"), place.content("landmarks")
    ring = place.line(next(w for w in geography["walls"] if place.year(w["from"]) == 1417)["points"])
    gates = {e["id"]: shapely.Point(place.spot(e["at"])) for e in entries if e["id"].startswith("bab-") and "at" in e and e["shape"]["kind"] == "bab"}
    assert len(gates) >= 8
    assert {name: round(ring.distance(at)) for name, at in gates.items() if ring.distance(at) > 30} == {}


def test_no_wall_overlaps_another_in_time_on_the_same_line():
    walls = [w for w in place.content("geography")["walls"]]
    spans = sorted((place.year(w["from"]), place.year(w["to"])) for w in walls)
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))


def test_the_aqueduct_runs_from_hailan_to_the_iron_gate():
    canal = next(c for c in place.content("geography")["river"]["canals"] if c["name"] == "Aqueduct of Hailan")
    line = place.line(canal["points"])
    hailan = shapely.Point(place.spot(next(v["at"] for v in place.content("geography")["villages"] if v["name"] == "Hailan")))
    ends = [shapely.Point(p) for p in (line.coords[0], line.coords[-1])]
    assert min(hailan.distance(p) for p in ends) < 900
    assert min(np.hypot(p.x, p.y) for p in ends) < 1500
    assert 11_000 < line.length < 20_000


def test_the_war_ends_as_many_houses_as_its_areas_say_and_leaves_ruins():
    square = [[36.196, 37.150], [36.196, 37.162], [36.203, 37.162], [36.203, 37.150]]
    geography = {"destroyed": [{"name": "a", "years": [2012, 2016], "share": 0.3, "cleared": [2018, 2040], "area": square}]}
    inside = place.area(square)
    houses = [house(x, y) for x in range(-2000, 2000, 40) for y in range(-1500, 1500, 40)]
    out = war.struck(houses, geography, shapely.Polygon())
    fallen = [h for h in out if h.kind != "ruin" and h.start < 2012 and h.end < 2020]
    count = sum(inside.contains(h.shape.representative_point()) for h in houses)
    assert len(fallen) / count == pytest.approx(0.3, abs=0.03)
    assert all(2012 <= h.end <= 2016 and inside.contains(h.shape.representative_point()) for h in fallen)
    ruins = [h for h in out if h.kind == "ruin"]
    assert ruins and any(r.end == place.NOW for r in ruins) and all(r.end <= war.TODAY or r.end == place.NOW for r in ruins)
    # The houses that came later are of our time, and those that were gone before the war stay as they were.
    assert all(h.start >= 2020 for h in out if h.kind != "ruin" and h.start > 2012)
    gone = house(end=1954)
    assert war.struck([gone], geography, inside) == [gone]


def test_a_house_that_the_map_shows_as_a_ruin_fell_wherever_it_lies():
    fallen = Feature("w5", {"building": "ruins"}, shapely.box(37.19, 36.21, 37.1902, 36.2102))
    whole = Feature("w6", {"building": "yes"}, shapely.box(37.18, 36.21, 37.1802, 36.2102))
    rows, ground = modern.mapped([fallen, whole], set())
    assert {r.name for r in rows} == {"w5.0", "w6.0"}
    houses = [Building(r.shape, "dusty", 9.0, 1980, place.NOW, seed=3) for r in rows]
    out = war.struck(houses, {"destroyed": []}, ground)
    whole_ones = {h.end < 2017 for h in out if h.kind == "dusty"}
    assert whole_ones == {True, False}
    assert any(h.kind == "ruin" and h.end == place.NOW for h in out)


def test_houses_near_the_town_come_first_and_as_many_by_each_year_as_the_population_says():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(-11_000, 11_000, 5_000), rng.uniform(-11_000, 11_000, 5_000)
    years = modern.order(x, y, np.full(len(x), 1975), place.content("geography"))
    assert (years <= 1970).mean() == pytest.approx(0.17, abs=0.02)
    assert (years <= 2004).mean() == pytest.approx(0.84, abs=0.02)
    away = np.hypot(x, y)
    assert np.median(years[away < 3500]) < np.median(years[away > 9_000])


def test_no_garden_lies_inside_the_walls():
    fray = fabric.Fray(place.content("geography"), [])
    x, y = np.array([place.spot(p) for p in ([36.1990, 37.1560], [36.1955, 37.1640])]).T
    assert fray.shares(x, y).tolist() == [0, 0]


def test_streams_after_rain_and_the_canals_of_our_time_are_told_from_the_quwayq():
    line = shapely.LineString([(37.1, 36.1), (37.11, 36.1)])
    names = place.content("geography")["river"]["barada"]["names"]
    assert aleppo.dry_bed(Feature("w1", {"waterway": "stream", "intermittent": "yes"}, line))
    assert not aleppo.dry_bed(Feature("w2", {"waterway": "river", "intermittent": "yes"}, line))
    assert aleppo.new_canal(Feature("w3", {"waterway": "canal"}, line), names)
    assert not aleppo.new_canal(Feature("w4", {"waterway": "drain", "name": names[0]}, line), names)
