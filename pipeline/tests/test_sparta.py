"""What Sparta has that other cities do not: villages without a wall, a hill that a theatre was cut into, and a town that moved away and back."""

import numpy as np
import pytest
import shapely

from atlas.derivations import sparta
from atlas.derivations.city import ground, landmarks, lots, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.sparta import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SPARTA):
        yield


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int, middle=(0.0, 0.0)) -> np.ndarray:
        x, y = ground.centres(half, cells, middle)
        return np.broadcast_to(height(x, y), x.shape).astype(float)
    fine = place.SPARTA.fine
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 1024, fine), fine)


def house(x: float, y: float, start: int, end: int, kind: str = "medieval", seed: int = 7) -> Building:
    return Building(shapely.box(x, y, x + 9, y + 9), kind, 6, start, end, seed=seed)


def test_sparta_had_no_wall_until_the_palisade():
    walls = [(place.year(w["from"]), place.year(w["to"])) for w in place.content("geography")["walls"] if "Apollo" not in w["name"]]
    assert min(start for start, _ in walls) == -314
    # The wall of Nabis stood for 19 years.
    assert (-206, -187) in walls


def test_the_villages_keep_fields_between_their_hamlets():
    square = shapely.box(-400, -400, 400, 400)
    pieces = list(lots.lots(square, block=2600, lot=480, gap=3.4, rng=np.random.default_rng(1)))
    quarter = fabric.Quarter("Mesoa", square, np.array([-900, -400]), np.array([0.2, 0.2]), 480)
    order = fabric.hamlets(quarter, pieces, np.random.default_rng(2), _ground(lambda x, _: x * 0 + 200))
    middles = np.array([p.centroid.coords[0] for p in pieces])
    built = middles[order < 0.2]
    assert abs(len(built) / len(pieces) - 0.2) < 0.02
    # Of a village spread evenly each of the 64 squares of 100 metres would hold a house.
    held = {(int(x // 100), int(y // 100)) for x, y in built}
    assert len(held) < 48


def test_the_earthquake_fells_the_houses_of_the_villages_and_not_those_of_the_mountain():
    fell, far = house(-300, 1000, -520, -450, "mudbrick"), house(-6500, 3000, -520, -450, "mudbrick")
    heaps = fabric.heaps([fell, far])
    assert [h.kind for h in heaps] == ["ruin"] and heaps[0].start == fabric.QUAKE and fell.end == fabric.QUAKE and far.end == -450


def test_mystras_keeps_shells_and_heaps_after_1825_but_no_heap_on_a_steep_slope():
    burned = [house(-5600 + 12 * i, 900, 1700, 1826, seed=i) for i in range(36)]
    left = fabric.walls(burned)
    assert all(b.end == fabric.BURNED for b in burned)
    shells = [b for b in left if b.kind == "roofless"]
    assert 5 < len(shells) < 25 and all(b.end == place.NOW for b in shells)
    assert len(fabric.level(left, _ground(lambda x, _: x * 0.6))) == len(shells)
    assert len(fabric.level(left, _ground(lambda x, _: x * 0))) == len(left)
    assert not fabric.walls([house(-2200, 1600, 1700, 1826)])


def test_the_hill_is_whole_before_the_theatre_and_people_lived_on_its_floor_later():
    entries = place.content("landmarks")
    theatre = next(e for e in entries if e["id"] == "theatre")
    x, y = place.spot(theatre["at"])
    hollow = _ground(lambda a, b: np.where(np.hypot(a - x, b - y) < 60, 200.0, 230.0))
    old = sparta.whole_hill(hollow, entries)
    assert float(old.at(x, y)[0]) == pytest.approx(230, abs=1) and float(old.at(x + 200, y)[0]) == pytest.approx(230)
    _, taken, _ = landmarks.landmarks([theatre], [], hollow)
    free = sparta.in_theatre(taken, entries)
    homes = [shape for shape, start, end in free if start == 960]
    assert homes and not homes[0].contains(shapely.Point(x, y))
    assert all(shape.contains(shapely.Point(x, y)) for shape, start, _ in free if start == -29)


def test_the_new_landmarks_take_their_land_and_reach_their_height():
    seat = {"kind": "lakonian", "form": "throne", "width": 22, "depth": 20, "height": 8, "statue": 15}
    assert landmarks.top(seat) == 15
    assert landmarks.footprint({"kind": "lakonian", "form": "round", "width": 43, "depth": 43, "height": 4}, "whole", 0, 0, 0, None).area > 1400
    assert "lakonian" in landmarks.KINDS


def test_the_town_grows_outward_and_the_oldest_cover_reaches_its_first_village():
    years = [year for year, _ in lots.outlines(place.content("geography")["later"])]
    assert years == sorted(years)
    first, step = sparta.OLD_YEARS
    assert first <= place.SPARTA.first and first + 254 * step >= sparta.LATER
    assert [n["until"] for n in sparta.NAMES] == sorted(n["until"] for n in sparta.NAMES)
    assert modern.nearness(shapely.Point(modern.MIDDLE)) == 1 and modern.nearness(shapely.Point(3000, 800)) == 0
