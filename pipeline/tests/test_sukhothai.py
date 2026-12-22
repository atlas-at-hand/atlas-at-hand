"""What Sukhothai has that no other city has: ponds that lie level on a plain that slopes, temples that fall at other times inside and
outside the walls, and a town that moved."""

import numpy as np
import pytest
import shapely

from atlas.derivations.bangkok import fabric
from atlas.derivations.city import ground, place
from atlas.derivations.sukhothai import modern, ruins, trees, villages, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SUKHOTHAI):
        yield


def _slope(cells: int = 400) -> ground.Ground:
    """A plain that falls 30 metres from west to east."""
    def grid(half, count, middle=0.0):
        x, _ = ground.centres(half, count)
        return 60 - (x + middle) * 30 / (2 * place.HALF)
    return ground.Ground(grid(place.HALF, cells), grid(place.INNER, cells, place.here().fine[0]), place.here().fine)


def _globe(shape: shapely.Polygon) -> shapely.Polygon:
    return shapely.Polygon(np.column_stack(place.to_globe(*np.array(shape.exterior.coords).T)))


WALLED = [[17.0243, 99.6956], [17.0252, 99.7111], [17.0127, 99.7126], [17.0118, 99.6962]]


def _geography(**more) -> dict:
    return {"temples": [{"name": "Wat Mahathat", "area": [[17.0185, 99.7025], [17.0185, 99.7050], [17.0160, 99.7050], [17.0160, 99.7025]], "year": 1345}],
            "towns": [{"name": "Inside the walls", "area": WALLED}], "villages": [], "village_levels": [[1100, 0.1]], **more}


def test_a_pond_lies_level_and_a_long_moat_follows_the_ground():
    x, y = place.here().fine
    pond, moat = shapely.box(x - 100, y - 90, x + 100, y + 90), shapely.box(x - 1500, y + 400, x + 1500, y + 420)
    bare = _slope(800)
    wet = waters.relief(bare, shapely.union_all([pond, moat]))
    inside = wet.at(np.array([x - 60, x, x + 60]), np.full(3, y))
    assert np.ptp(inside) < 0.05 and inside.max() < bare.at(x + 60, y)[0]
    ends = np.array([x - 1400, x + 1400]), np.full(2, y + 410)
    assert np.allclose(bare.at(*ends) - wet.at(*ends), waters.SHALLOW, atol=0.4)
    # The finer ground stays where the city needs it, and dry land stays as it was.
    assert wet.fine == bare.fine and wet.at(x, y - 1000)[0] == pytest.approx(bare.at(x, y - 1000)[0], abs=0.01)


def test_temples_fall_earlier_outside_the_walls_than_inside(monkeypatch):
    monkeypatch.setattr(place, "content", lambda name: [])
    inside, outside = place.spot([17.0215, 99.7090]), place.spot([17.0050, 99.7150])
    features = [Feature(f"w{i}{at[0]:.0f}", {"building": "yes", "historic": "ruins"}, _globe(shapely.box(at[0] + i * 30, at[1], at[0] + i * 30 + 12, at[1] + 26)))
                for at in (inside, outside) for i in range(6)]
    built = ruins.ruins(features, _geography(), set(), shapely.Polygon())
    ends = lambda at: [b.end for b in built if b.kind == "wat" and b.shape.distance(shapely.Point(at)) < 250]  # noqa: E731
    assert len(ends(inside)) == len(ends(outside)) == 6
    assert min(ends(inside)) >= ruins.INSIDE[0] and max(ends(outside)) <= ruins.OUTSIDE[1]
    # Each leaves a ruin until today.
    assert sum(b.kind == "ruin" and b.end == place.NOW for b in built if b.shape.area > 200) == 12


def test_a_point_becomes_a_small_temple_unless_an_outline_stands_there(monkeypatch):
    known, lone = [17.0050, 99.7150], [17.0050, 99.7250]
    monkeypatch.setattr(place, "content", lambda name: [{"name": "K.1", "at": known}, {"name": "K.2", "at": lone}])
    x, y = place.spot(known)
    built = ruins.ruins([Feature("w1", {"historic": "ruins", "building": "yes"}, _globe(shapely.box(x - 8, y - 8, x + 8, y + 8)))], _geography(), set(), shapely.Polygon())
    near = lambda at: {b.shape.wkt for b in built if b.shape.distance(shapely.Point(place.spot(at))) < 40}  # noqa: E731
    assert len(near(known)) == 1 and len(near(lone)) >= 2


def test_wat_mahathat_has_its_two_hundred_stupas(monkeypatch):
    monkeypatch.setattr(place, "content", lambda name: [])
    held = shapely.Point(place.spot([17.0170, 99.7037])).buffer(25)
    built = ruins.ruins([], _geography(), set(), held)
    grounds = {b.shape.wkt: b.shape for b in built}
    assert ruins.STUPAS * 0.9 < len(grounds) <= ruins.STUPAS and not any(shape.intersects(held) for shape in grounds.values())


def test_small_houses_are_kept_near_both_towns_and_left_out_between_them():
    old, new = (np.array(place.spot(m)) for m in modern.MIDDLES)
    between = (old + new) / 2
    x, y = np.array([old, new, between]).T
    least = modern._least(x, y)
    assert least[0] == least[1] == modern.SMALLEST and least[2] > modern.SMALLEST


def test_a_village_lies_where_houses_crowd_today_away_from_the_towns():
    rng = np.random.default_rng(4)
    crowd = lambda at, count: np.array(place.spot(at)) + rng.uniform(-60, 60, (count, 2))  # noqa: E731
    houses = np.vstack([crowd(modern.MIDDLES[0], 200), crowd([17.05, 99.76], 180), crowd([16.97, 99.75], 160), crowd([16.95, 99.75], 9)])
    found = villages(houses, _geography())
    assert len(found) == 2
    assert {round(v["at"][0], 2) for v in found} == {17.05, 16.97}


def test_the_houses_of_a_quarter_change_in_the_years_the_city_did():
    area = [[17.0140, 99.7000], [17.0140, 99.7060], [17.0190, 99.7060], [17.0190, 99.7000]]
    town = {"name": "Town", "styles": [[1250, "stilt"]], "area": area, "levels": [[1250, 0.3], [1583, 0.3], [1584, 0]]}
    built = fabric.towns({"towns": [town], "gardens": []}, [], shapely.Polygon(), turns=(1584, 1793))
    assert built and max(b.end for b in built) <= 1586


def test_the_forest_stands_on_the_hills_only():
    cells = 520
    x, _ = ground.centres(place.HALF, cells)
    high = ground.Ground(np.where(x < -9000, 180.0, 60.0), np.full((8, 8), 60.0), place.here().fine)
    at, _ = trees.hills(high)
    assert len(at) and at.max() < -8800
