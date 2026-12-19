"""Quito: the ground pressed into the heights the map holds, the ravines closed until filled, and the waters of each age."""

import numpy as np
import pytest
import shapely

from atlas.derivations import quito
from atlas.derivations.city import ground, place
from atlas.derivations.quito import fabric, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.QUITO):
        yield


def test_the_ground_fits_the_heights_and_keeps_its_order():
    heights = np.linspace(2000, 4800, 400)
    grid = np.tile(heights, (4, 1))
    squeezed = quito.squeezed(ground.Ground(grid, grid)).all[0]
    low = place.QUITO.low
    assert np.all(np.diff(squeezed) > 0), "higher ground stays higher"
    assert squeezed.min() > low and squeezed.max() < low + 1310
    middle = (heights >= quito.FLOOR) & (heights <= quito.CEILING)
    assert np.allclose(squeezed[middle], heights[middle]), "the city's own heights are kept"
    assert squeezed[-1] == pytest.approx(low + 1300, abs=60), "Pichincha's summits stand near the top"


def test_a_ravine_keeps_its_bed_free_until_it_is_filled():
    geography = {"ravines": [{"name": "Test", "points": [[-0.2201, -78.5200], [-0.2201, -78.5050]], "width": 30, "filled": 1922}]}
    middle = shapely.Point(place.spot([-0.2201, -78.5124]))
    assert fabric.ravines(geography, 1900).contains(middle)
    assert fabric.ravines(geography, 1922).is_empty


@pytest.mark.parametrize(("style", "start"), [("core", 1600), ("barrio", 1700), ("village", 1800), ("core", 1950)])
def test_the_spanish_town_builds_houses_around_patios_under_tiles(style, start):
    rng = np.random.default_rng(4)
    made = [fabric.house(style, shapely.box(0, 0, 14, 18), start, start + 100, rng, 7) for _ in range(30)]
    assert {b.kind for b in made} <= {"courtyard", "plastered", "hut"}
    assert all(2.5 < b.height < 12 for b in made)


def test_the_waters_keep_the_river_before_the_ponds_and_each_reservoir_after_its_year():
    lon, lat = place.QUITO.lon, place.QUITO.lat
    river = Feature("w1", {"waterway": "river", "name": "Río Machángara"}, shapely.LineString([(lon - 0.02, lat - 0.02), (lon + 0.02, lat - 0.02)]))
    pond = Feature("w2", {"natural": "water"}, shapely.box(lon - 0.01, lat + 0.02, lon - 0.0095, lat + 0.0205))
    lake = Feature("w3", {"natural": "water"}, shapely.box(lon + 0.01, lat + 0.04, lon + 0.02, lat + 0.05))
    wrong = Feature("w1384196346", {"natural": "water"}, shapely.box(lon + 0.03, lat, lon + 0.04, lat + 0.01))
    features = [river, pond, lake, wrong]
    now = waters.today(features)
    bed = waters.machangara(features)
    assert bed.area == pytest.approx(waters.MACHANGARA * place.plane(river.shape).length, rel=0.01)
    assert not now.intersects(place.plane(wrong.shape).buffer(-1)), "the path that OpenStreetMap marks as water is land"
    found = waters.waters({"dug": [{"osm": "w3", "from": 1957}]}, features, now)
    assert [until for until, _ in found.ages] == [1957, waters.PONDS]
    assert all(water.area == pytest.approx(bed.area, rel=0.01) for _, water in found.ages), "the river alone before the ponds"
    assert found.today.contains(place.plane(lake.shape).centroid)
