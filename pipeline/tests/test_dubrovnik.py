"""What Dubrovnik has that other cities do not: a cove filled between two towns, and houses that each have a history on one lot."""

from __future__ import annotations

import numpy as np
import pytest
import shapely

from atlas.derivations.alexandria import waters
from atlas.derivations.antioch.fabric import heaps
from atlas.derivations.city import place
from atlas.derivations.city.buildings import KINDS, Building
from atlas.derivations.city.today import Outline
from atlas.derivations.dubrovnik import fabric, modern

# Ships and breakwaters, which stand in the water.
AFLOAT = {"boats", "boats-today", "carrack", "galleon", "hull", "kase", "harbour-chain", "cruise-one"}
SAINT_BLAISE, OLD_CATHEDRAL = [42.6413, 18.1100], [42.6399, 18.1104]


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.DUBROVNIK):
        yield


def _changes():
    """The changes of the content on land without a sea, so that only they make water."""
    return waters.Changes(shapely.Polygon(), place.content("geography")["shores"])


def test_the_cove_parts_the_rock_from_the_slope_and_fills_from_the_west():
    cove = [shapely.Point(place.spot(at)) for at in ([42.6414, 18.1085], [42.6412, 18.1098], [42.6412, 18.1108])]
    changes = _changes()
    wet = {year: [changes.water(year).buffer(1).contains(point) for point in cove] for year in (400, 1100, 1200, 1300)}
    assert wet[400] == [True, True, True]
    assert wet[1100] == [False, True, True]
    assert wet[1200] == [False, False, True]
    assert wet[1300] == [False, False, False]


def test_landmarks_stand_on_land():
    changes = _changes()
    wet = waters.Wet(waters.Waters(shapely.Polygon(), [(until, changes.water(until - 1)) for until in changes.years]))
    wrong = []
    for entry in place.content("landmarks"):
        if "at" not in entry or entry["id"] in AFLOAT:
            continue
        for start, end, *_ in entry["phases"]:
            for a, b in wet.at(np.array([place.spot(entry["at"])]))[0]:
                if a < place.year(end) and place.year(start) < b:
                    wrong.append((entry["id"], start, end, a, b))
    assert not wrong


def _town():
    """The houses of 400 lots away from the Placa, each with its history since 1296."""
    lots = [Outline(f"w{i}", {"building": "yes"}, shapely.box(i * 12, 0, i * 12 + 11, 12), shapely.Point(i * 12 + 5, 6)) for i in range(400)]
    placa = shapely.LineString([(0, 5000), (10, 5000)])
    return [list(modern.old_town(lot, placa, np.random.default_rng(i))) for i, lot in enumerate(lots)]


def test_each_lot_has_one_house_at_a_time_until_today():
    for houses in _town():
        assert houses[0].start > modern.FIRE and houses[-1].end == place.NOW
        assert all(a.end <= b.start for a, b in zip(houses, houses[1:], strict=False))


def test_the_earthquake_ends_most_houses_and_wood_ends_before():
    houses = [house for lot in _town() for house in lot]
    before = [h for h in houses if h.start < modern.QUAKE <= h.end]
    fell = sum(h.end == modern.QUAKE for h in before) / len(before)
    assert 0.6 < fell < 0.85
    assert max(h.end for h in houses if h.kind == "wooden") <= modern.WOOD_ENDS[1]


def test_the_shells_open_a_tenth_of_the_roofs_for_a_few_years():
    houses = [house for lot in _town() for house in lot]
    opened = [h for h in houses if h.kind == "roofless"]
    assert 0.06 < len(opened) / 400 < 0.17
    assert all(h.start == modern.SIEGE and h.end <= 2000 for h in opened)


def test_heaps_lie_after_the_earthquake_and_not_after_a_house_that_was_taken_down():
    lot = shapely.box(0, 0, 14, 14)
    fell, removed = Building(lot, "ragusan", 12, 1450, 1667, seed=7), Building(lot, "ragusan", 12, 1450, 1640, seed=7)
    assert [h.start for h in heaps([fell, removed], fabric.FALLS)] == [1667]


def test_every_name_on_the_ground_is_of_a_kind_that_the_map_knows():
    # AREAS in web/src/city/names.ts. With another kind the page stops.
    assert {q["kind"] for q in place.content("geography")["quarters"]} <= {"hill", "quarter", "water"}


def test_the_style_of_the_houses_is_known():
    assert {"ragusan", "roofless", "wooden", "medieval", "domus"} <= set(KINDS)
