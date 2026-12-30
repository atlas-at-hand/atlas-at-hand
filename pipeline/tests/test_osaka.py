"""What Osaka has that no other city has: shores that follow the ground, moats that were filled and dug again, and buildings without a name."""

import numpy as np
import pytest
import shapely

from atlas.derivations import osaka
from atlas.derivations.city import ground, place
from atlas.derivations.osaka import trees, waters
from atlas.derivations.tokyo import waters as tokyo
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def city():
    with place.visit(place.OSAKA):
        yield


class Ridge:
    """Ground that rises from the sea in the west to 20 metres in the east."""

    def at(self, x, y):
        return np.clip(np.asarray(x) / 200, 0, 20)


def test_the_old_shore_follows_the_ground():
    corners = [[-9000, -9000], [9000, -9000], [9000, 9000], [-9000, 9000]]
    area = [[lat, lon] for lon, lat in (place.to_globe(x, y) for x, y in corners)]
    [(until, sea)] = waters.older([{"until": -2000, "below": 8, "area": area}], Ridge())
    assert until == -2000
    assert sea.contains(shapely.Point(1000, 0)) and not sea.intersects(shapely.Point(2200, 0))


def test_the_outer_moats_were_filled_for_a_few_years():
    lon, lat = place.to_globe(np.array([0, 60, 60, 0]), np.array([0, 0, 30, 30]))
    moat = Feature("w1", {"natural": "water", "name": "南外堀"}, shapely.Polygon(np.column_stack([lon, lat])))
    water = place.plane(moat.shape)
    geography = {"fills": [], "dug": [{"name": "moat", "spans": [[1586, 1615], [1621, "now"]], "osm": ["w1"]}]}
    found = tokyo.waters([moat], geography, water, (1500, 1615, 1621))
    middle = water.centroid
    assert [found.before(age).contains(middle) for age in (1500, 1615, 1621)] == [False, True, False]
    assert found.today.contains(middle)


def test_the_moats_of_the_castle_have_those_years():
    entry = next(d for d in place.content("geography")["dug"] if "spans" in d)
    assert [[place.year(a), place.year(b)] for a, b in entry["spans"]] == [[1586, 1615], [1621, place.NOW]]


def test_buildings_beside_a_landmark_are_drawn_without_a_name():
    entries = place.content("landmarks")
    made = [{"id": e["id"], "at": [i, 0, 0], "turn": 0, "shape": e["shape"], "phases": [], "text": "x"} for i, e in enumerate(entries)]
    marks, small = osaka._named(made, entries)
    assert {"sumiyoshi-1", "osaka-keep"} <= {m["id"] for m in marks} and "sumiyoshi-2" not in {m["id"] for m in marks}
    assert len(marks) + len(small) == len(entries) and all(m.keys() == {"at", "turn", "shape", "phases"} for m in small)
    # The page draws these without the outline that a shape of the kind `outline` needs.
    assert all(m["shape"]["kind"] != "outline" for m in small)


def flat(height):
    return ground.Ground(np.full((1300, 1300), float(height)), np.full((1024, 1024), float(height)), place.here().fine)


def test_a_moat_on_the_hill_lies_below_its_banks_and_not_at_the_sea():
    x, y = place.here().fine
    moat, river = shapely.box(x - 400, y - 40, x + 400, y + 40), shapely.box(-9000, -9000, -6000, -8900)
    bare = flat(20)
    surface = flat(12)
    raised = waters.raised(bare, surface, shapely.union_all([moat, river]))
    assert raised.at(x, y)[0] == pytest.approx(12)
    assert raised.at(x, y + 200)[0] == pytest.approx(20)
    # Before the moat was dug, the hill was whole.
    assert waters.filled(raised, moat).at(x, y)[0] == pytest.approx(20, abs=0.5)


def test_walls_line_the_castle_moats_while_they_hold_water():
    lon, lat = place.to_globe(np.array([0, 400, 400, 0]), np.array([0, 0, 80, 80]))
    moat = Feature("w1", {"natural": "water", "name": "南外堀"}, shapely.Polygon(np.column_stack([lon, lat])))
    geography = {"dug": [{"spans": [[1586, 1615], [1621, "now"]], "castle": True, "osm": ["南外堀"]}, {"from": 440, "osm": ["w2"]}]}
    found = waters.walls(flat(20), flat(12), geography, [moat])
    assert [(w["from"], w["to"]) for w in found] == [(1586, 1615), (1621, "now")]
    assert all(w["height"] == pytest.approx(9.2, abs=0.1) for w in found)


def test_a_park_that_was_town_has_no_trees_before_it_was_a_park():
    park = shapely.box(-200, -200, 200, 200)
    rows = trees.plant([(park, 100)], [(1955, park)], [], shapely.Polygon(), [])
    inside = shapely.contains_xy(park, rows[:, 0], rows[:, 1])
    assert inside.sum() > 100 and rows[inside, 4].min() == 1955 and rows[~inside, 4].min() == -3999


def test_a_canal_through_land_that_was_sea_long_ago_is_dry_until_it_is_dug():
    lon, lat = place.to_globe(np.array([0, 60, 60, 0]), np.array([0, 0, 30, 30]))
    canal = Feature("w1", {"natural": "water", "name": "canal"}, shapely.Polygon(np.column_stack([lon, lat])))
    water = place.plane(canal.shape)
    geography = {"fills": [], "dug": [{"name": "canal", "from": 1612, "osm": ["w1"]}]}
    found = tokyo.waters([canal], geography, water, (-2000, 1500, 1700), [(-2000, water.buffer(500))])
    assert [found.before(age).contains(water.centroid) for age in (-2000, 1500, 1700)] == [True, False, True]


def test_land_won_from_the_bay_lies_in_the_last_of_the_old_seas():
    geography = place.content("geography")
    sea = place.area(max(geography["shores"], key=lambda s: place.year(s["until"]))["area"])
    won = tokyo.won({**geography, "fills": waters.fills(geography)})
    # The edges wind by some metres.
    assert all(sea.buffer(40).contains(shape) for _, shape in won)
    assert len({made for made, _ in won}) == len({f["year"] for f in geography["fills"]})
