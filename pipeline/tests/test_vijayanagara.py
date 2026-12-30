"""What Vijayanagara has that other cities do not: a city that empties in one year, whose houses stand empty and fall one by
one, stepped tanks dug into the ground with a lid of grass while they are buried, and a valley under a reservoir."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city.shores import Waters
from atlas.derivations.vijayanagara import fabric, land, water


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.VIJAYANAGARA):
        yield


def _level(z: float) -> ground.Ground:
    return ground.Ground(np.full((520, 520), z), np.full((ground.INNER_CELLS, ground.INNER_CELLS), z), place.here().fine)


def _tank(phases: list) -> dict:
    lon, lat = place.to_globe(3200.0, 1900.0)
    return {"id": "tank", "name": "Tank", "at": [float(lat), float(lon)], "turn": 0, "rank": 3, "evidence": "excavated", "built": "15th century", "text": "A tank.", "wiki": "Hampi",
            "shape": {"kind": "kalyani", "width": 60, "depth": 60, "deep": 7, "rim": 8}, "phases": phases}


def test_the_city_stands_empty_after_1565_and_falls_house_by_house():
    lots = [shapely.box(x, 0, x + 12, 12) for x in range(0, 4000, 20)]
    houses = [Building(lot, "mudbrick", 4, 1500, 1566, seed=i) for i, lot in enumerate(lots)]
    houses.append(Building(lots[0], "mudbrick", 4, 1640, 1900, seed=900))
    heaps = fabric.fallen(houses, "city")
    ends = np.array([b.end for b in houses[:-1]])
    # Two years after the sack most houses still stand, as Federici saw, and half a century later none does.
    assert (ends > 1567).mean() > 0.9 and ends.max() < 1565 + 50 and len(set(ends.tolist())) > 20
    assert len(heaps) == len(lots) and all(h.kind == "ruin" and not h.paved for h in heaps)
    # A later house takes the place of the heap on its lot.
    assert heaps[0].end <= 1640


def test_a_tank_is_dug_into_the_ground_and_grass_covers_it_while_it_is_buried():
    entries = [_tank([[1420, 1565, "whole"], [1984, "now", "whole"]])]
    before = _level(480.0)
    marks, *_ = landmarks.landmarks(entries, [], before)
    after = water.dug(before, entries, marks)
    assert after.at(3200, 1900)[0] == pytest.approx(480 - 7 - water.DEEPER, abs=0.1)
    # The ground beside the tank keeps its height.
    assert after.at(3200 + 30 + 9, 1900)[0] == pytest.approx(480, abs=0.3)
    lids = water.lids(entries, marks)
    assert [(lid["from"], lid["to"]) for lid in lids] == [(place.here().first, 1420), (1565, 1984)]
    assert all(lid["points"][0][3] > 480 for lid in lids)


def test_the_valley_under_the_reservoir_falls_from_its_shores_to_the_old_river():
    reservoir = shapely.box(-9000, -9000, -5000, -5000)
    lon, lat = place.to_globe(-5000.0, -7000.0)
    geography = {"river": {"osm": ["w1"], "width": 200, "dam": [float(lat), float(lon)]}}
    before = water.valley(_level(490.0), geography, {"w1": [shapely.LineString([(-9500, -7000), (-4500, -7000)])]}, reservoir)
    middle, half, shore = (float(before.at(-7000, y)[0]) for y in (-7000, -6000, -5030))
    assert middle < 462 < half < shore <= 490.5
    # The river falls towards the dam, and the ground outside the lake stays as it is.
    assert before.at(-8500, -7000)[0] > before.at(-5500, -7000)[0]
    assert before.at(0, 0)[0] == pytest.approx(490)


def test_only_open_level_ground_is_farmland():
    def grid(half: float, cells: int, middle: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
        x, _ = ground.centres(half, cells, middle)
        return 480 + np.where(x > 4000, (x - 4000) * 0.3, 0)

    hills = ground.Ground(grid(place.HALF, 520), grid(place.INNER, 512, place.here().fine), place.here().fine)
    lake = shapely.box(-6000, -2000, -2000, 2000)
    town = [Building(shapely.box(x, y, x + 14, y + 14), "painted", 4, 1990, place.NOW) for x in range(0, 1000, 25) for y in range(0, 1000, 25)]
    found = shapely.union_all(land.fields(hills, lake, [], town, [], shapely.box(-9500, 3000, -8000, 4000)))
    assert found.contains(shapely.Point(-9000, 0))
    assert not any(found.contains(shapely.Point(*at)) for at in ((-4000, 0), (500, 500), (8000, 0), (-8700, 3500)))


def test_nobody_lives_in_the_bazaar_after_it_was_cleared():
    geography, entries = place.content("geography"), place.content("landmarks")
    dry = Dry(Waters(shapely.Polygon(), []))
    found = fabric.families(geography, entries, [], dry)
    bazaar = [b for b in found if b.end <= geography["bazaar"]["last"]]
    assert len(bazaar) > 60 and max(b.end for b in found) == geography["gaddi"]["cleared"]
    assert not any(a.shape.intersects(b.shape) for i, a in enumerate(bazaar) for b in bazaar[:i])
