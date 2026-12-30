"""What Pergamon has that other cities do not: contour lines that say only their last digit, terraces on a steep hill, and a valley that a dam filled."""

import numpy as np
import pytest
import shapely

from atlas.derivations import pergamon
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.pergamon import fabric, relief, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.PERGAMON):
        yield


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return np.broadcast_to(height(x, y), x.shape).astype(float)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 512))


def _feature(name: str, shape: shapely.Geometry) -> Feature:
    return Feature(name, {}, shapely.transform(shape, lambda p: np.column_stack(place.to_globe(p[:, 0], p[:, 1]))))


def test_lines_that_say_only_their_last_digit_find_their_heights():
    # A slope of 1 in 10 from west to east, seen by a satellite that is 1.6 metres low and off by up to a metre and a half.
    lines = {"10m": [], "05m": [], "02m": [], "01m": []}
    for level in range(100, 141):
        kind = "10m" if level % 10 == 0 else "05m" if level % 5 == 0 else "02m" if level % 2 == 0 else "01m"
        lines[kind].append(np.column_stack([np.full(40, (level - 100) * 10.0), np.linspace(0, 800, 40)]))
    seen = lambda p: 100 + p[:, 0] / 10 - 1.6 + 1.5 * np.sin(p[:, 1] / 40)  # noqa: E731
    heights, frame = relief.risen(lines, seen)
    x = np.array([33.0, 155.0, 287.0])
    np.testing.assert_allclose(heights(np.column_stack([x, np.full(3, 400.0)])), 100 + x / 10 - 1.6, atol=0.6)
    assert frame.bounds == (0, 0, 400, 800)


def test_the_valley_lies_under_the_lake_until_the_dam():
    geography = place.content("geography")
    lake = shapely.Point(700, 1900).buffer(500)
    before, today = relief.dammed(_ground(lambda x, y: np.full_like(x, 120.0)), geography, lake, shapely.box(1000, 700, 1100, 760))
    east, north = place.spot(geography["valley"]["river"][-10][:2])
    assert before.at(np.array([east]), np.array([north]))[0] < 90
    assert today.at(np.array([700.0]), np.array([1900.0]))[0] == pytest.approx(120, abs=0.1)


def test_a_mound_leaves_the_slope_it_stood_on():
    slope = lambda x, y: 50 + x / 100  # noqa: E731
    mound = {"at": place.to_globe(200.0, -900.0)[::-1], "radius": 60}
    bulge = _ground(lambda x, y: slope(x, y) + np.clip(20 - np.hypot(x - 200, y + 900) / 3, 0, None))
    flat = relief.flattened(bulge, [mound])
    assert flat.at(np.array([200.0]), np.array([-900.0]))[0] == pytest.approx(52, abs=0.3)


def test_seats_all_around_leave_lower_ground_as_it_is():
    heights = relief.funnel(_ground(lambda x, y: 100 + np.clip(x, -10, 30)), "Amphitheatre", (0.0, 0.0), 20, 60, 98, 120, 0, 360)
    assert heights.at(np.array([-50.0]), np.array([0.0]))[0] == pytest.approx(90, abs=0.5)
    assert heights.at(np.array([5.0]), np.array([0.0]))[0] == pytest.approx(97.4, abs=0.5)


def test_the_terraces_climb_from_the_gate_to_the_temple_of_trajan():
    top = {entry["name"]: entry["top"] for entry in place.content("geography")["retaining"]}
    names = ["Lower Agora", "lower gymnasium", "middle gymnasium", "upper gymnasium", "Sanctuary of Demeter", "Great Altar", "Sanctuary of Athena", "Temple of Trajan"]
    heights = [next(z for name, z in top.items() if name.endswith(end)) for end in names]
    assert heights == sorted(heights)


def test_the_selinus_goes_under_the_court_and_the_ketios_becomes_a_lake():
    geography = place.content("geography")
    bed = shapely.LineString([(60, -120), (420, -480)])
    lake = shapely.Point(700, 2400).buffer(600)
    features = [_feature(name, bed if name == "w208533459" else shapely.LineString([(9000, 9000 + i), (9100, 9000 + i)])) for i, name in enumerate(geography["rivers"])]
    waters = water.ages(geography, features, [], lake)
    middle = place.area(geography["covered"]["area"]).centroid
    assert [until for until, _ in waters.ages] == [geography["covered"]["from"], geography["valley"]["until"]]
    first, second = (shape for _, shape in waters.ages)
    assert first.intersects(middle.buffer(15)) and not second.intersects(middle.buffer(15))
    assert waters.today.contains(lake.centroid) and not second.contains(lake.centroid)


def test_houses_that_fell_leave_heaps_until_new_ones_stand():
    shape = shapely.box(0, 0, 12, 12)
    old = fabric.Building(shape, "house", 5, 100, 255, seed=3)
    new = fabric.Building(shape, "house", 5, 290, 400, seed=4)
    heap, = fabric.heaps([old, new])
    assert heap.kind == "ruin" and heap.start == 255 and heap.end <= 290


def test_the_altar_and_the_red_hall_take_their_land():
    assert "pergamene" in landmarks.KINDS and "pergamene" in landmarks.LEVEL
    first, step = pergamon.OLD_YEARS
    assert first < place.PERGAMON.first and first + 254 * step >= pergamon.LATER
