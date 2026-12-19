"""What Gyeongju has that no other city has: the plan of the Silla city, its wards, and the railways that closed."""

import numpy as np
import pytest
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.derivations import gyeongju
from atlas.derivations.city import landmarks, place
from atlas.derivations.gyeongju import fabric, grid
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.GYEONGJU):
        yield


def test_blocks_lie_between_their_streets_and_turn_with_the_plan():
    block = grid.block(0, 0)
    x, y = np.array(block.exterior.coords).T
    u, v = grid.to_plan(x, y)
    # The origin is a crossing of two avenues, so the block between them and two streets is smaller by half of each width.
    assert np.ptp(u) == pytest.approx(grid.EAST - grid.AVENUE / 2 - grid.STREET / 2, abs=0.01)
    assert np.ptp(v) == pytest.approx(grid.NORTH - grid.AVENUE / 2 - grid.STREET / 2, abs=0.01)
    assert u.min() == pytest.approx(grid.AVENUE / 2, abs=0.01) and v.min() == pytest.approx(grid.AVENUE / 2, abs=0.01)


def test_a_ward_keeps_its_houses_to_the_blocks_inside_its_area_and_its_years():
    lat, lon = grid.ORIGIN
    area = [[lat - 0.001, lon - 0.001], [lat + 0.004, lon - 0.001], [lat + 0.004, lon + 0.004], [lat - 0.001, lon + 0.004]]
    geography = {"gardens": [], "wards": [
        {"name": "Ward", "levels": [[700, 0.6], [800, 0.6]], "area": area},
        {"name": "Hamlet", "style": "pit", "plan": False, "levels": [[100, 0.3], [200, 0.3]], "area": area},
    ]}
    houses = fabric.wards(geography, shapely.Polygon())
    ward = [b for b in houses if b.start >= 690]
    blocks = shapely.union_all([shape for _, shape in grid.blocks(place.area(area))]).buffer(0.5)
    assert ward and all(blocks.contains(b.shape) for b in ward)
    assert all(b.end <= 810 for b in ward)
    # The hamlet takes what the ward left of its area, which is nothing: the first ward holds it.
    assert not [b for b in houses if b.start < 300]


def test_the_streets_of_a_ward_show_from_when_it_was_laid_out_while_houses_stand_beside_them():
    lat, lon = grid.ORIGIN
    area = [[lat - 0.001, lon - 0.001], [lat + 0.0035, lon - 0.001], [lat + 0.0035, lon + 0.0035], [lat - 0.001, lon + 0.0035]]
    geography = {"gardens": [], "wards": [{"name": "Ward", "laid_out": 600, "levels": [[500, 0.6], [900, 0.6], [1000, 0.0]], "area": area}]}
    houses = fabric.wards(geography, shapely.Polygon())
    streets = fabric.streets(geography, houses)
    assert streets and min(s["from"] for s in streets) == 600
    assert all(s["to"] <= 1010 for s in streets)
    assert not fabric.streets(geography, [])


def test_old_railways_run_until_they_closed_and_new_ones_from_their_year():
    new = Feature("w2", {"railway": "rail", "name": "경부고속선"}, shapely.LineString(np.column_stack(place.to_globe([500, 500], [0, 900]))))
    old = Feature("w1", {"railway": "disused", "name": "구 동해선"}, shapely.LineString(np.column_stack(place.to_globe([0, 0], [0, 900]))))
    ways = gyeongju._ways([old, new], shapely.prepared.prep(shapely.Polygon()), cKDTree([[0, 0], [1, 1]]), np.array([1900, 1900]), shapely.Polygon())
    spans = sorted((w["from"], w["to"]) for w in ways)
    assert spans == [(1918, 2021), (2010, place.NOW)]


def test_the_stone_pagoda_and_cheomseongdae_take_their_foot_from_the_houses():
    pagoda = landmarks.footprint({"kind": "seoktap", "base": 4.4, "height": 10.75, "storeys": 3}, "whole", 0, 0, 0, None)
    tower = landmarks.footprint({"kind": "cheomseong", "base": 5.35, "diameter": 4.93, "top": 2.85, "height": 9.17}, "whole", 0, 0, 0, None)
    assert pagoda.area == pytest.approx(4.4**2) and tower.area == pytest.approx(5.35**2)
