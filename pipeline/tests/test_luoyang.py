"""What Luoyang has that no other city has: the turned plan of the Sui and Tang city astride the Luo, the Northern Wei
wards, and rivers drawn as strips along a line."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.luoyang import fabric, grid, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.LUOYANG):
        yield


def _geography() -> dict:
    return {"tang": {"origin": [34.63296, 112.46064], "turn": 6.4}, "wei": {"origin": [34.70750, 112.61220]}}


def test_the_tang_plan_turns_with_its_axis_and_keeps_its_wards_out_of_the_river():
    frame = grid.Frame([34.63296, 112.46064], 6.4)
    # The axis leans west as it runs north, so the Yingtian Gate lies west of Dingding Gate.
    gate = frame.put(shapely.Point(0, grid.PALACE[2]))
    assert gate.x < frame.x and gate.y - frame.y == pytest.approx(grid.PALACE[2] * np.cos(np.radians(6.4)), abs=0.5)
    # A river across the middle of the city, 400 metres wide.
    river = frame.put(shapely.box(grid.WEST - 500, 3600, grid.EAST + 500, 4000))
    plan = grid.tang(_geography(), river)
    assert plan.wards and not any(w.shape.intersects(river) for w in plan.wards)
    assert {w.name for w in plan.wards if w.kind == "market"} == {"South Market", "North Market", "West Market"}
    # No two wards overlap, and none lies in the palaces.
    shapes = [w.shape for w in plan.wards]
    assert shapely.union_all(shapes).area == pytest.approx(sum(s.area for s in shapes), rel=1e-6)
    assert not any(s.intersects(plan.palace) or s.intersects(plan.imperial) for s in shapes)


def test_the_lanes_of_a_turned_ward_cross_it_along_the_plan():
    frame = grid.Frame([34.63296, 112.46064], 6.4)
    ward = grid.Ward("ward", frame.box(100, 600, 100, 600), 4, -1, "ward", 6.4, (frame.x, frame.y))
    lanes = list(shapely.get_parts(ward.lane_lines()))
    assert len(lanes) == 2
    for lane in lanes:
        (x0, y0), (x1, y1) = lane.coords
        bearing = np.degrees(np.arctan2(y1 - y0, x1 - x0)) % 90
        assert bearing == pytest.approx(6.4, abs=0.01)


def test_wards_are_near_the_river_south_far_out_or_in_between():
    def kind(column: int, row: int) -> str:
        return fabric.kind_of(grid.Ward("w", shapely.Polygon(), column, row))

    assert kind(3, 2) == "near" and kind(3, -7) == "near"
    assert kind(3, -1) == "south" and kind(10, -4) == "south"
    assert kind(3, -4) == "middle"


def test_the_northern_wei_wards_keep_out_of_the_walls_and_the_river():
    frame = grid.Frame([34.70750, 112.61220], 0.0)
    walls = frame.box(0, 2650, 0, 4770)
    river = frame.box(-5000, 7000, -1900, -1500)
    wards, streets = grid.wei(_geography(), river, walls)
    assert len(wards) > 40 and streets
    assert not any(w.shape.intersects(walls) or w.shape.intersects(river) for w in wards)
    assert [w.name for w in wards if w.kind == "market"] == ["Great Market"]


def test_a_river_with_only_a_line_is_a_strip_and_can_end_at_a_longitude():
    west, east = place.spot([34.66, 112.50]), place.spot([34.66, 112.54])
    line = shapely.LineString([place.to_globe(*west), place.to_globe(*east)])
    river = Feature("w1", {"waterway": "river"}, line)
    geography = {"waters": {"others": 1950, "entries": [{"name": "River", "line": "w1", "width": 100, "east_of": 112.52, "from": 1000}]}}
    found = waters.waters([river], geography, [])
    middle = place.spot([34.66, 112.52])[0]
    assert found.today.bounds[0] == pytest.approx(middle, abs=1)
    # The strip is cut straight in the west and keeps its round end in the east.
    assert found.today.area == pytest.approx((east[0] - middle) * 100 + np.pi * 50**2 / 2, rel=0.005)
    # Before its year the river is not there.
    assert next(shape for until, shape in found.ages if until == 999).is_empty
