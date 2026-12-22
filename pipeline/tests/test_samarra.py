"""What Samarra has that other cities do not: arms of the river that today's map counts as a lake, racecourses between banks of earth, and a
city of sixty years whose houses leave low banks."""

import pytest
import shapely

from atlas.derivations.city import landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.samarra import fabric, river


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SAMARRA):
        yield


def _globe(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def _content_waters():
    geography = place.content("geography")
    # A river of today along the whole square, which the barrage dams.
    return geography, river.waters(geography, shapely.box(-1500, -13000, -1100, 13000))


def test_the_canals_run_in_their_years_and_the_lake_waits_for_the_barrage():
    geography, waters = _content_waters()
    canal = next(c for c in geography["river"]["canals"] if c["name"] == "Great Qatul")
    on = place.line(canal["points"]).interpolate(0.5, normalized=True)
    assert not waters.before(500).contains(on) and waters.before(861).contains(on) and not waters.before(1300).contains(on)
    lake = place.area(geography["river"]["lake"]["area"])
    assert waters.before(1954).intersection(lake).area < 0.7 * lake.area


def test_a_racecourse_is_open_ground_between_two_banks():
    entry = {"name": "Course", "from": 850, "left": 870, "to": 1960, "width": 80, "points": [_globe(*p) for p in ((0, 0), (2000, 0), (2000, 900), (0, 900))]}
    geography, courses = fabric.tracks({"walls": [], "tracks": [entry]})
    [(strip, start, end)] = courses
    assert (start, end) == (850, 870)
    assert strip.contains(shapely.Point(1000, 0)) and not strip.contains(shapely.Point(1000, 450))
    # Two rings of banks while horses run, and lower traces of them afterwards.
    assert [(w["from"], w["to"]) for w in geography["walls"]] == [(850, 870), (870, 1960)] * 2


def test_the_caliphs_houses_leave_a_heap_and_then_a_low_bank_until_the_lot_is_used_again():
    lot = shapely.box(0, 0, 20, 20)
    left = Building(lot, "mudbrick", 4, 840, 892, seed=7)
    again = Building(lot, "mudbrick", 4, 1400, 1500, seed=8)
    found = sorted(fabric.banks([left, again]), key=lambda b: b.start)
    assert found[0].start == 892 and found[1].start == found[0].end and found[1].end == 1400
    assert found[1].height <= fabric.BANK[1] < found[0].height
    assert found[-1].end == place.NOW and not any(b.paved for b in found)


def test_the_content_keeps_its_buildings_on_the_drawn_land_and_out_of_the_water_of_their_time():
    geography, _ = _content_waters()
    waters = river.waters(geography, shapely.Polygon())
    in_water = {"barrage", "regulator", "power-station"}
    for entry in place.content("landmarks"):
        if "at" not in entry or entry["id"] in in_water:
            continue
        at = shapely.Point(place.spot(entry["at"]))
        assert max(abs(at.x), abs(at.y)) < place.HALF, entry["id"]
        start = place.year(entry["phases"][0][0])
        assert start > 1950 or not waters.before(start).contains(at), entry["id"]


def test_a_mound_counts_its_pavilion_and_a_palace_its_highest_dome():
    assert landmarks.top({"kind": "viewmound", "diameter": 130, "height": 21.6, "top": 32, "pavilion": 20}) == pytest.approx(28.6)
    assert landmarks.top({"kind": "samarran", "width": 100, "depth": 100, "height": 7, "blocks": [[0, 0, 40, 40, 11]], "domes": [[0, 0, 12, 20]]}) == 20
