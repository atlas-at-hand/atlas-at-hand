"""What Hebron has of its own: finer ground away from its middle, a town that moved from a hill to the valley, vineyards, and the
enclosures of Herod's masons."""

import numpy as np
import pytest
import shapely

from atlas.derivations import hebron
from atlas.derivations.city import landmarks, lots, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import quarters
from atlas.derivations.city.trees import TREES, Planting
from atlas.derivations.hebron import fabric, modern, trees


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HEBRON):
        yield


def share(name: str, year: int) -> float:
    entry = next(t for t in place.content("geography")["towns"] if t["name"] == name)
    return float(np.interp(year, [y for y, _ in entry["levels"]], [s for _, s in entry["levels"]]))


def test_the_old_town_the_hill_and_mamre_lie_on_the_finer_ground():
    fx, fy = place.HEBRON.fine
    for mark in place.content("landmarks"):
        if mark["id"] in ("haram", "deir-arbain", "mamre", "ali-bakka"):
            x, y = place.spot(mark["at"])
            assert max(abs(x - fx), abs(y - fy)) < place.INNER - 60, mark["id"]


def test_the_square_stays_east_of_the_edge_of_the_stored_heights():
    west, _ = place.to_globe(-place.HALF, 0)
    assert west > 35.0


def test_the_town_moves_from_the_hill_to_the_valley():
    hill, valley = "Tell er-Rumeideh", "Haret al-Haram"
    assert share(hill, -2600) > 0.3 and share(hill, -2100) == 0 and share(hill, -1650) > 0.3
    assert share(hill, -3299) > 0 and share(valley, -700) == 0
    assert share(valley, 60) > 0.1 and share(hill, 80) < 0.05
    assert share(valley, 1320) > 0.5 and share(hill, 1320) == 0
    # Fires and sacks: about 2400 BCE, by Babylon, by Rome and by the Khwarazmians.
    for name, before, after in ((hill, -2402, -2399), (hill, -588, -585), (valley, 67, 70), (valley, 1242, 1246)):
        assert share(name, after) < share(name, before) / 3


def test_the_jewish_quarter_falls_in_after_1948_and_todays_houses_there_are_the_settlers():
    assert share("Jewish quarter", 1929) > 0.7 and share("Jewish quarter", 1965) == 0
    geography = place.content("geography")
    entry = next(t for t in geography["towns"] if t["name"] == "Jewish quarter")
    assert entry["burned"] == 1948 and 1980 < modern.RESTORED[0] < modern.RESTORED[1] < 1995


def test_the_walls_of_the_hill_hold_its_houses():
    geography = place.content("geography")
    town = next(q for q in quarters(geography["towns"]) if q.name == "Tell er-Rumeideh").area
    for wall in geography["walls"]:
        ring = shapely.Polygon(place.line(wall["points"]).coords)
        # The articles give the walled town 20 to 35 dunams.
        assert 20_000 < ring.area < 50_000 and ring.buffer(8).contains(town)


def test_vines_are_lower_than_olives_and_oaks_come_before_both():
    planting = Planting(shapely.Polygon(), [], seed=5)
    trees.groves(planting, shapely.box(-3800, -900, -2100, 700), [Building(shapely.box(9000, 9000, 9010, 9010), "villa", 6, 1990, place.NOW)])
    rows = planting.all()
    planted = rows[rows[:, 5] == place.NOW]
    vines, olives = (planted[planted[:, 3] == TREES[kind]] for kind in ("round", "olive"))
    assert len(vines) > 200 and len(olives) > 200 and np.median(vines[:, 2]) < np.median(olives[:, 2]) * 0.65
    assert (rows[rows[:, 4] == place.HEBRON.first][:, 3] == TREES["round"]).all()


def test_the_first_people_have_huts_and_judah_has_stone_houses():
    lot, rng = shapely.box(0, 0, 11, 12), np.random.default_rng(3)
    huts, houses = ([fabric.house("tell", lot, year, year + 200, rng) for _ in range(30)] for year in (-3299, -800))
    assert max(h.height for h in huts) <= 3 and all(not h.paved for h in huts)
    assert np.median([h.height for h in houses]) > 3 and {h.kind for h in houses} <= {"mudbrick", "adobe"}


def test_herods_enclosure_takes_its_land_and_its_yard_is_level():
    shape = {"kind": "haram", "width": 34.5, "depth": 59, "height": 16, "thick": 2.65, "floor": 6.5}
    land = landmarks.footprint(shape, "whole", 0, 0, 90, None)
    west, south, east, north = land.bounds
    assert 59 <= east - west < 70 and 34 <= north - south < 45 and "haram" in landmarks.KINDS & landmarks.LEVEL


@pytest.mark.parametrize(("year", "old", "kinds"), [(1700, True, {"bayed", "mudbrick"}), (1935, False, {"khedival", "villa"}), (1995, False, {"polykatoikia", "slab"})])
def test_todays_houses_look_their_age(year, old, kinds):
    row = today.Outline("w1", {"building": "yes"}, shapely.box(0, 0, 14, 14), shapely.Point(7, 7))
    assert {modern.looks(row, year, 12, crowded=False, old=old, rng=np.random.default_rng(seed))[0] for seed in range(20)} <= kinds


def test_the_town_grows_outward_and_its_years_reach_today():
    years = [year for year, _ in lots.outlines(place.content("geography")["later"])]
    assert years == sorted(years)
    first, step = hebron.OLD_YEARS
    assert first < place.HEBRON.first and first + 254 * step >= hebron.LATER
    assert [n["until"] for n in hebron.NAMES] == sorted(n["until"] for n in hebron.NAMES)


def test_the_pools_leave_the_landmarks_dry():
    found = hebron.waters(place.content("geography"), [])
    for entry in place.content("landmarks"):
        if "at" in entry and entry["shape"]["kind"] != "basin":
            at = shapely.Point(place.spot(entry["at"]))
            assert not any(water.buffer(3).contains(at) for _, water in found.ages), entry["id"]
