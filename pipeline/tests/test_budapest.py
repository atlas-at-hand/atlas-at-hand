"""Budapest: the boulevards that close the rings, the bridges that came back after the war, the Danube before its quays,
and how today's houses look."""

import numpy as np
import pytest
import shapely

from atlas.derivations import budapest
from atlas.derivations.budapest import bridges, modern, waters
from atlas.derivations.city import place
from atlas.derivations.city.today import Outline
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.BUDAPEST):
        yield


def globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def street(name, coords, **tags):
    return Feature(f"w{abs(hash(name)) % 10_000}", {"highway": "primary", "name": name, **tags}, globe(shapely.LineString(coords)))


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


# A river along x = 0 and two boulevards that meet it at both ends, with a gap of 40 m that a `close` line fills.
RIVER = shapely.box(-150, -3000, 0, 3000)
EAST = [(0, -1000), (1000, -1000), (1000, 1000)]
NORTH = [(1000, 1040), (0, 1040)]


def test_boulevards_and_the_river_close_a_ring():
    geography = {"rings": {"inner": {"names": ["East", "North"], "at": latlon(500, 0)}}}
    zone = budapest.rings(geography, [street("East", EAST), street("North", NORTH)], RIVER)["inner"]
    assert zone.contains(shapely.Point(500, 0)) and not zone.contains(shapely.Point(1500, 0))
    assert 1.8e6 < zone.area < 2.4e6


def test_a_close_line_fills_a_gap_between_two_streets():
    gap = [(1000, 1000), (1000, 1200)]
    north = [(1000, 1200), (0, 1200)]
    entry = {"names": ["East", "North"], "at": latlon(500, 0)}
    with pytest.raises(ValueError, match="enclose nothing"):
        budapest.rings({"rings": {"inner": {**entry}}}, [street("East", EAST), street("North", north)], RIVER)
    entry["close"] = [[latlon(*p) for p in gap]]
    zone = budapest.rings({"rings": {"inner": entry}}, [street("East", EAST), street("North", north)], RIVER)["inner"]
    assert zone.contains(shapely.Point(500, 1100))


def test_a_missing_boulevard_is_named():
    with pytest.raises(ValueError, match="Nowhere"):
        budapest.rings({"rings": {"inner": {"names": ["East", "Nowhere"], "at": latlon(500, 0)}}}, [street("East", EAST)], RIVER)


def test_a_bridge_blown_up_in_the_war_stands_twice():
    assert bridges.spans([[1876, 1944], [1948, "now"]]) == [(1876, 1944), (1948, place.NOW)]
    assert bridges.spans(1896) == [(1896, place.NOW)]


def test_todays_bridges_take_their_years_by_name_and_leave_out_the_drawn_ones():
    river = shapely.box(-200, -3000, 200, 3000)
    crossing = [(-400, 0), (400, 0)]
    features = [
        street("Margit híd", crossing, bridge="yes"),
        Feature("w2", {"railway": "rail", "bridge": "yes"}, globe(shapely.LineString([(-400, 500), (400, 500)]))),
        street("Széchenyi lánchíd", [(-400, -500), (400, -500)], bridge="yes"),
        street("Margit körút", [(-400, 900), (-300, 900)], bridge="yes"),
    ]
    found = bridges.todays({"bridge_years": {"Margit híd": [[1876, 1944], [1948, "now"]]}}, features, river)
    assert sorted((b["name"], b["from"], b["to"]) for b in found) == [("Margit híd", 1876, 1944), ("Margit híd", 1948, place.NOW),
                                                                       ("w2", bridges.RAIL_FROM, place.NOW)]
    assert {b["width"] for b in found if b["name"] == "w2"} == {12}


def test_the_danube_is_wider_before_its_quays():
    whole = shapely.box(-150, -3000, 150, 3000)
    quays = [[latlon(-1000, -1000), latlon(1000, -1000), latlon(1000, 1000), latlon(-1000, 1000)]]
    geography = {"rivers": {"channels": {}, "ponds": {}, "ages": [{"until": 1850}, {"until": 1900}, {"until": "now"}],
                            "banks": [{"area": quays[0], "by": 30, "until": 1880}]}}
    ages = dict(waters.waters(geography, whole, []).ages)
    assert ages[1850].area == pytest.approx(whole.area + 2 * 30 * 2000, rel=0.02)
    assert ages[1900].area == pytest.approx(whole.area) and ages[place.NOW].area == pytest.approx(whole.area)


def outline(use="apartments", area=600.0, **tags):
    side = area**0.5
    return Outline("w1", {"building": use, **tags}, shapely.box(0, 0, side, side), shapely.Point(side / 2, side / 2))


@pytest.mark.parametrize(("year", "use", "levels", "zone", "kind"), [
    (1820, "apartments", 2, "belvaros", "biedermeier"), (1896, "apartments", 4, "nagykorut", "gruenderzeit"),
    (1930, "apartments", 5, "hungaria", "gemeindebau"), (1953, "apartments", 5, None, "stalinka"),
    (1975, "apartments", 10, None, "panel"), (1930, "house", 1, None, "villa"), (2020, "office", 30, None, "glass"),
    (1900, "church", None, "belvaros", "church")])
def test_todays_houses_look_their_age(year, use, levels, zone, kind):
    assert modern.looks(outline(use), year, 12.0, levels, zone, np.random.default_rng(0))[0] == kind


def test_tagged_height_wins():
    assert modern.looks(outline(height="31"), 1900, 12.0, None, None, np.random.default_rng(0))[1] == 31
