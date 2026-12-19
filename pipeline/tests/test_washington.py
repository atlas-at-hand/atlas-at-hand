"""Washington: the canal and the flats of each age, the landmarks beside them, the forts and the villages."""

import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.washington import forts, waters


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
