"""Oxford: the laser survey, water and streets through time, the houses of each age, and that the hand-written content holds
together."""

import numpy as np
import pytest
import shapely
from affine import Affine

from atlas.derivations import oxford
from atlas.derivations.city import ground, place
from atlas.derivations.city.today import Outline
from atlas.derivations.oxford import fabric, lidar, modern, waters, ways
from atlas.importers import ea_lidar
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.OXFORD):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [round(float(lat), 6), round(float(lon), 6)]


def on_globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def test_a_square_has_the_name_that_the_agency_gives_it():
    assert ea_lidar.square(450, 205) == "SP5005"


def test_the_ridge_and_the_eaves_come_from_the_heights_inside_an_outline(monkeypatch):
    from rasterio.warp import transform
    house = shapely.box(-10, -10, 10, 10)
    lon, lat = place.to_globe(0, 0)
    (east,), (north,) = transform("EPSG:4326", ea_lidar.CRS, [float(lon)], [float(lat)])
    low = np.full((100, 100), 60, np.float32)
    top = low.copy()
    top[40:60, 40:60] = 65
    top[49:52, 40:60] = 69
    grids = {ea_lidar.GROUND: low, ea_lidar.SURFACE: top}

    def grid(_, product):
        return grids[product], Affine(2, 0, east - 100, 0, -2, north + 100)

    grid.cache_clear = lambda: None
    monkeypatch.setattr(lidar, "grid", grid)
    (inside, beside) = lidar.roofs([house, shapely.box(60, 60, 70, 70)], None)
    assert inside.tolist() == [9, 5, 9]
    assert np.isnan(beside).all()


def test_a_canal_and_a_gravel_pit_are_land_before_they_were_dug():
    river, canal, pit = shapely.box(0, 0, 50, 2000), shapely.box(100, 0, 130, 2000), shapely.box(300, 0, 500, 300)
    features = [Feature("w1", {"natural": "water"}, on_globe(canal))]
    found = waters.ages({"dug": [{"name": "Canal", "from": 1790, "osm": ["w1"]}], "pits": 1970}, features, river, shapely.union_all([river, canal, pit]))
    wet = {until: [shape.contains(p) for p in (shapely.Point(25, 900), shapely.Point(115, 900), shapely.Point(400, 150))] for until, shape in found.ages}
    assert wet == {1790: [True, False, False], 1970: [True, True, False], place.NOW: [True, True, True]}


def test_a_street_is_gravel_then_stones_then_asphalt():
    geography = {"streets_since": {900: {"High Street": 16}}, "roads_since": {1935: {"By-pass Road": 12}}, "streets_near": 500, "streets_at": latlon(0, 0)}
    line = on_globe(shapely.LineString([(0, 0), (200, 0)]))
    away = on_globe(shapely.LineString([(3000, 0), (3200, 0)]))
    features = [Feature("w1", {"highway": "tertiary", "name": "High Street"}, line), Feature("w2", {"highway": "tertiary", "name": "High Street"}, away),
                Feature("w3", {"highway": "trunk", "name": "By-pass Road"}, away)]
    streets, taken = ways.named(geography, features, shapely.Polygon())
    assert [(s["from"], s["to"], s["surface"]) for s in streets] == [(900, 1300, "earth"), (1300, 1900, "stone"), (1900, place.NOW, "asphalt"), (1935, place.NOW, "asphalt")]
    # Another High Street lies in a village.
    assert taken == {"w1", "w3"}


@pytest.mark.parametrize(("start", "kinds"), [
    (950, {"hut", "danish_thatched"}), (1250, {"cotswold", "danish_thatched", "timbered"}), (1650, {"timbered", "plastered", "cotswold"}),
    (1800, {"georgian", "plastered", "cotswold"}), (1870, {"victorian", "redbrick"})])
def test_houses_along_the_streets_look_their_age(start, kinds):
    rng = np.random.default_rng(3)
    assert {fabric.house(shapely.box(0, 0, 9, 14), start, start + 100, True, rng).kind for _ in range(200)} == kinds


def test_houses_of_the_suburbs_look_their_age():
    row = Outline("w1", {"building": "house"}, shapely.box(3000, 0, 3010, 8), shapely.Point(3005, 4))
    looks = {year: {modern.looks(row, year, 5.5, np.random.default_rng(i))[0] for i in range(60)} for year in (1700, 1820, 1890, 1935)}
    assert looks == {1700: {"cotswold", "plastered"}, 1820: {"cotswold", "plastered"}, 1890: {"victorian", "redbrick"}, 1935: {"semi"}}


def test_the_mound_is_level_before_the_castle():
    cells = ground.centres(place.INNER, ground.INNER_CELLS)
    hill = 60 + 15 * np.clip(1 - np.hypot(*cells) / 40, 0, 1)
    flat = oxford._without_mound(ground.Ground(np.full((ground.CELLS, ground.CELLS), 60.0), hill), shapely.Point(0, 0).buffer(40))
    assert hill.max() > 70
    assert flat.inner.max() < 61


def test_a_landmark_of_several_buildings_is_one_outline():
    halves = [Feature("w1", {"building": "yes"}, on_globe(shapely.box(0, 0, 10, 10))), Feature("w2", {"building": "yes"}, on_globe(shapely.box(10.2, 0, 20, 10)))]
    (whole,) = oxford.joined([{"osm": "oxford-test", "parts": ["w1", "w2"]}], halves)
    assert whole.shape.geom_type == "Polygon"
    assert place.plane(whole.shape).area == pytest.approx(200, abs=3)


def test_no_spire_stands_before_its_building():
    entries = {e["id"]: e for e in place.content("landmarks")}
    first = {name: min(p[0] for p in entries[name]["phases"]) for name in ("magdalen-tower", "tom-tower", "radcliffe-camera", "nuffield-college")}
    assert first["magdalen-tower"] >= 1492
    assert first["radcliffe-camera"] >= 1737
    assert first["nuffield-college"] >= 1949
    # The gate stood without its tower until 1681.
    (_, until, *_), (since, *_) = entries["tom-tower"]["phases"]
    assert (until, since) == (1681, 1682)


def test_a_lawn_begins_when_its_ground_is_free_and_only_between_buildings():
    geography = {"streets_at": latlon(0, 0)}
    court = Feature("w1", {"landuse": "grass"}, on_globe(shapely.box(0, 0, 40, 20)))
    west, east, old = (shapely.box(-10, 0, -4, 20), 1500, place.NOW), (shapely.box(44, 0, 50, 20), 1600, place.NOW), (shapely.box(10, 5, 20, 15), 1400, 1710)
    (lawn,) = ways.lawns(geography, [court], [west, east, old])
    assert (lawn["from"], lawn["width"], lawn["surface"]) == (1710, 20, "grass")
    assert ways.lawns(geography, [court], [west, east])[0]["from"] == ways.MOWN
    assert ways.lawns(geography, [court], [west]) == []
