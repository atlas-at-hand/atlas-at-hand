"""Monte Albán and Oaxaca: a plaza cut level, homes that follow the counts of people, a river that is covered, and a railway without trains."""

import numpy as np
import pytest
import shapely

from atlas.derivations import monte_alban
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.monte_alban import fabric, trees, waters
from atlas.derivations.tikal import relief
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MONTE_ALBAN):
        yield


def surface(shape) -> ground.Ground:
    """A ground whose heights are `shape(x, y)`, in small grids."""
    return ground.Ground(*(np.asarray(shape(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))


def cone(x, y):
    """A hill of 350 metres under Monte Albán."""
    return np.maximum(1560, 1910 - np.hypot(x + 2980, y + 200) * 0.25)


def test_the_plaza_is_level_after_the_humps_of_the_pyramids_are_taken_off():
    levels = [e for e in place.content("geography")["levels"] if e["height"] == 0]
    land = surface(lambda x, y: 1910 + 15.0 * (np.hypot(x + 2960, y - 60) < 60))
    flat = relief.levelled(land, levels, [], monte_alban.PLAZA)
    x, y = np.full(9, -2960.0), np.linspace(-440, 120, 9)
    assert flat.at(x, y) == pytest.approx(np.full(9, 1910.0), abs=0.5)


def test_levelling_keeps_a_fine_grid_that_lies_off_the_middle():
    levels = [e for e in place.content("geography")["levels"] if e["height"] == 0]
    middle = surface(lambda x, y: 1910 + 0.02 * (x + 2960))
    off = ground.Ground(middle.all, (middle.inner + 0.02 * -900).astype(middle.inner.dtype), (-900.0, 800.0))
    flat = relief.levelled(off, levels, [], monte_alban.PLAZA)
    assert flat.fine == (-900.0, 800.0)
    assert flat.at(np.full(5, -2960.0), np.linspace(-440, 120, 5)) == pytest.approx(np.full(5, 1910.0), abs=0.5)
    # Away from the plaza the slope stays where it was.
    assert flat.at(np.array([-1000.0, 1000.0]), np.array([800.0, 2000.0])) == pytest.approx([1949.2, 1989.2], abs=0.5)


def test_the_homes_on_the_hill_follow_the_counts_of_people():
    geography = {"hills": place.content("geography")["hills"][:1]}
    made = fabric.hills(geography, surface(cone), shapely.Point(-2980, -200).buffer(150))
    # A home has two to four rooms, or is one closed house.
    then = {year: sum(b.start <= year < b.end for b in made) for year in (-480, -300, -100, 650, 860, 1100)}
    assert then[-480] < then[-300] < then[-100] < then[650] and then[860] < then[650] / 3 and then[1100] == 0
    assert all(b.shape.distance(shapely.Point(-2980, -200)) > 140 for b in made)
    assert {b.kind for b in made} == {"hut", "adobe"}


def test_the_terraces_are_as_far_apart_as_the_homes_expect():
    assert {t["step"] for t in place.content("geography")["terraces"]} == {fabric.TERRACE}


def test_the_hamlets_keep_to_the_low_ground():
    bank = shapely.LineString([(1000, -12000), (1000, 12000)])
    made = fabric.hamlets(place.content("geography"), surface(lambda x, y: np.where(x > 0, 1560.0, 1900.0)), bank, bank.buffer(20))
    assert made and all(b.shape.centroid.x > -400 for b in made) and all(b.end <= 1525 for b in made)


@pytest.mark.parametrize(("style", "start"), [("core", 1600), ("barrio", 1700), ("village", 1800), ("core", 1935)])
def test_antequera_has_low_houses_around_patios(style, start):
    rng = np.random.default_rng(4)
    made = [fabric._spanish(style, shapely.box(0, 0, 24, 22), start, start + 100, rng) for _ in range(40)]
    assert {b.kind for b in made} <= {"courtyard", "painted", "hut"}
    assert all(2 < b.height < 9 for b in made) and np.median([b.height for b in made]) < 5.5


def test_the_jalatlaco_runs_in_the_open_until_it_is_covered():
    lon, lat = place.MONTE_ALBAN.lon, place.MONTE_ALBAN.lat
    atoyac = Feature("w1", {"waterway": "river", "name": "Río Atoyac"}, shapely.LineString([(lon, lat - 0.05), (lon, lat + 0.05)]))
    under = Feature("w2", {"waterway": "stream", "name": "Río San Felipe", "tunnel": "culvert"}, shapely.LineString([(lon + 0.02, lat), (lon + 0.02, lat + 0.02)]))
    pond = Feature("w3", {"natural": "water"}, shapely.box(lon - 0.03, lat, lon - 0.029, lat + 0.001))
    features = [atoyac, under, pond]
    found = waters.waters(features, waters.today(features))
    bed, basin = place.plane(under.shape).centroid, place.plane(pond.shape).centroid
    assert [until for until, _ in found.ages] == [waters.COVERED, waters.PONDS]
    assert found.ages[0][1].contains(bed) and not found.ages[1][1].contains(bed) and not found.today.contains(bed)
    assert found.today.contains(basin) and not any(water.contains(basin) for _, water in found.ages)


def test_the_railway_is_drawn_although_no_train_runs():
    lon, lat = place.MONTE_ALBAN.lon, place.MONTE_ALBAN.lat
    rows = monte_alban.railways([Feature("w1", {"railway": "disused"}, shapely.LineString([(lon - 0.05, lat + 0.06), (lon, lat + 0.03)])),
                                 Feature("w2", {"railway": "abandoned"}, shapely.LineString([(lon + 0.03, lat), (lon + 0.09, lat)]))])
    assert sorted(r["from"] for r in rows) == [monte_alban.RAIL, monte_alban.BRANCH] and all(r["surface"] == "rail" for r in rows)


def test_the_woods_grow_on_the_high_land():
    high = trees.high(surface(lambda x, y: np.where(y > 5000, 2400.0, 1600.0)), trees.WOODED)
    assert high.area == pytest.approx(8000 * 26000, rel=0.02)


def test_the_foot_of_the_new_shapes_holds_their_stairs():
    foot = landmarks.footprint({"kind": "zapotec", "width": 40, "depth": 30, "height": 8, "tiers": 2}, "whole", 0, 0, 0, None)
    west, south, east, north = foot.bounds
    assert east - west >= 40 and north > 15 and south == pytest.approx(-15, abs=1)
    assert landmarks.footprint({"kind": "ahuehuete", "diameter": 44, "trunk": 12, "height": 35}, "whole", 0, 0, 0, None).area < 500


def test_the_buildings_hold_one_look_a_year_and_say_what_is_estimated():
    entries = place.content("landmarks")
    assert 100 <= len(entries) <= 150
    for entry in entries:
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b <= c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]
        if entry["id"].startswith("atzompa-"):
            assert "estimate" in entry["text"] or "guess" in entry["text"], entry["id"]
