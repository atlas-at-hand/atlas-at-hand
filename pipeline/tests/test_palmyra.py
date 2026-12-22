"""What Palmyra has that other cities do not: a village inside the court of a temple, houses that become heaps when the city is
sacked, an oasis that grows and shrinks, and a wall of landmarks blown up in 2015."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.palmyra import fabric, trees


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.PALMYRA):
        yield


def _globe(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def test_the_sacked_city_becomes_heaps_until_a_new_house_comes():
    lot = shapely.box(0, 0, 14, 14)
    sacked = Building(lot, "mudbrick", 4, 150, 275, seed=7)
    rebuilt = Building(lot, "mudbrick", 4, 310, 500, seed=8)
    spared = Building(shapely.box(50, 0, 64, 14), "mudbrick", 4, 150, 420, seed=9)
    assert [(h.start, h.end, h.kind) for h in fabric.heaps([sacked, rebuilt, spared])] == [(275, 310, "adobe")]


def test_houses_in_the_court_keep_clear_of_the_temple_but_not_of_the_court():
    court, bel = shapely.box(-100, -100, 100, 100), shapely.box(-15, -28, 15, 28)
    entries = [{"id": "bel-court", "phases": [1, 2]}, {"id": "bel", "phases": [1]}]
    taken = [(court, 80, 1132), (court, 1132, 2026), (bel, 32, 2026)]
    houses = [Building(shapely.box(x, 0, x + 10, 10), "mudbrick", 4, 1100, 1930, seed=3) for x in (0, 60)]
    assert [b.shape.bounds[0] for b in fabric.within(houses, "bel-court", entries, taken)] == [60]


def test_the_oasis_shrinks_and_grows_again_from_the_spring():
    grove = {"kind": "palms", "area": [_globe(x, y) for x, y in ((0, 0), (900, 0), (900, 900), (0, 900))]}
    geography = {"oasis": {"spring": _globe(0, 0), "levels": [[-2499, 0.3], [200, 1], [900, 0.3], [1900, 0.9], [place.NOW, 0.9]], "groves": [grove]}}
    rows = trees.plant([], [], geography, shapely.Polygon(), [])
    count = lambda year: int(((rows[:, 4] <= year) & (rows[:, 5] > year)).sum())  # noqa: E731
    assert count(250) > 2 * count(1000) and count(1950) > 2 * count(1000) > 0
    early = rows[(rows[:, 4] <= -2000) & (rows[:, 5] > -2000)]
    late = rows[rows[:, 4] > 0]
    assert np.hypot(early[:, 0], early[:, 1]).mean() < np.hypot(late[:, 0], late[:, 1]).mean()


def test_the_theatre_takes_the_land_of_its_seats_and_its_stage():
    shape = {"kind": "palmyrene", "form": "theatre", "width": 70, "depth": 70, "height": 7, "stage": [46, 10, 9]}
    # Its front faces north, so the seats lie in the south and the stage in the north.
    land = landmarks.footprint(shape, "whole", 0, 0, 0, None)
    assert land.contains(shapely.Point(0, -30)) and land.contains(shapely.Point(0, 18)) and not land.contains(shapely.Point(0, 34))


def test_what_was_blown_up_is_rubble_from_2015_on():
    entries = {e["id"]: e for e in place.content("landmarks")}
    for name in ("bel", "baalshamin", "elahbel", "iamblichus", "kitot", "arch"):
        looks = [(start, look) for start, _, look, *_ in entries[name]["phases"]]
        assert looks[-1] == (2015, "floor"), name
    assert entries["tetrapylon"]["phases"][-1][0] == entries["theatre"]["phases"][-1][0] == 2017


def test_the_late_wall_leaves_out_the_southern_town():
    geography = place.content("geography")
    ring = shapely.Polygon([place.spot(p) for w in geography["walls"] if w["name"] == "Wall of Diocletian" for p in w["points"]])
    # About 80 hectares, which is what the README's sources give.
    assert 60e4 < ring.area < 110e4
    south = place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Southern town"))
    assert ring.intersection(south).area < 0.15 * south.area
