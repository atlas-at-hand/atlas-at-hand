"""Bukhara: the walls of the Ark, the quarters that burned in 1920, the old city's houses, and what it sets of Samarkand's rules."""

import pytest
import shapely

from atlas.derivations import bukhara
from atlas.derivations.bukhara import modern
from atlas.derivations.city import landmarks, place, terrain, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.samarkand import fabric


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.BUKHARA):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x, y, side):
    return [latlon(*p) for p in [(x, y), (x + side, y), (x + side, y + side), (x, y + side)]]


def test_the_ark_is_traced_and_its_walls_leave_the_mound_open():
    entries = place.content("landmarks")
    mound = bukhara.ark(entries)
    # The published wall is 790 metres long around 4 hectares. The map's outline follows its outer foot.
    assert mound.area == pytest.approx(39_600, rel=0.15)
    assert mound.length == pytest.approx(790, rel=0.1)
    shape = next(e["shape"] for e in entries if e["id"] == "ark")
    middle = mound.centroid
    shape = landmarks._placed(shape, middle.x, middle.y, None)
    ring = shapely.Polygon(shape["trace"])
    assert ring.exterior.is_ccw
    assert ring.area == pytest.approx(mound.area, rel=0.02)


def test_what_stood_in_the_burned_quarters_ends_with_the_fire():
    geography = {"towns": [{"name": "Ark", "area": square(0, 0, 100)}, {"name": "Old city", "area": square(500, 0, 100)}]}
    inside, outside = shapely.box(20, 20, 30, 30), shapely.box(520, 20, 530, 30)
    lost, now, later, other = bukhara.burned([
        Building(inside, "mudbrick", 5, 1800, 1960), Building(inside, "mudbrick", 5, 1850, place.NOW, seed=7),
        Building(inside, "mudbrick", 5, 1950, place.NOW), Building(outside, "mudbrick", 5, 1800, place.NOW)], geography)
    assert (lost.start, lost.end) == (1800, 1920)
    # A house of today that would be older than the fire is one of the houses built after it.
    assert 1920 < now.start < 1970 and now.end == place.NOW
    assert (later.start, other.start) == (1950, 1800)


def test_a_block_without_a_name_in_the_old_city_is_not_one_house():
    old = shapely.box(-500, -500, 500, 500)

    def row(name, tags, side, x=0.0):
        shape = shapely.box(x, 0, x + side, side)
        return today.Outline(name, tags, shape, shape.centroid)

    rows = [row("block", {"building": "yes"}, 60), row("house", {"building": "yes"}, 12), row("madrasa", {"building": "yes", "name": "Kukeldash"}, 60), row("outside", {"building": "yes"}, 60, 900)]
    try:
        keep, today.outlines = today.outlines, lambda features, taken: rows
        assert [r.name for r in modern.mapped([], set(), old)] == ["house", "madrasa", "outside"]
    finally:
        today.outlines = keep


def test_a_city_sets_its_own_pools_bazaars_and_ruins():
    geography = {"towns": [{"name": "Old city", "style": "old", "area": square(-600, -600, 1200)}], "pools": {"every": 175, "dug": [1540, 1660], "filled": [1925, 1938]},
                 "spines": [[latlon(0, 0), latlon(100, 0)]]}
    found, _ = fabric.pools(geography, shapely.box(-600, -600, 600, 600))
    assert len(found) > 20
    assert all(1540 <= first < 1660 and 1925 <= last < 1938 for *_, first, last in found)
    assert fabric._spines(geography).distance(shapely.Point(50, 10)) == pytest.approx(10, abs=0.5)
    # Samarkand's own stay where a geography says nothing.
    assert fabric._spines({}).distance(shapely.Point(50, 10)) > 1000


def test_only_the_tiles_around_a_city_are_read():
    lon, lat = 64.434, 39.77
    window = shapely.box(lon - 0.2, lat - 0.15, lon + 0.2, lat + 0.15)
    name = "Copernicus_DSM_COG_10_{}_00_{}_00_DEM.tif".format
    assert terrain._near(name("N39", "E064"), window)
    assert not terrain._near(name("N39", "E066"), window)
    assert not terrain._near(name("S39", "E064"), window)
    assert terrain._near(name("S13", "W073"), shapely.box(-72.6, -13.2, -72.4, -13.0))
    assert terrain._near("a tile of another kind.tif", window)


def test_the_gates_of_the_wall_stand_on_the_wall():
    geography, entries = place.content("geography"), place.content("landmarks")
    wall = shapely.union_all([place.line(w["points"]) for w in geography["walls"] if place.year(w["from"]) <= 1700 < place.year(w["to"])])
    gates = [e for e in entries if e["id"].endswith("-gate") and "shahristan" not in e["id"] and e["id"] not in ("ark-gate", "attar-gate", "sitorai-gate")]
    assert len(gates) == 11
    # The two that survived and the four built again are placed by their outlines in OpenStreetMap.
    placed = [e["at"] for e in gates if "at" in e]
    assert len(placed) == 5
    assert max(wall.distance(shapely.Point(place.spot(at))) for at in placed) < 25
