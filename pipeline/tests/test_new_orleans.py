"""New Orleans: the canals and shores in each age, the flood of 2005, a town that reaches only high ground before the
drainage, the years and looks of houses by zone, and the plantations along the river."""

from types import SimpleNamespace

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.city.today import Outline
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.new_orleans import fabric, modern, waters


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.NEW_ORLEANS):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def area(x0, y0, x1, y1):
    return [latlon(x0, y0), latlon(x1, y0), latlon(x1, y1), latlon(x0, y1)]


RIVER = shapely.box(-13_000, -1000, 13_000, -400)


def sloping() -> ground.Ground:
    """Ground that falls from 2 metres in the south to 2 metres below the sea in the north."""
    grids = []
    for half, cells in ((place.HALF, 130), (place.INNER, 64)):
        _, y = ground.centres(half, cells)
        grids.append(-y / place.HALF * 4)
    return ground.Ground(*grids)


def test_a_canal_drawn_as_a_line_is_water_only_between_its_years():
    geography = {"fills": [{"name": "Canal", "from": 1794, "year": 1927, "width": 24, "line": [latlon(0, 0), latlon(0, 2000)]},
                           {"name": "Lakefront", "year": 1932, "area": area(-2000, 8000, 2000, 9000)}]}
    found = waters.waters(geography, RIVER, [])
    canal, shore = shapely.Point(0, 1000), shapely.Point(0, 8500)
    assert not found.before(1780).contains(canal) and found.before(1850).contains(canal) and not found.before(1930).contains(canal)
    assert found.before(1900).contains(shore) and not found.before(1940).contains(shore)
    assert not found.before(1850).contains(shapely.Point(20, 1000))
    assert waters.Won(geography).since(canal) == 1927


def test_the_flood_covers_low_ground_in_its_basin_for_its_year_only():
    geography = {"floods": [{"name": "Bowl", "year": 2005, "level": 0.3, "area": area(-6000, -3000, 6000, 6000)}]}
    heights = sloping()
    found = waters.waters({"fills": []}, RIVER, [])
    flood = waters.flood(geography, heights, RIVER)
    flooded = waters.flooded(found, flood)
    low, high, outside = shapely.Point(0, 3000), shapely.Point(0, -2500), shapely.Point(9000, 3000)
    # The map shows an age for the years before its `until`, so the age until 2006 holds the flood of 2005.
    assert flooded.before(2006).contains(low) and not flooded.before(2006).contains(high) and not flooded.before(2006).contains(outside)
    assert not flooded.before(2005).contains(low) and not flooded.before(2007).contains(low) and not flooded.before(1900).contains(low)
    assert flooded.ages[-1][0] == place.NOW
    # Houses do not wait for the flood to go.
    assert Dry(found).since(low) is None


def test_the_town_reaches_only_high_ground_until_the_drainage():
    entries = [{"year": 1800, "above": 0.0, "areas": [area(-3000, -3000, 3000, 3000)]}, {"year": 1915, "areas": [area(-3000, -3000, 3000, 3000)]}]
    reach = fabric.Reach(entries, sloping(), np.random.default_rng(1))
    assert reach.year(shapely.Point(0, -2000)) <= 1800 and 1800 <= reach.year(shapely.Point(0, 2000)) <= 1915
    assert reach.year(shapely.Point(5000, 0)) is None
    assert reach.by(1850).contains(shapely.Point(0, -2000)) and not reach.by(1850).contains(shapely.Point(0, 2000))


def test_todays_houses_take_their_years_from_their_zone():
    rng = np.random.default_rng(1)
    years = [modern._by_zone("quarter", rng) for _ in range(400)]
    assert min(years) >= 1795 and np.mean(np.array(years) < 1850) > 0.5


def test_houses_look_creole_in_the_quarter_and_shotguns_further_out():
    shape = shapely.box(0, 0, 8, 17)
    row = Outline("w1.0", {"building": "house"}, shape, shape.centroid)
    assert modern.looks(row, 1820, 8, None, "quarter", np.random.default_rng(1))[0] == "venetian"
    assert modern.looks(row, 1905, 6, None, None, np.random.default_rng(1))[0] == "painted"
    assert fabric._house(shape, 1740, 1788, "quarter", np.random.default_rng(1)).kind in ("wooden", "timbered")
    assert fabric._house(shape, 1890, place.NOW, "out", np.random.default_rng(1)).kind == "painted"


def test_plantations_line_the_river_on_high_ground_outside_the_town():
    heights = SimpleNamespace(at=lambda x, y: np.array([2.0 if abs(y + 700) < 900 else -1.0]))
    river = shapely.box(-12_000, -900, 12_000, -500)
    reach = SimpleNamespace(by=lambda year: shapely.Polygon())
    found = fabric.plantations(river, heights, shapely.box(-2000, -2000, 2000, 2000), reach, Dry(waters.waters({"fills": []}, river, [])))
    houses = [b for b in found if b.kind == "farm"]
    assert houses and all(abs(b.shape.centroid.x) > 2000 for b in houses)
    assert all(not river.contains(b.shape.centroid) for b in found)
