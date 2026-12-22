"""What Petra has that other cities do not: cliffs that the height model smooths and gorges it closes, fronts cut into the rock with level
ground before them, and houses whose stones lie where they fell."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.petra import fabric, relief


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.PETRA):
        yield


def grounds(height) -> ground.Ground:
    """The ground whose height is a function of the place, on coarse grids."""
    return ground.Ground(*(height(*ground.centres(half, cells)).astype(float) for half, cells in ((place.HALF, 650), (place.INNER, 512))))


def slope(x, y):
    # 100 metres up over 60 metres of ground, as the height model shows a cliff.
    return 900 + np.clip((x + 30) / 60, 0, 1) * 100


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def test_a_smoothed_cliff_stands_again_in_its_place_and_as_high():
    before, after = grounds(slope), relief.cliffs(grounds(slope))
    x = np.arange(-60, 61, 5.0)
    was, now = (g.at(x, np.zeros_like(x)) for g in (before, after))
    assert np.abs(np.diff(now)).max() > 1.25 * np.abs(np.diff(was)).max()
    assert now[0] == pytest.approx(900, abs=1) and now[-1] == pytest.approx(1000, abs=1)
    assert after.at(np.array([0.0]), np.array([0.0]))[0] == pytest.approx(950, abs=15)
    # Gentle ground stays as it is.
    gentle = grounds(lambda x, y: 900 + 0.05 * x)
    assert np.abs(relief.cliffs(gentle).inner - gentle.inner).max() < 0.5


def test_a_gorge_is_open_to_its_floor_between_high_walls():
    rock = grounds(lambda x, y: np.where(np.abs(x) < 300, 1000.0, 940.0))
    line = [spot(-400, 0), spot(400, 0)]
    cut = relief.cut(rock, [{"name": "Gorge", "width": 5, "points": line}])
    floor = cut.at(np.array([-150.0, 0.0, 150.0]), np.zeros(3))
    assert np.abs(floor - 940).max() < 12
    assert cut.at(np.array([0.0]), np.array([60.0]))[0] > 990


def test_a_mountain_stands_behind_a_front_and_leaves_the_streets_free():
    shape = {"kind": "rockcut", "width": 60, "depth": 30, "height": 50, "facade": [25, 39], "style": "treasury"}
    street = shapely.box(-200, 60, 200, 70)
    after = relief.stand(grounds(lambda x, y: 900 + 0 * x), [(0.0, 0.0, 900.0, 90, shape)], street)
    # The front faces east, and the rock lies in the west of it.
    behind, before, far, on_street = after.at(np.array([-28.0, 15.0, -25.0, -25.0]), np.array([0.0, 0.0, 150.0, 65.0]))
    assert after.at(np.array([-3.0]), np.array([0.0]))[0] == pytest.approx(900, abs=0.5)
    # A valley before the front stays as deep as it is.
    valley = grounds(lambda x, y: 900 - np.clip(x - 20, 0, 40))
    assert np.abs(relief.stand(valley, [(0.0, 0.0, 900.0, 90, shape)], street).inner - valley.inner)[:, 262:].max() < 0.01
    assert behind > 940 and before == pytest.approx(900, abs=0.5) and far == pytest.approx(900, abs=0.5) and on_street < 905


def test_the_ground_before_a_front_is_level_and_the_cliff_behind_it_is_not_cut_away():
    shape = {"kind": "rockcut", "width": 60, "depth": 30, "height": 50, "facade": [25, 39], "style": "treasury"}
    court = landmarks.forecourt(shape, 0, 0, 90)
    assert court.contains(shapely.Point(10, 0)) and not court.contains(shapely.Point(-12, 0))
    footprint = landmarks.footprint(shape, "whole", 0, 0, 90, None)
    # The place is the foot of the front, and the rock lies behind it.
    assert footprint.contains(shapely.Point(-15, 0)) and not footprint.contains(shapely.Point(5, 0))
    free = landmarks.footprint({**shape, "free": True, "width": 8, "depth": 8}, "whole", 0, 0, 0, None)
    assert free.contains(shapely.Point(0, 3)) and free.contains(shapely.Point(0, -3))


def test_the_stones_of_a_house_lie_where_it_fell_until_another_takes_its_place():
    lot = shapely.box(0, 0, 14, 14)
    fell = Building(lot, "nabataean", 4, 40, 363, seed=3)
    after = Building(lot, "nabataean", 3, 380, 600, seed=4)
    tent = Building(shapely.box(50, 0, 62, 4), "tent", 2, -300, -60, seed=5)
    lone = [Building(shapely.box(100 * i, 100, 100 * i + 12, 112), "nabataean", 4, 40, 363, seed=i) for i in range(1, 60)]
    heaps = fabric.heaps([fell, after, tent, *lone])
    assert not [h for h in heaps if h.start == 363 and h.shape.intersects(lot) and h.end > 380]
    assert not [h for h in heaps if h.shape.intersects(tent.shape)]
    lasting = [h for h in heaps if h.shape.bounds[1] == 100 and h.end == place.NOW]
    assert 15 < len(lasting) < 50 and all(h.kind == "nabataean" and h.height < 2 and not h.paved for h in heaps)


def test_the_first_nabataeans_live_in_tents_and_their_grandchildren_in_houses():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 18, 18)
    early = [fabric.house("city", lot, -300, -200, rng).kind for _ in range(300)]
    late = [fabric.house("city", lot, 30, 363, rng).kind for _ in range(300)]
    assert 0.6 < early.count("tent") / 300 < 0.9 and set(late) == {"nabataean"}


def test_every_front_has_its_cliff_and_every_gorge_a_line():
    fronts = [e for e in place.content("landmarks") if e["shape"]["kind"] == "rockcut" and not e["shape"].get("free")]
    assert len(fronts) > 25
    for entry in fronts:
        shape = entry["shape"]
        assert shape["width"] > shape["facade"][0] and shape["height"] > shape["facade"][1], entry["id"]
    names = [g["name"] for g in place.content("geography")["gorges"]]
    assert "The Siq" in names
