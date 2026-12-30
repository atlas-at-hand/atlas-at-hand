"""Philadelphia: the Delaware's old bank and islands, the landmarks beside it, the slow growth over Penn's grid, the
towns of the Lenape, the wharves and the ages of homes from the census."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.philadelphia import fabric, waters, wharves
from atlas.derivations.washington.fabric import Reach


@pytest.fixture(autouse=True)
def philadelphia():
    with place.visit(place.PHILADELPHIA):
        yield


def ages():
    """The water of each age around a made-up Delaware, with only what the geography draws by hand."""
    geography = place.content("geography")
    delaware = place.area([[39.9720, -75.1240], [39.9720, -75.1000], [39.9000, -75.1200], [39.9000, -75.1380], [39.9400, -75.1400], [39.9540, -75.1385]])
    return waters.waters([], {**geography, "dug": [d for d in geography["dug"] if "osm" not in d]}, delaware, [])


def wet(found, year: int, point) -> bool:
    return found.before(year).contains(shapely.Point(place.spot(point)))


def test_dock_creek_runs_into_the_town_until_it_is_covered():
    found, at_second_street = ages(), [39.9477, -75.1459]
    assert wet(found, 1700, at_second_street)
    assert not wet(found, 1800, at_second_street)


def test_the_delaware_narrows_as_the_city_builds_into_it():
    found = ages()
    areas = [found.before(year).area for year in (1700, 1768, 1800, 1840)]
    assert areas == sorted(areas, reverse=True) and areas[0] > areas[-1] + 100_000


def test_the_islands_lie_in_the_river_until_they_are_dredged_away():
    found, windmill_island = ages(), [39.9450, -75.1350]
    assert not wet(found, 1800, windmill_island)
    assert wet(found, 1970, windmill_island)


def test_the_houses_fill_penns_grid_from_the_delaware():
    geography = place.content("geography")
    reach = Reach(geography["growth"], geography["ribbons"])
    # Market Street at Second, Fifth, Eighth, Broad and Twentieth Streets.
    spots = [[39.9500, -75.1437], [39.9506, -75.1488], [39.9512, -75.1536], [39.9525, -75.1637], [39.9537, -75.1732]]
    years = reach.years(np.array([place.spot(s) for s in spots]))[0]
    assert list(years) == sorted(years)
    assert years[0] < 1700 and years[1] < 1770 and 1820 < years[3] < 1850 and years[4] > 1840


def test_the_lenape_live_here_when_the_story_begins():
    towns = [v for v in place.content("geography")["villages"] if v["kind" if "kind" in v else "name"] == "native"]
    assert {"Shackamaxon", "Passyunk", "Kingsessing", "Nittabakonck"} <= {v["name"] for v in towns}
    for town in towns:
        assert town["levels"][0][0] == place.PHILADELPHIA.first and town["levels"][0][1] > 0
        assert town["levels"][-1][1] == 0
    assert fabric.villages(place.content("geography"), shapely.Polygon())


def test_the_wharves_run_out_into_the_river():
    found = ages()
    lines, _ = wharves.wharves(place.content("geography")["wharves"], found, 0.4)
    assert len(lines) > 100
    wood = [w for w in lines if w["from"] <= 1790 <= w["to"]]
    assert wood
    assert np.mean([found.before(1790).intersects(shapely.LineString([p[:2] for p in w["points"]])) for w in wood]) > 0.8


def test_no_landmark_stands_in_the_water_while_it_stands():
    found = ages()
    for entry in place.content("landmarks"):
        if "at" not in entry or entry["shape"]["kind"] in ("ship", "hanging"):
            continue
        for start, end, *_ in entry["phases"]:
            begins = -100_000
            for until, water in found.ages:
                if place.year(start) < until and place.year(end) > begins:
                    assert not water.contains(shapely.Point(place.spot(entry["at"]))), f"{entry['id']} stands in the water before {until}"
                begins = until
