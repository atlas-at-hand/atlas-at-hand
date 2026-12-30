"""Where people probably went before the roads that have a source."""

import json

import numpy as np
import pytest
import shapely
from pydantic import ValidationError

from atlas.derivations import old_ways
from atlas.derivations.old_ways import LATER, YEARS, Settlement, Settlers, gaps, joins
from atlas.derivations.road_files import NEAR, cut_again, packed
from atlas.derivations.road_use import STILL

def test_a_town_joins_once_its_land_is_settled():
    places = np.array([[10.0, 50.0], [20.0, 50.0], [30.0, 50.0], [10.0, 50.0]])

    def land(year):
        # Much from the start, much from year 0 on, never anything, and as the second.
        return np.array([5.0, 5.0 if year >= 0 else 0.0, 0.0, 5.0 if year >= 0 else 0.0])

    years = joins(places, np.array([0, 0, 0, 1.0]), land)
    assert YEARS[0] <= years[0] <= YEARS[1]
    assert YEARS[YEARS.index(0) - 1] < years[1] <= 0
    assert np.isinf(years[2])
    # A small town joins later than a large one.
    assert years[3] == years[1] + LATER


def test_thinly_settled_land_counts_by_what_it_held_in_1800():
    held = lambda year: np.array([1.0 if year >= 1000 else 0.05])
    assert 900 < joins(np.array([[10.0, 50.0]]), np.zeros(1), held)[0] <= 1000


def test_an_estimated_way_gives_way_to_a_known_road():
    assert gaps(500.4, 1820, None) == [(500, 1819)]
    assert gaps(np.inf, 1820, None) == []
    # A Roman road from 100 to 700, and one that people still use.
    assert gaps(-500, 1820, (100, 700)) == [(-500, 99), (701, 1819)]
    assert gaps(-500, 1820, (100, STILL)) == [(-500, 99)]
    assert gaps(90, 1820, (100, STILL)) == []


WEST = {"name": "West", "from": 1607, "fields_km2": 3, "border": [[-100, 30], [-80, 30], [-80, 50], [-100, 50]], "note": "", "sources": []}


def fields(year):
    """Fields that grow from 1800 on at 90 degrees west, and that were always there at 85 west and 10 east."""
    land = np.zeros((2160, 4320))
    land[:, 1070:1090] = np.clip((year - 1800) / 10, 0, 10)
    land[:, 1130:1150] = land[:, 2270:2290] = 5
    return land


def way(lon, lat=40.0):
    return shapely.LineString([(lon - 0.1, lat), (lon, lat), (lon + 0.1, lat)])


def test_a_way_waits_for_the_farms_of_the_settlers():
    farms = Settlement([Settlers.model_validate(WEST)], fields)
    # The land around it holds 3 square kilometres of fields in 1830.
    assert [(a, b) for a, b, _ in farms.cut(way(-90), 1000, 1920)] == [(1830, 1920)]
    # A way that began later keeps its year, and one whose road came before the settlers is gone.
    assert [(a, b) for a, b, _ in farms.cut(way(-90), 1850, 1920)] == [(1850, 1920)]
    assert farms.cut(way(-90), 1000, 1835) == []
    # Land that never held so many fields has no way, and land that had them before the settlers none before they came.
    assert farms.cut(way(-95), 1000, 1920) == []
    assert farms.cut(way(-85), 1000, 1920)[0][0] == 1607


def test_fields_that_were_lost_are_not_the_settlers():
    def lost(year):
        land = fields(year)
        land[:, 1010:1030] = 5 if year < 1650 else 0 if year < 1850 else 5
        return land

    assert Settlement([Settlers.model_validate(WEST)], lost).cut(way(-95), 1000, 1920)[0][0] > 1840


def test_a_way_elsewhere_keeps_its_years():
    farms = Settlement([Settlers.model_validate(WEST)], fields)
    line = way(20)
    assert farms.cut(line, -2000, 1900) == [(-2000, 1900, line)]


def test_the_files_of_a_release_lose_the_time_before_the_settlers(tmp_path):
    farms = Settlement([Settlers.model_validate(WEST)], fields)
    folder = tmp_path / "old-ways"
    (folder / "near").mkdir(parents=True)
    rows = {"west": [[4, 1000, 1920, packed(way(lon).coords, NEAR), "way"] for lon in (-90, -95)], "east": [[4, 1000, 1920, packed(way(20).coords, NEAR), "way"]]}
    for name, near in rows.items():
        (folder / "near" / f"{name}.json").write_text(json.dumps(near))
    boxes = [{"box": [-96, 39, -89, 41], "path": "old-ways/near/west.json"}, {"box": [19, 39, 21, 41], "path": "old-ways/near/east.json"}]
    (folder / "index.json").write_text(json.dumps({"boxes": boxes}))
    (folder / "far.json").write_text(json.dumps([[], []]))

    def cut(row, line):
        return farms.cut(line, row[1], row[2])

    assert cut_again(folder, farms.areas, cut) == 1
    assert [row[1:3] for row in json.loads((folder / "near" / "west.json").read_text())] == [[1830, 1920]]
    assert json.loads((folder / "near" / "east.json").read_text()) == rows["east"]
    assert cut_again(folder, farms.areas, cut) == 0


def test_the_areas_hold_the_settlers_towns_and_not_the_old_ones():
    america, brazil, argentina, australia = (one.area for one in old_ways.settlers())
    assert brazil.intersection(argentina).area == pytest.approx(0, abs=0.1)
    south = shapely.union(brazil, argentina)
    assert all(america.contains(shapely.Point(at)) for at in [(-89.6, 39.8), (-106.4, 31.9), (-123, 49.2), (-80.2, 25.8), (-52.7, 47.6)])
    assert not any(america.contains(shapely.Point(at)) for at in [(-106.1, 28.6), (-100.3, 25.7), (-82.4, 23.1)])  # Chihuahua, Monterrey, Havana
    assert all(south.contains(shapely.Point(at)) for at in [(-58.4, -34.6), (-46.6, -23.5), (-38.5, -12.9), (-57.4, -25.3), (-68.3, -54.8)])
    # Cusco, La Paz, Salta, Mendoza, Santiago, Bogotá
    assert not any(south.contains(shapely.Point(at)) for at in [(-72, -13.5), (-68.1, -16.5), (-65.4, -24.8), (-68.8, -32.9), (-70.6, -33.4), (-74.1, 4.6)])
    assert all(australia.contains(shapely.Point(at)) for at in [(151.2, -33.9), (115.9, -32), (130.8, -12.5), (142.2, -10.6), (174.8, -36.9)])
    assert not any(australia.contains(shapely.Point(at)) for at in [(147.2, -9.4), (166.4, -22.3), (124, -9.0)])  # Port Moresby, Nouméa, Timor


def test_a_border_needs_three_points_and_no_unknown_field():
    for wrong in ({"border": [[0, 0], [1, 1]]}, {"until": 1900}):
        with pytest.raises(ValidationError):
            Settlers.model_validate(WEST | wrong)
