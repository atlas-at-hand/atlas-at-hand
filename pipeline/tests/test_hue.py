"""Huế: the river and the canals of each age, the rice of the plain, the garden houses, and the bridge and the urns."""

import numpy as np
import pytest
import shapely

from atlas.derivations import hue
from atlas.derivations.city import landmarks, place
from atlas.derivations.hanoi import fabric
from atlas.derivations.hue import water
from atlas.derivations.hue.plain import plain
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HUE):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(x, y), spot(x + side, y), spot(x + side, y + side), spot(x, y + side)]


def test_a_basin_with_a_name_is_a_lake():
    shape = shapely.box(107.5, 16.4, 107.501, 16.401)
    lake, tank, river = water.named([
        Feature("w1", {"natural": "water", "water": "basin", "name": "Hồ Lưu Khiêm"}, shape),
        Feature("w2", {"natural": "water", "water": "basin"}, shape),
        Feature("w3", {"natural": "water", "water": "river", "name": "Sông Hương"}, shape),
    ])
    assert [f.tags["water"] for f in (lake, tank, river)] == ["lake", "basin", "river"]


def test_water_comes_and_goes_in_its_years():
    whole = shapely.box(0, 0, 1000, 1000)
    geography = {
        "walls": [{"name": "Wall", "points": [*square(100, 100, 200), spot(100, 100)]}],
        "waters": {
            "dry": [{"name": "Lakes", "from": -299, "to": 1804, "within": "Wall"}],
            "wet": [{"name": "Old bed", "from": -299, "to": 1805, "width": 60, "line": [spot(-2000, -500), spot(2000, -500)]}],
        },
    }
    made = water.changes(geography, [], whole)
    waters = water.ages(whole, made, [])
    inside, bed, open_water = shapely.Point(200, 200), shapely.Point(0, -500), shapely.Point(700, 700)
    assert not waters.before(1700).contains(inside) and waters.today.contains(inside)
    assert waters.before(1700).contains(bed) and not waters.today.contains(bed)
    assert waters.before(1700).contains(open_water) and waters.today.contains(open_water)


def test_a_water_that_the_map_does_not_have_is_an_error():
    geography = {"walls": [], "waters": {"dry": [{"name": "Lake", "from": -299, "to": 1804, "osm": ["w1"]}], "wet": []}}
    with pytest.raises(ValueError, match="no water w1"):
        water.changes(geography, [], shapely.box(0, 0, 10, 10))


def test_rice_grows_on_the_low_ground_and_not_on_the_hills_or_the_water():
    class Slope:
        """Level ground at 3 metres that climbs from x = 0 to the east."""

        def at(self, x, _y):
            return 3 + np.maximum(np.asarray(x), 0) * 0.1

    low = plain(Slope(), shapely.box(-6000, -6000, -4000, 6000))
    assert low.contains(shapely.Point(-2000, 0))
    assert not low.contains(shapely.Point(3000, 0)) and not low.contains(shapely.Point(-5000, 0))


def test_garden_houses_get_tiles_and_villas_stand_in_gardens():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 24, 20)
    early = [fabric.house("garden", lot, 1700, 1760, rng) for _ in range(300)]
    late = [fabric.house("garden", lot, 1910, 1960, rng) for _ in range(300)]
    tiled = [sum(b.kind != "kayabuki" for b in houses) / 300 for houses in (early, late)]
    assert tiled[0] < 0.25 < 0.5 < tiled[1]
    villa = fabric.house("villa", lot, 1920, 1990, rng)
    assert villa.kind == "villa" and villa.shape.area < 0.4 * lot.area and not villa.paved


def test_earth_roads_lead_to_the_villages_until_the_main_roads_are_built():
    road = {"points": [[0, 0], [10, 0]], "width": 9, "surface": "asphalt", "from": 1920, "to": 2026}
    new, rail = {**road, "from": 1995}, {**road, "surface": "rail", "from": 1908}
    (path,) = hue.paths([road, new, rail])
    assert (path["from"], path["to"], path["width"], path["surface"]) == (hue.PATHS_FROM, 1920, 4, "earth")


def test_a_town_inside_a_wall_takes_its_ground():
    geography = hue.content()
    walls = {w["name"]: w["points"] for w in geography["walls"]}
    inside = [t for t in geography["towns"] if "inside" in t]
    assert inside and all(t["area"] == walls[t["inside"]] for t in inside)


def test_the_bridge_stands_in_the_river_and_the_urns_in_their_row():
    bridge = {"kind": "bowstring", "length": 402, "spans": 6, "width": 6.2, "deck": 7, "height": 13.5}
    assert landmarks.footprint(bridge, "whole", 0, 0, 0, None).area < 20
    row = landmarks.footprint({"kind": "urns", "count": 9, "spacing": 5.6, "height": 2.6}, "whole", 0, 0, 0, None)
    assert row.area == pytest.approx(9 * 5.6 * 8)


def test_spans_lie_in_the_river_only_after_the_storm_and_the_mines():
    entry = next(e for e in place.content("landmarks") if e["id"] == "truong-tien")
    fallen = [(p[0], p[1]) for p in entry["phases"] if len(p) > 3 and p[3].get("down")]
    assert fallen == [(1904, 1906), (1946, 1953), (1968, 1970)]
