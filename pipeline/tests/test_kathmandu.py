"""What Kathmandu has that no other city has: its temples and stupas, the Newar houses, and today's houses dated by the
old towns."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place, today
from atlas.derivations.kathmandu import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.KATHMANDU):
        yield


def test_a_temple_takes_its_plinth_and_a_stupa_its_lowest_terrace_or_its_dome():
    temple = landmarks.footprint({"kind": "degah", "width": 12, "depth": 10, "height": 15, "roofs": 2}, "whole", 0, 0, 0, None)
    terraced = landmarks.footprint({"kind": "stupa", "diameter": 37, "height": 36, "base": [82, 6, 3]}, "whole", 0, 0, 0, None)
    round_ = landmarks.footprint({"kind": "stupa", "diameter": 22, "height": 36, "base": [27, 1.5, 1], "round": True}, "whole", 0, 0, 0, None)
    mound = landmarks.footprint({"kind": "stupa", "diameter": 18, "height": 8, "grass": True}, "whole", 0, 0, 0, None)
    assert temple.area == pytest.approx(120)
    assert terraced.area == pytest.approx(82**2)
    assert round_.area == pytest.approx(np.pi * 13.5**2, rel=0.01)
    assert mound.area == pytest.approx(18**2)


def test_newar_houses_rise_from_two_storeys_to_three_or_four_under_the_mallas():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 10, 12)
    early = [fabric.house("newar", lot, 600, 800, rng).height for _ in range(50)]
    late = [fabric.house("newar", lot, 1500, 1700, rng).height for _ in range(50)]
    assert max(early) < 2.5 * 2.8 + 1 < min(late)
    farm = fabric.house("farm", shapely.box(0, 0, 10, 10), 1500, 1700, rng)
    assert farm.kind == "kayabuki" and not farm.paved


def test_houses_built_before_the_1960s_are_newar_and_later_ones_brick_and_concrete():
    row = today.Outline("w1", {"building": "house"}, shapely.box(0, 0, 9, 10), shapely.Point(4.5, 5))
    rng = np.random.default_rng(2)
    assert modern.looks(row, 1950, 9.0, rng=rng)[0] == "canal"
    assert {modern.looks(row, 1990, 9.0, rng=rng)[0] for _ in range(40)} <= {"redbrick", "painted", "dusty"}
    tall = today.Outline("w2", {"building": "apartments", "building:levels": "15"}, shapely.box(0, 0, 30, 30), shapely.Point(15, 15))
    assert modern.looks(tall, 2010, 9.0, rng=rng) == ("slab", pytest.approx(15 * 2.9 + 0.8))
    # A temple keeps the old look whatever year OpenStreetMap's outline would give it.
    shrine = today.Outline("w3", {"building": "yes", "amenity": "place_of_worship"}, shapely.box(0, 0, 8, 8), shapely.Point(4, 4))
    assert modern.historic(shrine.tags) and modern.looks(shrine, 2010, 9.0, rng=rng)[0] == "canal"


def test_small_outlines_far_from_the_middle_are_left_out_unless_named(monkeypatch):
    def outline(name, x, side, tags):
        return today.Outline(name, tags, shapely.box(x, 0, x + side, side), shapely.Point(x + side / 2, side / 2))

    rows = [outline("near", 100, 6, {"building": "house"}), outline("far", 8000, 6, {"building": "house"}),
            outline("named", 8000, 6, {"building": "temple", "name": "Mandir"}), outline("big", 8000, 12, {"building": "house"})]
    monkeypatch.setattr(today, "outlines", lambda features, taken: rows)
    assert [row.name for row in modern.outlines([], set())] == ["near", "named", "big"]
