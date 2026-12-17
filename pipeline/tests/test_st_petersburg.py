"""St Petersburg: its water through time, what may stand on it, and the satellites' tiles on both sides of the city."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import built, landmarks, place
from atlas.derivations.st_petersburg import trees, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def petersburg():
    with place.visit(place.ST_PETERSBURG):
        yield


def _globe(shape: shapely.Geometry) -> shapely.Geometry:
    return shapely.transform(shape, lambda xy: np.column_stack(place.to_globe(xy[:, 0], xy[:, 1])))


def _area(box: tuple[float, float, float, float]) -> list[list[float]]:
    lon, lat = place.to_globe(np.array([box[0], box[2], box[2], box[0]]), np.array([box[1], box[1], box[3], box[3]]))
    return [[float(a), float(b)] for a, b in zip(lat, lon, strict=True)]


def test_water_is_won_dug_and_lost_in_its_years():
    river = shapely.box(-2000, -100, 2000, 100)
    canal = shapely.box(-20, 100, 20, 800)
    whole = shapely.union_all([river, canal])
    features = [Feature("w1", {"natural": "water", "name": "Канал"}, _globe(canal))]
    geography = {
        "fills": [{"year": 1885, "areas": [_area((500, -400, 1500, -100))]}],
        "dug": [{"from": 1720, "osm": ["Канал"]}],
        "lost": [{"from": 1721, "to": 1892, "areas": [_area((-1500, 100, -1460, 900))]}],
        "ponds": {"from": 1760, "smaller": 100_000},
    }
    ages = waters.waters(geography, features, whole, [])
    at = {"won": shapely.Point(1000, -250), "canal": shapely.Point(0, 500), "lost": shapely.Point(-1480, 500)}
    wet = {year: {name: ages.before(year).contains(p) for name, p in at.items()} for year in (1700, 1730, 1800, 1900, 2000)}
    assert wet[1700] == {"won": True, "canal": False, "lost": False}
    assert wet[1730] == {"won": True, "canal": True, "lost": True}
    assert wet[1900] == {"won": False, "canal": True, "lost": False}
    assert wet[2000] == {"won": False, "canal": True, "lost": False}
    dry = waters.Dry(ages)
    assert dry.many(np.array([[1000, -250], [-1480, 500], [0, -2000]])).tolist() == [1885, 1892, -9999]


def test_a_tree_waits_until_its_ground_is_land():
    ages = waters.waters({"fills": [{"year": 1980, "areas": [_area((0, 0, 500, 500))]}], "dug": [], "lost": [], "ponds": {"from": 1760, "smaller": 1}},
                         [], shapely.box(-500, -500, -400, -400), [])
    planted = np.array([[250, 250, 10, 0, 1000, 2026], [-1000, -1000, 10, 0, 1000, 2026], [260, 260, 10, 0, 1000, 1975]], float)
    left = trees.on_land(planted, waters.Dry(ages))
    assert left[:, 4].tolist() == [1988, 1000]


def test_each_place_reads_the_satellites_tile_that_holds_it(monkeypatch):
    seen = []

    def cells(raster, east, north):
        seen.append((raster, len(east)))
        return np.full(len(east), 1.0 if raster == "R3_C20" else 2.0)

    monkeypatch.setattr(built, "cells", cells)
    # The edge between the two tiles runs through the city at about 30.16 degrees east.
    lon, lat = np.array([30.0, 30.3, 30.31]), np.full(3, 59.94)
    from rasterio.warp import transform

    from atlas.importers import ghsl_built

    east, north = (np.array(v) for v in transform("EPSG:4326", ghsl_built.CRS, lon, lat))
    assert built.by_tile(east, north, lambda tile: tile).tolist() == [1.0, 2.0, 2.0]
    assert sorted(seen) == [("R3_C20", 1), ("R3_C21", 2)]


def test_the_spires_of_a_facade_stand_where_their_places_say():
    x, y = place.spot([59.94, 30.31])
    spire = place.spot([59.9405, 30.31])
    shape = landmarks.placed({"kind": "facade", "height": 20, "colour": "green", "spires": [{"at": [59.9405, 30.31], "side": 8, "height": 30, "top": 70}]}, x, y)
    assert shape["spires"][0]["at"] == [round(spire[0] - x, 1), round(spire[1] - y, 1)]
    assert landmarks.top(shape) >= 70


def test_a_fort_has_solid_bastions_and_an_open_yard():
    # A square of 200 metres with a bastion of 40 metres on each corner.
    square = shapely.box(-100, -100, 100, 100)
    corners = [shapely.box(x - 20, y - 20, x + 20, y + 20) for x in (-110, 110) for y in (-110, 110)]
    trace = shapely.union_all([square, *corners])
    lon, lat = place.to_globe(*np.array(trace.exterior.coords).T)
    shape = landmarks.placed({"kind": "bastions", "height": 8, "rampart": 15, "gorge": 30, "trace": [[b, a] for a, b in zip(lon, lat, strict=True)]}, 0, 0)
    yards = [shapely.Polygon(ring) for ring in shape["core"]]
    assert len(yards) == 1 and yards[0].contains(shapely.Point(0, 0))
    land = landmarks.ramparts(shape, 0, 0)
    # The bastions are solid, the yard is free for houses, and the slopes into it are not.
    assert land.contains(shapely.Point(115, 115)) and not land.intersects(shapely.Point(0, 0))
    assert land.contains(shapely.Point(0, 100 - 15 - 5))
