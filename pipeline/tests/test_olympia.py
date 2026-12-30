"""What Olympia has that other cities do not: three ages of the ground, and a camp that stands in every fourth year."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.olympia import _track, ancient, camp, relief, trees


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.OLYMPIA):
        yield


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return np.broadcast_to(height(x, y), x.shape).astype(float)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 1024))


def _spot(at: tuple[float, float]) -> tuple[np.ndarray, np.ndarray]:
    return np.array([at[0]]), np.array([at[1]])


def test_mud_covers_the_grove_until_the_dig_and_the_plain_until_today():
    old, buried, now = relief.ages(_ground(lambda x, y: np.full_like(x, 34.0)), place.content("geography"))
    grove, plain = _spot((203, -230)), _spot((800, -150))
    assert old.at(*grove)[0] == pytest.approx(now.at(*grove)[0], abs=0.1)
    assert buried.at(*grove)[0] - old.at(*grove)[0] > 4
    assert now.at(*plain)[0] == pytest.approx(34, abs=0.1)
    assert old.at(*plain)[0] < 31


def test_a_hill_beside_the_grove_is_not_mud():
    old, *_ = relief.ages(_ground(lambda x, y: np.where(y > -70, 70.0, 38.0)), place.content("geography"))
    assert old.at(*_spot((400, -40)))[0] == pytest.approx(70, abs=0.5)


def test_the_camp_stands_in_years_of_games_only():
    entry = next(e for e in place.content("landmarks") if e["id"] == "camp")
    mark = landmarks.described(entry, *place.spot(entry["at"]), None)
    assert all(p["every"] == 4 for p in mark["phases"])
    # 776 BCE is -775. Nero had the games of 65 held in 67.
    assert [p["from"] for p in mark["phases"] if (p["from"] + 775) % 4] == [67]


def test_each_time_of_the_camp_gets_its_share_of_the_tents():
    square = [place.to_globe(x, y)[::-1] for x, y in ((0, 0), (200, 0), (200, 200), (0, 200))]
    rows = camp.tents({"camps": [square]}, _ground(lambda x, y: 30 + x / 100), shapely.box(100, 0, 200, 200))
    assert len(rows) > 150
    assert rows[:, 0].max() <= 100
    np.testing.assert_allclose(rows[:, 2], 30 + rows[:, 0] / 100, atol=0.1)
    mark = {"at": [50, 50, 0], "shape": {"form": "camp", "share": 0.5}, "phases": [{"shape": {"form": "camp", "share": 0.1}}]}
    camp.pitched(mark, rows)
    assert len(mark["shape"]["tents"]) == len(rows) // 2
    assert len(mark["phases"][0]["shape"]["tents"]) == len(rows) // 10
    assert "share" not in mark["shape"]


def test_no_tree_stands_on_a_track_while_people_run_there():
    row = lambda x, start, end: [x, 0, 8, 0, start, end]  # noqa: E731
    rows = np.array([row(0, -500, 400), row(0, 1900, 2000), row(90, -500, 400)], float)
    np.testing.assert_array_equal(trees.outside(rows, [(shapely.box(-10, -10, 10, 10), -350, 640)]), rows[1:])
    entries = {e["id"]: e for e in place.content("landmarks")}
    assert {(a, b) for _, a, b in _track(entries["stadium-1"])} == {(-699, -559), (-559, -499)}
    assert _track(entries["temple-zeus"]) == []


def test_what_ends_in_antiquity_stands_on_the_ground_of_antiquity():
    entries = {e["id"]: e for e in place.content("landmarks")}
    assert ancient(entries["hippodrome"])
    assert not ancient(entries["temple-zeus"])
