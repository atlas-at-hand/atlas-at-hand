"""What Ur has that other cities do not: harbours and lakes that come and go with a river that left, a village of reeds, a city
that was sacked and emptied twice, and a temple tower on a rectangle."""

from dataclasses import replace

import numpy as np
import pytest
import shapely

from atlas.derivations import ur
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.ur import fabric, modern, river


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.UR):
        yield


def _globe(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def _ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [_globe(x0, y0), _globe(x1, y0), _globe(x1, y1), _globe(x0, y1)]


def _waters() -> Waters:
    geography = {"river": {
        "old": {"until": -300, "points": [[*_globe(0, 9000), 150], [*_globe(0, -9000), 150]]}, "ponds_from": 1955, "dug": [],
        "canals": [{"name": "Canal", "from": -2110, "to": -1737, "width": 30, "points": [_globe(2000, 5000), _globe(2000, -5000)]},
                   {"name": "Drain", "from": 1992, "to": place.NOW, "width": 60, "points": [_globe(-4000, 5000), _globe(-4000, -5000)]}],
        "lakes": [{"name": "Flood", "from": -4035, "to": -3985, "area": _ring(4000, 0, 6000, 2000), "but": _ring(4800, 800, 5200, 1200)}],
        "harbours": [{"name": "Harbour", "years": [[-2110, -1737], [-1390, -300]], "area": _ring(400, 0, 500, 100)}],
    }}
    today = shapely.box(8000, -13000, 8200, 13000)
    return river.waters(geography, today, today)


def test_the_river_the_harbours_and_the_lakes_come_and_go():
    waters = _waters()
    old, new, harbour, canal = shapely.Point(0, 100), shapely.Point(8100, 0), shapely.Point(450, 50), shapely.Point(2000, 0)
    assert waters.before(-560).contains(old) and not waters.before(-560).contains(new)
    assert waters.before(100).contains(new) and not waters.before(100).contains(old)
    assert [waters.before(y).contains(harbour) for y in (-2500, -2000, -1600, -560, 100)] == [False, True, False, True, False]
    assert [waters.before(y).contains(canal) for y in (-2500, -2000, -1600)] == [False, True, False]
    flood, dry = shapely.Point(4400, 400), shapely.Point(5000, 1000)
    assert waters.before(-4000).contains(flood) and not waters.before(-4000).contains(dry) and not waters.before(-3900).contains(flood)


def test_a_canal_that_still_runs_belongs_to_todays_water():
    waters, drain = _waters(), shapely.Point(-4000, 0)
    assert waters.today.contains(drain) and not waters.before(1980).contains(drain)


def test_the_harbours_lie_level_and_low():
    def grid(half: float, cells: int) -> np.ndarray:
        x, _ = ground.centres(half, cells)
        return 5 + (x > 450) * 8.0
    heights = ground.Ground(grid(place.HALF, 1300), grid(place.INNER, 1024))
    floors = river.floors({"river": {"harbours": [{"area": _ring(400, 0, 500, 100)}]}}, heights)
    ((shape, z),) = floors
    assert shape.contains(shapely.box(400, 0, 500, 100)) and 5 <= z < 7


def test_the_sacked_and_the_emptied_city_become_heaps():
    lots = [shapely.box(k * 20, 0, k * 20 + 12, 12) for k in range(200)]
    emptied = [Building(lot, "mudbrick", 4, -1900, -1737, seed=k + 1) for k, lot in enumerate(lots)]
    heaps = fabric.heaps(emptied)
    assert len(heaps) > 180 and all(h.start == -1737 and h.end - h.start >= 120 and h.kind == "ruin" and not h.paved for h in heaps)
    # A house that made way for another in quiet years, and a hut of reeds, leave none.
    assert not fabric.heaps([Building(lots[0], "mudbrick", 4, -1900, -1850, seed=1), Building(lots[1], "hut", 3, -4400, -2000, seed=2)])
    rebuilt = Building(lots[3], "mudbrick", 4, -1990, -1850, seed=9)
    sacked = fabric.heaps([Building(lots[3], "mudbrick", 4, -2100, -2002, seed=3), rebuilt])
    assert all(h.end <= -1990 for h in sacked)


def test_feet_of_walls_show_the_age_that_was_dug():
    houses = [Building(shapely.box(0, 0, 14, 14), "mudbrick", 4, start, start + 100, seed=3) for start in (-2090, -1900, -560)]
    entry = {"area": _ring(-50, -50, 50, 50), "from": 1931, "to": place.NOW}
    assert [(f.start, f.height) for f in fabric.feet(houses, [{**entry, "of": [-1960, -1740]}])] == [(1931, fabric.FEET)]
    assert not fabric.feet(houses, [{**entry, "of": [-1700, -1500]}])


def test_the_first_village_stands_in_its_first_year():
    geography = place.content("geography")
    entry = next(t for t in geography["towns"] if t["style"] == "hut")
    dry = Waters(shapely.Polygon(), [])
    huts = fabric.towns({"towns": [entry], "gardens": [], "excavated": []}, dry, shapely.Polygon())
    assert sum(h.start <= place.UR.first for h in huts) > 0.5 * sum(h.start < -4300 for h in huts)
    assert {h.kind for h in huts} <= {"hut", "mudbrick"} and max(h.end for h in huts) < -4000


def test_the_landmarks_that_ur_brought_take_their_land():
    tower = {"kind": "ziggurat", "width": 60, "depth": 40, "height": 25, "tiers": [[60, 40, 11], [36, 26, 17]], "stair": [7, 28, 11]}
    # The stairs stand before the front.
    south, north = landmarks.footprint(tower, "whole", 0, 0, 0, None).bounds[1::2]
    assert south == pytest.approx(-20) and north > 40
    assert "ziggurat" in landmarks.LEVEL and {"ziggurat", "shaftgrave", "reedhall", "reedboat", "shelter"} <= set(landmarks.KINDS)


def test_the_content_keeps_its_buildings_out_of_the_old_river():
    geography, entries = place.content("geography"), place.content("landmarks")
    bed = river.course(geography["river"]["old"]["points"])
    wet = {e["id"] for e in entries if "at" in e and place.year(e["phases"][0][0]) < -300 and bed.contains(shapely.Point(place.spot(e["at"])))}
    assert wet <= {"west-harbour-boat"}


def test_the_oldest_cover_reaches_the_first_village():
    first, step = ur.OLD_YEARS
    assert first < place.UR.first and first + 254 * step >= ur.LATER


def test_no_house_of_nasiriyah_is_older_than_the_town():
    small, large = (Building(shapely.box(0, 0, side, side), "bayed", 7, 1790, place.NOW, seed=9) for side in (12, 40))
    assert 1872 <= modern.founded(small).start < 1915
    assert modern.founded(large).start >= 1960 and modern.founded(replace(small, start=1950)).start == 1950
