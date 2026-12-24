"""London's streets that are gone, and its roads as they were before asphalt covered them."""

import numpy as np
import pytest
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import place, today
from atlas.derivations.city.lots import Growth
from atlas.derivations.london import fabric, streets
from atlas.importers.osm import Feature

EMPTY = shapely.Polygon()


@pytest.fixture(autouse=True)
def _in_london():
    with place.visit(place.LONDON):
        yield


def _way(name, points, **tags):
    lon, lat = place.to_globe(*np.array(points, float).T)
    return Feature(f"w{name}", tags | ({"name": name} if name else {}), shapely.LineString(np.column_stack([lon, lat])))


def test_a_block_that_lost_its_streets_gets_new_ones_that_reach_the_streets_around_it():
    block = shapely.box(0, 0, 400, 300)
    cuts = streets.by_rule(block, EMPTY)
    left = place.polygons(block.difference(shapely.union_all([c.buffer(streets.RULE) for c in cuts])))
    assert max(p.area for p in left) < streets.LONG * streets.WIDE * 1.5
    # Every street meets another one or the edge at both ends, so none stops in the middle of nowhere.
    for i, cut in enumerate(cuts):
        others = shapely.union_all([block.exterior, *cuts[:i], *cuts[i + 1:]])
        assert all(shapely.Point(end).distance(others) < 8 for end in (cut.coords[0], cut.coords[-1]))


def test_streets_by_rule_go_around_old_houses_and_leave_small_blocks_alone():
    church = shapely.box(180, 130, 220, 170).buffer(streets.CLEAR)
    cuts = streets.by_rule(shapely.box(0, 0, 400, 300), church)
    assert cuts and not any(c.intersects(shapely.box(180, 130, 220, 170)) for c in cuts)
    assert streets.by_rule(shapely.box(0, 0, 110, 55), EMPTY) == []


def test_londons_own_lost_streets_and_no_estates():
    geography = place.content("geography")
    names = {entry["name"] for entry, _ in streets.gone(geography)}
    assert {"Winthrop Street", "Dorset Street", "Flower and Dean Street"} <= names
    dorset = next(line for entry, line in streets.gone(geography) if entry["name"] == "Dorset Street")
    # 400 feet, as the source says.
    assert dorset.length == pytest.approx(122, abs=12)
    features = [_way(name, [[0, 0], [90, 0]], highway="residential") for name in ("Durward Street", "Moss Close", "Granary Road")]
    assert [s.name for s in streets.standing(features, geography, fabric.until_1560(geography))] == ["Durward Street"]


def test_a_small_street_has_one_year_from_end_to_end():
    geography = place.content("geography")
    x, y = place.spot([51.5200, -0.0600])
    lane = [streets.Street("Buck’s Row", shapely.LineString([(x + a, y), (x + a + 60, y)]), 5.5) for a in (0, 60, 120)]
    found = streets.drawn(lane, [], [], geography | {"gone": []}, Growth(geography["growth"], np.random.default_rng(1), before=40), EMPTY)
    assert len({w["from"] for w in found}) == 1 and found[0]["from"] < 1888 < found[0]["to"]
    assert found[0]["points"][0] != found[0]["points"][-1] and len(found) == 1


def test_streets_of_one_name_in_two_places_and_around_a_block_are_all_drawn(monkeypatch):
    geography = place.content("geography")
    x, y = place.spot([51.5200, -0.0600])
    ring = [((0, 0), (200, 0)), ((200, 0), (200, 200)), ((200, 200), (0, 200)), ((0, 200), (0, 0)), ((900, 0), (1000, 0))]
    lanes = [streets.Street("Church Street", shapely.LineString([(x + a, y + b) for a, b in ends]), 5.5) for ends in ring]
    # Cutting shapes on a whole city leaves slivers beside the areas that hold the streets.
    whole = place.polygons
    monkeypatch.setattr(place, "polygons", lambda shape: [shapely.box(0, 0, 0.01, 0.01), *whole(shape)])
    found = streets.drawn(lanes, [], [], geography | {"gone": []}, Growth(geography["growth"], np.random.default_rng(1), before=40), EMPTY)
    assert sum(shapely.LineString(w["points"]).length for w in found) == pytest.approx(900, abs=5)


def _ways(features, **more):
    # Houses of 1850 in the west and of 1950 in the east.
    spots = np.array([(x, y) for x in range(0, 1000, 20) for y in (-15, 15)], float)
    starts = np.where(spots[:, 0] < 600, 1850, 1950)
    return today.ways(features, EMPTY, cKDTree(spots), starts, rail_from=1848, old_from=1900, motorways_from=1968, **more)


def test_a_road_does_not_stop_halfway():
    road = [_way("Mile End Road", [[x, 0], [x + 200, 0]], highway="primary") for x in range(0, 1000, 200)]
    assert len({w["from"] for w in _ways(road)}) == 2
    assert {w["from"] for w in _ways(road, whole=True)} == {1880}


def test_a_railway_between_two_tunnels_does_not_look_like_an_unfinished_road():
    opening = _way("", [[0, 0], [97, 0]], railway="rail")
    line = _way("", [[0, 500], [900, 500]], railway="rail")
    assert len(_ways([opening, line])) == 2
    assert [w["points"][0][1] for w in _ways([opening, line], whole=True)] == [500]
