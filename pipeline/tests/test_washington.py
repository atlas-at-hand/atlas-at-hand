"""Washington: the canal and the flats of each age, the landmarks beside them, the forts, the villages and the town's edge."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.washington import fabric, forts, waters


@pytest.fixture(autouse=True)
def washington():
    with place.visit(place.WASHINGTON):
        yield


def ages():
    """The water of each age without OpenStreetMap's: only what the geography draws by hand."""
    geography = place.content("geography")
    return waters.waters([], {**geography, "dug": [d for d in geography["dug"] if "osm" not in d]}, shapely.Polygon(), [])


def wet(found, year: int, point) -> bool:
    return found.before(year).contains(shapely.Point(place.spot(point)))


def test_the_canal_runs_along_the_mall_until_shepherd_fills_it():
    found = ages()
    on_constitution_avenue = [38.8922, -77.0250]
    assert not wet(found, 1800, on_constitution_avenue)
    assert wet(found, 1850, on_constitution_avenue)
    assert not wet(found, 1880, on_constitution_avenue)


def test_the_river_reaches_the_lincoln_memorials_ground_until_it_is_filled():
    found = ages()
    lincoln = [38.8893, -77.0502]
    assert wet(found, 1800, lincoln)
    assert not wet(found, 1900, lincoln)


def test_no_landmark_stands_in_the_water_while_it_stands():
    found = ages()
    for entry in place.content("landmarks"):
        if "at" not in entry:
            continue
        for start, end, *_ in entry["phases"]:
            begins = -100_000
            for until, water in found.ages:
                if place.year(start) < until and place.year(end) > begins:
                    assert not water.contains(shapely.Point(place.spot(entry["at"]))), f"{entry['id']} stands in the water before {until}"
                begins = until


def test_each_fort_is_a_closed_bank_of_the_civil_war():
    entries = place.content("geography")["forts"]
    found = forts.walls(entries)
    assert len(found) == len(entries) > 20
    for wall in found:
        line = wall["lines"][0]
        assert line.is_closed and wall["surface"] == "bank"
        assert 1861 <= wall["from"] < wall["to"] <= 1866
        assert 150 < line.length < 1500


def test_the_nacotchtank_live_on_the_branch_when_the_story_begins():
    villages = {v["name"]: v for v in place.content("geography")["villages"]}
    first, share = villages["Nacotchtank"]["levels"][0]
    assert first == place.WASHINGTON.first and share > 0
    assert villages["Nacotchtank"]["levels"][-1][1] == 0


def test_the_town_reaches_its_middle_first_and_its_edge_last_and_the_roads_out_before_the_fields():
    reach = fabric.Reach(place.content("geography")["growth"], place.content("geography")["ribbons"])
    # Around the President's House, inside the city of 1820 and 1840, and in the fields north of the boundary.
    angles = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    middle = np.array(place.spot([38.8990, -77.0300]))
    rings = [reach.years(middle + radius * np.column_stack([np.cos(angles), np.sin(angles)]))[0] for radius in (150, 600, 1100)]
    assert np.nanmean(rings[0]) < np.nanmean(rings[1]) < np.nanmean(rings[2])
    seventh_street, fields = place.spot([38.9465, -77.0267]), place.spot([38.9465, -77.0400])
    years, roadside = reach.years(np.array([seventh_street, fields]))
    assert 1835 < years[0] < 1885 and roadside[0]
    assert np.isnan(years[1])
