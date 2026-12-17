"""What Bangkok has that no other city has: the river's old loop and the land of its shortcut, canals that get years
by bank, houses on rafts, and rows of houses on posts along the water outside the towns."""

import pytest
import shapely

from atlas.derivations.bangkok import fabric, waters
from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.BANGKOK):
        yield


def _lonlat(points):
    return shapely.LineString([(lon, lat) for lat, lon in points])


def _river() -> list[Feature]:
    """A river running north to south through the middle, as a line and as an area 200 metres wide."""
    lat, lon = place.BANGKOK.lat, place.BANGKOK.lon
    line = _lonlat([[lat + 0.2, lon], [lat - 0.2, lon]])
    return [Feature("w1", {"waterway": "river", "name": waters.RIVER}, line),
            Feature("w2", {"natural": "water", "water": "river"}, line.buffer(0.0009, cap_style="flat"))]


def _spot(lat: float, lon: float) -> shapely.Point:
    return shapely.Point(place.spot([lat, lon]))


def test_the_river_runs_round_its_loop_until_the_shortcut_and_through_it_after():
    lat, lon = place.BANGKOK.lat, place.BANGKOK.lon
    loop = Feature("w9", {"waterway": "river", "name": "Loop"}, _lonlat([[lat + 0.01, lon], [lat + 0.01, lon - 0.03], [lat - 0.01, lon - 0.03], [lat - 0.01, lon]]))
    reach = [[lat + 0.006, lon - 0.003], [lat + 0.006, lon + 0.003], [lat - 0.006, lon + 0.003], [lat - 0.006, lon - 0.003]]
    geography = {"waters": {"others": 1950, "entries": [
        {"name": "Loop", "width": 220, "from": 1350, "to": 1542, "osm": ["w9"]},
        {"name": "Ground", "land": True, "from": 1350, "to": 1542, "area": reach},
    ]}}
    found = waters.waters([*_river(), loop], geography, [])
    loop_middle, reach_middle = _spot(lat, lon - 0.03), _spot(lat, lon)
    assert found.before(1500).contains(loop_middle) and not found.before(1500).contains(reach_middle)
    assert found.today.contains(reach_middle) and not found.today.contains(loop_middle)
    # Upstream and downstream of the shortcut the river was always there.
    assert found.before(1500).contains(_spot(lat + 0.05, lon))


def test_canals_west_of_the_river_are_old_and_those_east_of_it_get_a_year_of_the_19th_century():
    lat, lon = place.BANGKOK.lat, place.BANGKOK.lon
    west = Feature("w20", {"waterway": "canal", "name": "Khlong West"}, _lonlat([[lat, lon - 0.05], [lat + 0.01, lon - 0.05]]))
    east = Feature("w21", {"waterway": "canal", "name": "Khlong East"}, _lonlat([[lat, lon + 0.05], [lat + 0.01, lon + 0.05]]))
    unnamed = Feature("w22", {"waterway": "canal"}, _lonlat([[lat, lon + 0.06], [lat + 0.01, lon + 0.06]]))
    dug = {f.id: year for f, _, year in waters.canals([*_river(), west, east, unnamed], {"waters": {"entries": []}})}
    assert dug["w20"] == place.BANGKOK.first and dug["w21"] in waters.EAST_CANALS and "w22" not in dug


def test_a_named_entry_gives_its_years_to_the_canal_banks():
    lat, lon = place.BANGKOK.lat, place.BANGKOK.lon
    moat = Feature("w30", {"waterway": "canal", "name": "Moat"}, _lonlat([[lat, lon + 0.01], [lat + 0.01, lon + 0.01]]))
    geography = {"waters": {"entries": [{"name": "Moat", "from": 1783, "osm": ["w30"]},
                                        {"name": "Lost", "from": 1861, "to": 1963, "channel": [[lat, lon + 0.02, 16], [lat + 0.01, lon + 0.02, 16]]},
                                        {"name": "Old loop", "from": 1350, "to": 1542, "trees": False, "osm": ["w30"]}]}}
    years = sorted((start, end) for _, start, end in waters.lines([*_river(), moat], geography))
    assert years == [(1783, place.NOW), (1861, 1963)]


def test_rafts_lie_on_the_water_and_houses_on_posts_stay_out_of_the_towns():
    river = shapely.box(-100, -3000, 100, 3000)
    water = shores.Waters(river, [(1900, river)])
    lat, lon = place.BANGKOK.lat, place.BANGKOK.lon
    zone = [[lat + 0.02, lon - 0.01], [lat + 0.02, lon + 0.01], [lat - 0.02, lon + 0.01], [lat - 0.02, lon - 0.01]]
    town = [[lat + 0.02, lon - 0.01], [lat + 0.02, lon + 0.01], [lat, lon + 0.01], [lat, lon - 0.01]]
    levels = [[1800, 0.9], [1850, 0.9]]
    geography = {"rafts": [{"name": "Rafts", "water": 1850, "levels": levels, "area": zone}],
                 "banks": [{"name": "Banks", "water": "now", "levels": levels, "area": zone}],
                 "towns": [{"name": "Town", "area": town}]}
    rafts = fabric.rafts(geography, water)
    assert len(rafts) > 100 and all(river.contains(r.shape) for r in rafts)
    houses = fabric.banks(geography, water, shapely.Polygon())
    north = place.area(town)
    assert len(houses) > 50 and not any(north.intersects(h.shape) for h in houses)
    assert not any(river.intersects(h.shape) for h in houses)


def test_the_growing_city_has_shophouses_on_the_main_road_and_wooden_houses_behind_them_after_the_city_reached_it():
    lat, lon = place.BANGKOK.lat, place.BANGKOK.lon
    old = [[lat + 0.005, lon - 0.005], [lat + 0.005, lon + 0.005], [lat - 0.005, lon + 0.005], [lat - 0.005, lon - 0.005]]
    grown = [[lat + 0.02, lon - 0.02], [lat + 0.02, lon + 0.02], [lat - 0.02, lon + 0.02], [lat - 0.02, lon - 0.02]]
    main = Feature("w40", {"highway": "primary"}, _lonlat([[lat + 0.02, lon + 0.01], [lat - 0.02, lon + 0.01]]))
    lane = Feature("w41", {"highway": "residential"}, _lonlat([[lat + 0.02, lon + 0.013], [lat - 0.02, lon + 0.013]]))
    geography = {"old": old, "later": [{"year": 1936, "areas": [grown]}], "towns": []}
    houses = fabric.suburbs(geography, [main, lane], shapely.Polygon(), shapely.Polygon())
    road = place.plane(main.shape)
    shops = [h for h in houses if h.kind == "plastered"]
    assert shops and all(road.distance(h.shape) < 20 for h in shops)
    assert len(houses) > len(shops) and all(1906 <= h.start < h.end for h in houses)
    assert not any(place.area(old).intersects(h.shape) for h in houses)
