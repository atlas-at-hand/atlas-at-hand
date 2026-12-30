"""Changes to London without its sources: what is read back from an older London, and what is put in its place."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import buildings, ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.london import amend, off, paved
from atlas.derivations.paris.fabric import villages


@pytest.fixture(autouse=True)
def _in_london():
    with place.visit(place.LONDON):
        yield


def test_houses_and_trees_come_back_from_their_tiles(tmp_path):
    flat = ground.Ground(np.zeros((ground.CELLS, ground.CELLS)), np.zeros((ground.INNER_CELLS, ground.INNER_CELLS)))
    court = shapely.box(100, 100, 130, 120).difference(shapely.box(110, 105, 120, 115))
    houses = [Building(court, "brick", 9.5, 1600, 1800, rise=2.5, seed=7), Building(shapely.box(-900, 40, -890, 52), "timbered", 6, 1400, place.NOW, seed=9)]
    planted = np.array([[150.0, 150, 12, 0, 1500, 1700]])
    tiles = buildings.write(tmp_path, houses, planted, flat)
    found, trees = buildings.read(tmp_path, tiles)
    found.sort(key=lambda b: b.start)
    assert [(b.kind, b.height, b.start, b.end, b.seed) for b in found] == [("timbered", 6, 1400, place.NOW, 9), ("brick", 9.5, 1600, 1800, 7)]
    assert found[1].shape.symmetric_difference(court).area < 1
    assert trees == pytest.approx(planted)


def test_heights_come_back_to_the_steps_of_the_city(tmp_path):
    whole, inner = (np.linspace(0, 40, n * n).reshape(n, n) for n in (ground.CELLS, ground.INNER_CELLS))
    ground.write_heights(tmp_path / "ground.webp", whole)
    ground.write_heights(tmp_path / "inner.webp", inner)
    back = ground.read_heights(tmp_path)
    assert np.abs(back.all - whole).max() <= place.here().step
    assert np.abs(back.inner - inner).max() <= place.here().step


def test_only_landmarks_that_changed_clear_their_ground():
    old = [{"id": "a", "at": [1, 2, 5.0], "name": "A"}, {"id": "b", "at": [3, 4, 5.0], "name": "B"}]
    marks = [{"id": "a", "at": [1, 2, 5.4], "name": "A"}, {"id": "b", "at": [3, 9, 5.4], "name": "B"}, {"id": "c", "at": [0, 0, 1.0], "name": "C"}]
    land = [(shapely.box(i, 0, i + 1, 1), 0, 10) for i in range(4)]
    entries = [{"phases": [1]}, {"phases": [1, 2]}, {"phases": [1]}]
    out, taken, ids = amend.changed(entries, marks, old, land)
    assert ids == ["b", "c"] and taken == land[1:]
    assert out[0]["at"][2] == 5.0


def test_trees_go_from_new_ground_only_in_its_years():
    planted = np.array([[0.5, 0.5, 9, 0, 1500, 1700], [0.5, 0.5, 9, 0, 1800, 1900], [5, 5, 9, 0, 1500, 1700]])
    assert amend.without(planted, [(shapely.box(0, 0, 1, 1), 1600, 1750)]).tolist() == planted[1:].tolist()


def test_hand_drawn_streets_take_the_place_of_the_older_ones():
    lane, high, king, road = ({"from": 1200, "to": 1960, "points": [[i, 0], [i, 99]]} for i in range(4))
    new = {"from": 1100, "to": 1700, "points": [[9, 0], [9, 99]]}
    gone = {"from": 1000, "to": 1500, "points": [[8, 0], [8, 99]]}
    assert amend.streets([lane, high, gone, king, road], [high, new, king], []) == [lane, high, new, king, road]
    with pytest.raises(ValueError, match="cannot be told"):
        amend.streets([lane, road], [new], [])


def test_streets_wait_until_a_garden_is_gone():
    lat, lon = zip(*[(b, a) for a, b in (place.to_globe(x, y) for x, y in ((30, -10), (60, -10), (60, 10), (30, 10)))], strict=True)
    garden = {"name": "Garden", "from": 1500, "to": 1800, "paved": False, "area": [list(p) for p in zip(lat, lon, strict=True)]}
    way = {"from": 1200, "to": 1960, "points": [[0, 0], [100, 0]]}
    years = [(w["from"], w["to"], round(w["points"][0][0]), round(w["points"][-1][0])) for w in off([way], [garden])]
    assert sorted(years) == [(1200, 1500, 30, 60), (1200, 1960, 0, 30), (1200, 1960, 60, 100), (1800, 1960, 30, 60)]
    assert off([way], [garden | {"paved": True}]) == [way]
    assert paved([garden, {"name": "Yard"}]) == [{"name": "Yard"}]


def test_a_village_along_a_street_leaves_the_street_free():
    hoxton = next(v for v in place.content("geography")["villages"] if v["name"] == "Hoxton")
    houses = villages([hoxton], np.array([[0.0, 0.0]]), shapely.Polygon())
    street = place.line(hoxton["along"])
    assert len([h for h in houses if h.start <= 1605 < h.end]) > 20
    assert all(5 < h.shape.distance(street) < 28 for h in houses)
