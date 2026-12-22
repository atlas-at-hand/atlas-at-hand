"""Uxmal: hills that stay when the forest and the pyramids are taken off, several towns, and buildings that hold one look a year."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.tikal import fabric
from atlas.derivations.uxmal import relief


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.UXMAL):
        yield


def surface(shape) -> ground.Ground:
    """A ground whose heights are `shape(x, y)`, in small grids."""
    return ground.Ground(*(np.asarray(shape(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))


def high(land: ground.Ground, x: float, y: float) -> float:
    return float(land.at(np.array([float(x)]), np.array([float(y)]))[0])


def test_the_pyramid_is_taken_off_and_the_hill_stays():
    def land(x, y):
        trees = 4 + 4 * np.sin(x / 40) * np.sin(y / 35)
        hill = 50 * np.exp(-(((x - 8000) / 250) ** 2 + ((y + 8000) / 250) ** 2))
        return 50 + trees + hill + 28 * (np.hypot(x + 1700, y - 1700) < 35)

    bare, dry = relief.bare(surface(land), [shapely.Point(-1700, 1700).buffer(400)])
    assert high(bare, -1700, 1700) == pytest.approx(high(bare, -1700, 0), abs=2.5)
    assert high(bare, 8000, -8000) > high(bare, 8000, 0) + 38
    assert dry.min() == 1


def test_each_town_has_its_houses_around_its_own_middle():
    flat = surface(lambda x, y: np.full_like(x, 50.0))
    town = {"settled": [{"until": 800, "groups": 60, "stone": 0.1, "levels": [[600, 0.0], [900, 1.0], [1000, 0.0]]}]}
    houses, lived = fabric.houses(town, np.ones((650, 650), "float32"), flat, shapely.Point(0, 0).buffer(1), 1, (11000.0, -10700.0))
    x, y = np.array([(a, b) for a, b, *_ in lived]).T
    assert len(lived) > 40 and np.hypot(x - 11000, y + 10700).max() < 800
    assert np.hypot(x.mean() - 11000, y.mean() + 10700) < 120 and all(b.shape.within(shapely.box(-13000, -13000, 13000, 13000)) for b in houses)


def test_the_foot_of_the_new_shapes_holds_their_stairs():
    west, south, east, north = landmarks.footprint({"kind": "adivino", "width": 69, "depth": 49, "height": 28, "temple": 6}, "whole", 0, 0, 0, None).bounds
    assert east - west == pytest.approx(69, abs=0.5) and north > 27 and south < -24
    west, south, east, north = landmarks.footprint({"kind": "range", "width": 80, "depth": 9, "height": 7, "base": 6, "terrace": [92, 22]}, "whole", 0, 0, 0, None).bounds
    assert east - west == pytest.approx(92, abs=0.5) and north > 11 and south == pytest.approx(-11, abs=0.5)
    assert landmarks.footprint({"kind": "chultun", "diameter": 7}, "whole", 0, 0, 0, None).area == pytest.approx(38, abs=2)


def test_the_buildings_hold_one_look_a_year():
    entries = place.content("landmarks")
    assert 100 <= len(entries) <= 150
    for entry in entries:
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b <= c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]


def test_what_is_estimated_says_so():
    entries = place.content("landmarks")
    for entry in entries:
        if entry["id"].startswith("chultun-"):
            assert "estimate" in entry["text"], entry["id"]
    # No water stands in the aguadas today, because they were drained.
    assert all(place.year(w["to"]) < 1900 for w in place.content("geography")["waters"]["entries"])
