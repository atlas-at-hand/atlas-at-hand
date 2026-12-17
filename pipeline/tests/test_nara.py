"""What Nara has that no other city has: the plan of Heijō-kyō, ponds that came after it, and the keyhole tombs."""

import numpy as np
import pytest
import shapely

from atlas.derivations import nara
from atlas.derivations.city import landmarks, place
from atlas.derivations.nara import fabric, grid
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.NARA):
        yield


def test_the_plan_puts_the_rajomon_where_it_was_dug_up():
    # The excavated place of the gate at the south end of the Suzaku avenue, 36 rows of blocks south of the palace's edge.
    u, v = 0.0, 2 * grid.BO - grid.ROWS * grid.TSUBO
    x, y = grid.placed(shapely.Point(u, v)).coords[0]
    lon, lat = place.to_globe(x, y)
    assert abs(float(lat) - 34.6530) < 0.0003 and abs(float(lon) - 135.7947) < 0.0003


def test_blocks_lie_between_their_streets_and_turn_with_the_plan():
    block = grid.block("east", 10, 5)
    x, y = np.array(block.exterior.coords).T
    u, v = grid.to_plan(x, y)
    # A block between two lanes is a lane narrower than the spacing on each side, and square in the plan's own metres.
    assert np.ptp(u) == pytest.approx(grid.TSUBO - grid.LANE / 2 - grid.HALF / 2, abs=0.01)
    assert np.ptp(v) == pytest.approx(grid.TSUBO - grid.LANE / 2 - grid.HALF / 2, abs=0.01)
    assert grid.exists("east", 10, 20) and not grid.exists("east", 30, 20) and not grid.exists("west", 10, 20)


def test_the_palace_keeps_its_blocks_from_the_wards():
    geography = {"gardens": [], "heijo": [
        {"name": "Palace", "style": "palace", "lot": 1500, "blocks": [{"side": "east", "rows": [0, 1], "columns": [0, 1]}], "levels": [[710, 0], [784, 0]]},
        {"name": "Ward", "mansions": 1, "blocks": [{"side": "east", "rows": [0, 3], "columns": [0, 1]}], "levels": [[710, 0.5], [784, 0.5]]},
    ]}
    houses = fabric.heijo(geography, shapely.Polygon())
    palace = shapely.union_all([grid.block("east", r, c) for r in (0, 1) for c in (0, 1)])
    assert houses and not any(palace.contains(h.shape.centroid) for h in houses)


def _square(u: float, v: float) -> shapely.Polygon:
    x, y = grid.placed(shapely.Point(u, v)).coords[0]
    lon, lat = place.to_globe(np.array([x, x + 30, x + 30, x]), np.array([y, y, y + 30, y + 30]))
    return shapely.Polygon(np.column_stack([lon, lat]))


def test_ponds_come_after_the_plan_inside_it_and_later_outside_it():
    inside, outside = _square(500, -1000), _square(-9000, -1000)
    pond = Feature("w1", {"natural": "water", "water": "reservoir"}, inside)
    river = Feature("w2", {"natural": "water", "water": "river"}, inside)
    named = Feature("w3", {"natural": "water", "water": "pond"}, inside)
    field = Feature("w4", {"natural": "water", "water": "pond"}, outside)
    lake = Feature("w5", {"natural": "water"}, outside)
    geography = {"waters": {"in_plan": 900, "ponds": 1300, "made": [{"osm": ["w3"], "from": 749}]}}
    made = nara._plan_ponds([pond, river, named, field, lake], geography)["waters"]["made"]
    assert made == [{"osm": ["w3"], "from": 749}, {"osm": ["w1"], "from": 900}, {"osm": ["w4"], "from": 1300}]


def test_a_keyhole_tomb_has_its_round_mound_at_the_back():
    shape = {"kind": "kofun", "length": 200, "diameter": 120, "width": 130}
    foot = landmarks.footprint(shape, "whole", 0, 0, 180, None)
    # Facing south, the round mound lies north and the wide front south.
    assert foot.bounds == pytest.approx((-65, -100, 65, 100), abs=1.5)
    assert foot.intersection(shapely.box(-100, 80, 100, 100)).area < foot.intersection(shapely.box(-100, -100, 100, -80)).area
    round_ = landmarks.footprint({"kind": "kofun", "length": 50, "diameter": 50}, "whole", 0, 0, 0, None)
    assert round_.area == pytest.approx(np.pi * 25**2, rel=0.02)
