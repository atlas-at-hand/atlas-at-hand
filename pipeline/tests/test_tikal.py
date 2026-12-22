"""Tikal: the ground under a closed forest, house groups on dry land, and a forest that is cut and comes back."""

import numpy as np
import pytest
import shapely

from atlas.derivations import tikal
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.tikal import fabric, relief, trees


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.TIKAL):
        yield


def surface(shape) -> ground.Ground:
    """A ground whose heights are `shape(x, y)`, in small grids."""
    return ground.Ground(*(np.asarray(shape(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def area(x: float, y: float, side: float) -> list[list[float]]:
    lon, lat = place.to_globe(*np.array([[x, y], [x + side, y], [x + side, y + side], [x, y + side]], float).T)
    return [[float(b), float(a)] for a, b in zip(lon, lat, strict=True)]


def rolling(x, y):
    """Ridges in the west, and a flat swamp in the east."""
    return 250 + np.where(x < 0, 20 * np.sin(x / 300) * np.sin(y / 300), 0)


def test_the_swamps_are_flat_and_the_forest_on_the_ridges_is_taken_off():
    top = surface(rolling)
    land = relief.dry(top)
    ridge, swamp = relief.sample(land, np.array([-6000, 6000]), np.array([0, 0]))
    assert ridge > 0.95 and swamp < 0.05
    bare = relief.bare(top, land)
    x, y = np.meshgrid(np.linspace(-9000, -4000, 60), np.linspace(-4000, 4000, 60))
    assert np.median(top.at(x.ravel(), y.ravel()) - bare.at(x.ravel(), y.ravel())) == pytest.approx(relief.RIDGE, abs=1.5)
    assert float(np.median(top.at(np.array([6000.0]), np.array([0.0])) - bare.at(np.array([6000.0]), np.array([0.0])))) == pytest.approx(relief.SWAMP, abs=1)


def test_a_level_is_set_against_the_plaza_and_a_reservoir_is_dug():
    flat = surface(lambda x, y: np.full_like(x, 260.0))
    pool = shapely.box(400, 0, 500, 100)
    out = relief.levelled(flat, [{"area": area(-200, 0, 100), "height": 12}], [({"dig": 5}, pool)], (0.0, -500.0))
    at = lambda x, y: float(out.at(np.array([float(x)]), np.array([float(y)]))[0])  # noqa: E731
    assert at(-150, 50) == pytest.approx(272, abs=0.1)
    assert at(450, 50) == pytest.approx(255, abs=0.1)
    assert at(0, -500) == pytest.approx(260, abs=0.1) and at(-150, 400) == pytest.approx(260, abs=0.1)


def test_house_groups_stand_on_dry_land_and_come_and_go_with_the_city():
    rings = [{"until": 3000, "groups": 40, "stone": 0.2, "levels": [["1000 BCE", 0.0], [250, 0.5], [800, 1.0], [830, 1.0], [950, 0.0]]}]
    top = surface(rolling)
    houses, lived = fabric.houses({"settled": rings}, relief.dry(top), top, shapely.box(-600, -600, 0, 600))
    x, y = np.array([b.shape.centroid.coords[0] for b in houses]).T
    assert (x < 400).all() and not ((x > -590) & (x < -10) & (np.abs(y) < 590)).any()
    alive = lambda year: sum(b.start <= year < b.end for b in houses)  # noqa: E731
    assert alive(-900) < alive(250) < alive(800) and alive(1000) == 0
    assert alive(250) / alive(810) == pytest.approx(0.5, abs=0.12)
    # Two to five houses around a court.
    assert 2 <= alive(820) / len(lived) <= 5
    assert all(b.end > b.start for b in houses)
    assert {b.kind for b in houses} == {"kayabuki", "adobe"}


CLEARING = {"years": ["1000 BCE", 250, 830], "shares": [{"at": 0, "cut": [0.0, 0.5, 1.0]}, {"at": 13000, "cut": [0.0, 0.1, 0.4]}], "back": [870, 960, 1080]}


def test_the_forest_is_cut_first_near_the_centre():
    ranks = np.linspace(0.001, 0.999, 500)
    near, far = (trees.cut(CLEARING, np.full(500, float(x)), np.zeros(500), ranks) for x in (0, 13000))
    assert np.isfinite(near).mean() > 0.99 and np.isfinite(far).mean() == pytest.approx(0.4, abs=0.02)
    assert (np.diff(near[np.isfinite(near)]) >= 0).all() and (near <= 250).mean() == pytest.approx(0.5, abs=0.02)


def test_the_forest_comes_back_after_the_city_and_keeps_off_what_is_there():
    land = np.ones((650, 650))
    house = Building(shapely.box(-1500, -1500, -1300, -1300), "kayabuki", 3, 200, 900)
    camp = Building(shapely.box(1300, 1300, 1500, 1500), "jutaku", 3, 1956, place.NOW)
    pond = shapely.box(1300, -1500, 1500, -1300)
    stands = trees.forest({"clearing": CLEARING}, land, [house, camp], [], pond, [])

    def standing(x: float, y: float, year: int) -> int:
        """How many trees stand within 50 metres of a place."""
        side = stands[:, 5]
        close = stands[(np.abs(stands[:, 0] - x) < 90) & (np.abs(stands[:, 1] - y) < 90) & (stands[:, 6] <= year) & (year < stands[:, 7]) & (side > 0)]
        spots = [(s[0] + trees.ORDER[k, 0] * s[5] / trees.STAND, s[1] + trees.ORDER[k, 1] * s[5] / trees.STAND) for s in close for k in range(16) if int(s[4]) >> k & 1]
        return sum(abs(a - x) < 50 and abs(b - y) < 50 for a, b in spots)

    assert standing(-1400, -1400, -900) > 0 and standing(-1400, -1400, 500) == 0 and standing(-1400, -1400, 1300) > 0
    assert standing(1400, 1400, 1300) > 0 and standing(1400, 1400, 2000) == 0
    assert standing(1400, -1400, 1300) == 0
    count = lambda year: ((stands[:, 6] <= year) & (year < stands[:, 7])).sum()  # noqa: E731
    assert count(830) < 0.8 * count(-990) and count(1300) == pytest.approx(count(-990), rel=0.1)


def test_plazas_and_causeways_are_floors_of_plaster_on_level_ground():
    corners = np.array(place.rectangle(0, 0, 100, 60, 10).exterior.coords)[:4]
    causeway = {"name": "Causeway", "from": 700, "to": 950, "width": 24, "points": [spot(500, 0), spot(700, 0)]}
    way, plaza = tikal._floors({"causeways": [causeway], "plazas": [{"name": "Plaza", "from": 1, "to": 950, "area": [spot(*c) for c in corners]}]})
    assert way["surface"] == plaza["surface"] == "plaster"
    assert plaza["width"] == pytest.approx(60, abs=0.5) and place.line(plaza["points"]).length == pytest.approx(100, abs=0.5)
    # A causeway along a slope is level from side to side, and the ground on a plaza is left alone.
    slope = surface(lambda x, y: 200 + x * 0.05 + y * 0.05)
    beds = tikal._beds([causeway], slope, shapely.box(400, -50, 545, 50))
    assert len(beds) == 15
    out = ground.levelled(slope, beds, margin=5.0)
    left, right = out.at(np.array([650.0, 650.0]), np.array([-10.0, 10.0]))
    assert left == pytest.approx(right, abs=0.2) and left == pytest.approx(232.5, abs=0.6)


def test_the_stair_of_a_temple_reaches_out_of_its_front():
    shape = {"kind": "peten", "width": 34, "depth": 30, "height": 30.5, "stair": 9}
    west, south, east, north = landmarks.footprint(shape, "whole", 0, 0, 0, None).bounds
    assert east - west == pytest.approx(34, abs=1) and north > 17 and south == pytest.approx(-15, abs=1)


def test_the_kings_buildings_hold_one_look_a_year():
    entries = place.content("landmarks")
    assert 100 <= len(entries) <= 150
    for entry in entries:
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b <= c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]
