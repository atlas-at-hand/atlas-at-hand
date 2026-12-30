"""York: the rivers and the King's Fishpool in each age, the barracks inside the fortress, and the years and looks of
today's houses."""

import numpy as np
import pytest
import shapely

from atlas.derivations import york
from atlas.derivations.city import place
from atlas.derivations.london.modern import House
from atlas.derivations.york import fabric, legion, modern, waters
from atlas.importers import voa_build_period
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.YORK):
        yield


def globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def area(x0, y0, x1, y1):
    return [latlon(x0, y0), latlon(x1, y0), latlon(x1, y1), latlon(x0, y1)]


RIVER = shapely.box(-20, -13_000, 20, 13_000)


def test_the_fishpool_is_water_from_the_dam_until_it_silted_up_and_the_moat_is_no_part_of_it():
    geography = {"banks": [], "fills": [{"from": 1069, "year": 1740, "area": area(100, 0, 400, 300)}, {"from": 1069, "year": 1740, "flat": False, "area": area(600, 0, 700, 100)}]}
    found = waters.waters(geography, RIVER, RIVER, [])
    middle = shapely.Point(250, 150)
    assert [found.before(year).contains(middle) for year in (1000, 1068, 1069, 1500, 1740, 1741, place.NOW)] == [False, False, True, True, True, False, False]
    assert waters.pool(geography).contains(middle) and not waters.pool(geography).contains(shapely.Point(650, 50))
    assert found.before(place.NOW) is RIVER


def test_the_rivers_were_wider_earlier_but_only_in_their_own_area():
    here = area(-200, -500, 200, 500)
    found = waters.waters({"fills": [], "banks": [{"until": 350, "by": 16, "area": here}, {"until": 1250, "by": 7, "area": here}]}, RIVER, RIVER, [])
    assert [found.before(year).contains(shapely.Point(30, 0)) for year in (100, 900, 1300)] == [True, False, False]
    assert [found.before(year).contains(shapely.Point(25, 0)) for year in (100, 900, 1300)] == [True, True, False]
    assert not found.before(100).contains(shapely.Point(30, 3000))


def test_a_cut_dug_later_is_dry_before_and_does_not_widen():
    cut = shapely.box(300, 0, 314, 400)
    found = waters.waters({"fills": [], "banks": []}, shapely.union_all([RIVER, cut]), shapely.union_all([RIVER, cut]), [(1845, cut)])
    assert not found.before(1800).contains(shapely.Point(307, 200)) and found.before(1850).contains(shapely.Point(307, 200))


def test_the_barracks_lie_inside_the_fortress_and_leave_its_streets_and_headquarters_free():
    entry = place.content("geography")["fortress"]
    found = legion.barracks(entry)
    x, y = place.spot(entry["corner"])
    a = np.radians(entry["bearing"])
    along, across = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    corners = np.concatenate([np.array(b.shape.exterior.coords) for b in found]) - [x, y]
    u, v = corners @ along, corners @ across
    assert u.min() > 10 and v.min() > 10 and u.max() < entry["length"] - 10 and v.max() < entry["width"] - 10
    ground = shapely.union_all([b.shape for b in found if b.start <= 200 < b.end])
    headquarters = np.array([x, y]) + along * 250 + across * entry["width"] / 2
    assert ground.distance(shapely.Point(headquarters)) > 35
    # Timber first, then stone, and nothing after the army left.
    assert {b.kind for b in found if b.start < 80} == {"house"} and {b.kind for b in found if b.start > 100} == {"insula"}
    assert max(b.end for b in found) < 450


def test_the_houses_of_an_area_share_out_its_ages_the_oldest_where_the_town_came_first():
    homes = np.zeros(len(voa_build_period.PERIODS))
    homes[0], homes[-1] = 30, 10
    count = 40
    order = np.arange(count, dtype=float)
    years = modern.shared_out(homes, np.ones(count), order, np.full(count, 0.5), np.full(count, 1870))
    first = voa_build_period.PERIODS[-1][0]
    assert (years[:30] == 1870).all() and (years[30:] >= first).all()


def test_todays_houses_look_like_their_age():
    def house(year, width=8, height=7.0, use="house"):
        return House("w1", {"building": use}, shapely.box(0, 0, width, 9), 0.0, 0.0, year, height, False)

    rng = np.random.default_rng(1)
    assert [modern.look(house(year), rng)[0] for year in (1600, 1750, 1880)] == ["timbered", "georgian", "victorian"]
    assert modern.look(house(1930), rng)[0] in ("semi", "council")
    assert modern.look(house(1990, width=60, use="warehouse"), rng)[0] == "hall"
    assert all(1480 <= modern.by_zone("northeast", rng) < 2020 for _ in range(100))


def test_houses_along_the_streets_are_of_wattle_then_oak_then_brick():
    shape, rng = shapely.box(0, 0, 6, 11), np.random.default_rng(1)
    looks = [fabric._house(shape, year, year + 50, True, False, rng).kind for year in (950, 1400, 1750, 1850)]
    assert looks == ["hut", "timbered", "georgian", "victorian"]


def test_a_railway_bridge_takes_its_line_from_the_map():
    line = Feature("w1", {"railway": "rail"}, globe(shapely.LineString([(-50, 0), (50, 0)])))
    entry = {"name": "Scarborough Bridge", "from": 1845, "osm": ["w1"], "width": 11, "span": 23, "surface": "stone"}
    found = york.rail_bridges({"rail_bridges": [entry]}, [line])
    assert found[0]["to"] == place.NOW and abs(found[0]["shape"].length - 100) < 1
    with pytest.raises(ValueError, match="w2"):
        york.rail_bridges({"rail_bridges": [{**entry, "osm": ["w2"]}]}, [line])


def test_the_minster_grows_and_burns_in_the_years_of_its_history():
    minster = next(e for e in place.content("landmarks") if e["id"] == "minster")
    burned = {phase[0]: phase[3]["burned"] for phase in minster["phases"] if len(phase) > 3 and "burned" in phase[3]}
    assert burned == {1829: "choir", 1840: "nave", 1984: "transept"}
    ends = [phase[1] for phase in minster["phases"]]
    assert [phase[0] for phase in minster["phases"]][1:] == ends[:-1]
