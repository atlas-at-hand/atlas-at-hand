"""What Tyre has that other cities do not: an island that a siege tied to the mainland, an isthmus that widens ever since, and two harbours that move."""

from __future__ import annotations

import numpy as np
import pytest
import shapely

from atlas.derivations.alexandria import waters
from atlas.derivations.antioch.modern import _rows as rows_of
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.tyre import fabric

# Ships, jetties and the like, which stand in the water.
AFLOAT = {"north-jetty", "south-breakwater", "trader-north", "trader-south", "fire-ship", "fleet-north", "fleet-south", "venetian-galley", "saladin-galley"}
# The sea of today, roughly, for tests that need no map: everything west of the coast road and off the peninsula.
ISLAND, MAINLAND = [33.2712, 35.1935], [33.2690, 35.2150]


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.TYRE):
        yield


def _changes():
    """The changes of the content on a coast without the isthmus of today, so that only they make land and water."""
    return waters.Changes(shapely.Polygon(), place.content("geography")["shores"])


def _wet(year, at):
    return _changes().water(year).contains(shapely.Point(place.spot(at)))


def test_the_sea_lies_between_the_island_and_the_mainland_until_alexander():
    strait = shapely.LineString([place.spot(ISLAND), place.spot(MAINLAND)])
    changes = _changes()
    crossed = {year: strait.intersection(changes.water(year)).length for year in (-1000, -340, -320, 200, 1200, 1900)}
    assert crossed[-1000] > 500 and crossed[-340] > 500
    assert crossed[-320] < 60 and crossed[200] < 60 and crossed[1200] < 60 and crossed[1900] < 60


def test_the_isthmus_only_grows_after_the_mole():
    changes, around = _changes(), shapely.Point(place.spot([33.2705, 35.2020])).buffer(700)
    sea = [changes.water(year).intersection(around).area for year in (-340, -320, 100, 640, 1290, 1900)]
    assert all(b < a * 1.03 for a, b in zip(sea, sea[1:], strict=False)) and sea[-1] < 0.6 * sea[0]


def test_people_and_houses_stand_on_land():
    changes = _changes()
    ages = waters.Waters(shapely.Polygon(), [(until, changes.water(until - 1)) for until in changes.years])
    wet = waters.Wet(ages)
    wrong = []
    for entry in place.content("landmarks"):
        if "at" not in entry or entry["id"] in AFLOAT:
            continue
        for start, end, *_ in entry["phases"]:
            for a, b in wet.at(np.array([place.spot(entry["at"])]))[0]:
                if a < place.year(end) and place.year(start) < b:
                    wrong.append((entry["id"], start, end, a, b))
    assert not wrong


def test_houses_of_the_island_fall_when_the_city_does_and_leave_heaps():
    lot = shapely.box(0, 0, 14, 14)
    fell = Building(lot, "insula", 12, 1130, 1291, seed=7)
    heaps = fabric.heaps([fell], fabric.FALLS)
    assert [h.start for h in heaps] == [1291] and heaps[0].end > 1330


def test_tents_stand_only_in_the_camps_and_only_for_some_years():
    geography = place.content("geography")
    tents = fabric.tents(geography, shapely.Polygon(), rows_of)
    camps = shapely.union_all([place.area(c["area"]) for c in geography["camps"]])
    assert len(tents) > 300
    assert all(camps.contains(t.shape) and 1930 < t.start < t.end < 1975 for t in tents)


def test_every_name_on_the_ground_is_of_a_kind_that_the_map_knows():
    # AREAS in web/src/city/names.ts. With another kind the page stops.
    assert {q["kind"] for q in place.content("geography")["quarters"]} <= {"hill", "quarter", "water"}
