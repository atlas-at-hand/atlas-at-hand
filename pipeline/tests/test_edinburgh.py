"""Edinburgh: the lochs and the land won from the sea in each age, the bridges over the valleys, the years of today's
houses by zone, and the closes of the Old Town."""

import numpy as np
import pytest
import shapely

from atlas.derivations import edinburgh
from atlas.derivations.city import place
from atlas.derivations.city.today import Outline
from atlas.derivations.edinburgh import fabric, modern, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.EDINBURGH):
        yield


def globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def area(x0, y0, x1, y1):
    return [latlon(x0, y0), latlon(x1, y0), latlon(x1, y1), latlon(x0, y1)]


SEA = shapely.box(-13_000, 2000, 13_000, 13_000)


def test_a_loch_is_water_only_between_its_years_and_the_shore_moves_out():
    geography = {"fills": [{"name": "Loch", "from": 1460, "year": 1763, "area": area(-300, -200, 300, 0)},
                           {"name": "Dock", "year": 1851, "area": area(-500, 1800, 500, 2200)}]}
    found = waters.waters(geography, SEA, [])
    loch, dock = shapely.Point(0, -100), shapely.Point(0, 1900)
    assert not found.before(1400).contains(loch) and found.before(1500).contains(loch) and not found.before(1800).contains(loch)
    assert found.before(1800).contains(dock) and not found.before(1900).contains(dock)
    assert found.before(place.NOW) is SEA
    assert waters.Won(geography).since(dock) == 1851 and waters.Won(geography).since(shapely.Point(5000, 0)) is None


def test_a_dug_loch_is_dry_before_its_year():
    later = [(1857, shapely.box(-50, -50, 50, 50))]
    found = waters.waters({"fills": []}, shapely.union_all([SEA, later[0][1]]), later)
    assert not found.before(1800).contains(shapely.Point(0, 0)) and found.before(place.NOW).contains(shapely.Point(0, 0))


def test_valley_bridges_come_from_the_map_by_name_with_a_second_span_when_rebuilt():
    line = globe(shapely.LineString([(0, -80), (0, 80)]))
    features = [Feature("w1", {"highway": "primary", "name": "North Bridge", "bridge": "yes"}, line),
                Feature("w2", {"highway": "primary", "name": "North Bridge"}, globe(shapely.LineString([(0, 80), (0, 300)])))]
    entry = {"name": "North Bridge", "osm_name": "North Bridge", "from": 1772, "to": "now", "width": 22, "span": 25, "rebuilt": 1897}
    found = edinburgh.valley_bridges({"valley_bridges": [entry]}, features)
    assert [(b["from"], b["to"], b["surface"]) for b in found] == [(1772, 1897, "quartzite"), (1897, place.NOW, "concrete")]
    assert abs(found[0]["shape"].length - 160) < 1
    with pytest.raises(ValueError, match="Nowhere"):
        edinburgh.valley_bridges({"valley_bridges": [{**entry, "osm_name": "Nowhere"}]}, features)


def test_todays_houses_take_their_years_from_their_zone():
    rng = np.random.default_rng(1)
    years = [modern._by_zone("firstnewtown", rng) for _ in range(400)]
    assert min(years) >= 1768 and np.mean(np.array(years) < 1800) > 0.5
    assert all(1700 <= modern._by_zone("castle", rng) < 1990 for _ in range(100))


def test_old_houses_look_harled_and_new_town_ones_ashlar():
    shape = shapely.box(0, 0, 10, 12)
    row = Outline("w1.0", {"building": "yes"}, shape, shape.centroid)
    assert modern.looks(row, 1700, 15, None, "oldtown", np.random.default_rng(1))[0] == "harled"
    assert modern.looks(row, 1790, 15, None, "firstnewtown", np.random.default_rng(1))[0] == "ashlar"
    assert fabric._house(shape, 1650, 1800, "oldtown", np.random.default_rng(1)).kind == "harled"
    assert fabric._house(shape, 1200, 1385, "oldtown", np.random.default_rng(1)).kind == "house"


def test_the_closes_of_the_old_town_split_its_blocks():
    zone = shapely.box(-200, -200, 200, 200)
    zones = {"oldtown": zone, "leith": shapely.box(5000, 5000, 5100, 5100)}
    grown = shapely.box(-45, -30, 45, 30)
    close = Feature("w3", {"highway": "footway", "name": "Advocate's Close"}, globe(shapely.LineString([(0, -80), (0, 80)])))
    found = fabric.blocks([close], {"opened": [], "streets": []}, grown, shapely.Polygon(), zones)
    assert len(found) == 2
    outside = {"oldtown": shapely.box(1000, 1000, 1100, 1100), "leith": zones["leith"]}
    assert len(fabric.blocks([close], {"opened": [], "streets": []}, grown, shapely.Polygon(), outside)) == 1


def test_a_drained_loch_lies_level_and_its_bank_rises_without_a_step():
    cells, half = 200, 1000.0
    x, _ = np.meshgrid(np.arange(cells), np.arange(cells))
    slope = x * 0.5  # 5 m a cell of 10 m: a steep bank
    loch = shapely.box(-200, -200, 200, 200)
    out = edinburgh.levelled(slope.astype(float), half, [loch])
    row = out[cells // 2]
    inside = row[(cells // 2 - 15):(cells // 2 + 15)]
    assert np.ptp(inside) == 0
    # Without the bank the ground would step from the level to today's at the edge of LEVEL.
    edge = cells // 2 + int((200 + edinburgh.LEVEL) / 10) + 1
    assert np.abs(np.diff(row)).max() < (slope[0, edge] - inside[0]) / 3
    assert row[-1] == slope[cells // 2, -1] and row[0] == slope[cells // 2, 0]


def test_the_town_reaches_a_street_block_whole():
    from atlas.derivations.city.lots import Growth

    # The drawn outline of 1880 cuts the block from x = -100 to 100 in two; the block's middle lies inside it.
    growth = Growth([{"year": 1880, "areas": [area(-200, -100, 20, 100)]}], np.random.default_rng(1), before=30)
    block = shapely.box(-100, -50, 100, 50)
    rows = [Outline(f"w{i}", {"building": "yes"}, shapely.box(x - 5, -5, x + 5, 5), shapely.Point(x, 0)) for i, x in enumerate((-80, 80))]
    inside, outside = modern.reached_years(rows, growth, [block])
    assert inside == outside and 1850 <= inside < 1880
    assert modern.reached_years(rows, growth, [])[1] is None
    assert fabric.in_town([block, shapely.box(300, 0, 400, 50)], place.area(area(-200, -100, 20, 100))) == [block]


def test_trees_wait_until_the_loch_over_them_is_gone():
    geography = {"fills": [{"name": "Loch", "from": 1460, "year": 1740, "area": area(-300, -200, 300, 0)}]}
    dry = edinburgh.moscow_waters.Dry(waters.waters(geography, SEA, []))
    planted = np.array([[0, -100, 10, 0, 1000, 1950], [0, 500, 10, 0, 1000, 1950], [0, -100, 10, 0, 1000, 1742]], float)
    out = edinburgh.trees_on_land(planted, dry)
    assert out[:, 4].tolist() == [1745, 1000] and len(out) == 2
