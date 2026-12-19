"""What Timbuktu has that no other city has: its mosques and tombs of banco, the huts around the town that grow fewer
through the centuries, and today's houses of banco and cement."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place, today
from atlas.derivations.timbuktu import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.TIMBUKTU):
        yield


def test_a_mosque_of_banco_takes_its_walls_and_names_its_minaret():
    mosque = {"kind": "sahel", "width": 30, "depth": 40, "height": 7, "court": [12, 14], "towers": [{"at": [0, -12], "side": 7, "height": 15}]}
    assert landmarks.footprint(mosque, "whole", 0, 0, 0, None).area == pytest.approx(1200)
    assert landmarks.top(mosque) == 15
    assert landmarks.top({"kind": "sahel", "width": 6, "depth": 6, "height": 3.5, "tomb": True}) == 3.5


def test_huts_grow_fewer_through_the_centuries_and_towards_the_market():
    assert fabric.hut_share(1100) > fabric.hut_share(1510) > fabric.hut_share(1853) > fabric.hut_share(2000)

    def huts(year, edge):
        rng = np.random.default_rng(3)
        made = [fabric.house("town", shapely.box(0, 0, 14, 16), year, year + 80, rng, edge) for _ in range(300)]
        return sum(b.kind == "hut" for b in made) / len(made)

    assert huts(1400, 1.0) > huts(1400, 0.0) > huts(1850, 0.0)
    tent = fabric.house("camp", shapely.box(0, 0, 30, 30), 1100, 1150, np.random.default_rng(1))
    assert tent.kind == "hut" and tent.height < 2 and not tent.paved


def test_houses_of_today_are_banco_and_newer_ones_often_cement():
    row = today.Outline("w1", {"building": "house"}, shapely.box(0, 0, 12, 12), shapely.Point(6, 6))
    rng = np.random.default_rng(2)
    assert {modern.looks(row, 1950, 4.0, rng=rng)[0] for _ in range(40)} == {"mudbrick"}
    late = {modern.looks(row, 2010, 4.0, rng=rng)[0] for _ in range(80)}
    assert {"dusty", "mudbrick"} <= late
    assert all(modern.looks(row, 2010, 4.0, rng=rng)[1] < 8 for _ in range(40))
