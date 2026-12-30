"""Calakmul: the ground under its forest, the foot of its great pyramid, and buildings that hold one look a year."""

import numpy as np
import pytest
import shapely

from atlas.derivations import calakmul
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.tikal import relief
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.CALAKMUL):
        yield


def test_the_forest_is_taken_off_by_its_own_height():
    def land(x, y):
        return 260 + 40 * np.sin(x / 900) * np.sin(y / 900)

    surface = ground.Ground(*(np.asarray(land(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))
    ridge = np.ones((650, 650), "float32")
    low, high = relief.bare(surface, ridge, calakmul.CANOPY, calakmul.SCRUB), relief.bare(surface, ridge)
    assert np.allclose(low.all - high.all, relief.RIDGE - calakmul.CANOPY, atol=0.01)
    swamp = relief.bare(surface, ridge * 0, calakmul.CANOPY, calakmul.SCRUB)
    assert np.allclose(swamp.all - low.all, calakmul.CANOPY - calakmul.SCRUB, atol=0.01)


def test_the_foot_of_the_great_pyramid_holds_its_stairs():
    shape = {"kind": "triada", "width": 120, "depth": 130, "height": 30, "top": 0.66, "tops": [{"at": [0, -20], "size": [50, 40, 15], "shrine": 5}]}
    west, south, east, north = landmarks.footprint(shape, "whole", 0, 0, 0, None).bounds
    assert east - west == pytest.approx(120, abs=0.5) and south == pytest.approx(-65, abs=0.5) and north > 66
    assert landmarks.top(shape) == pytest.approx(50)


def test_a_house_on_a_wide_terrace_takes_the_land_of_the_terrace():
    west, south, east, north = landmarks.footprint({"kind": "vaulted", "width": 24, "depth": 8, "height": 5, "base": 5, "terrace": [40, 22]}, "whole", 0, 0, 0, None).bounds
    assert east - west == pytest.approx(40, abs=0.5) and south == pytest.approx(-11, abs=0.5) and north == pytest.approx(15, abs=0.5)


def test_the_streams_and_the_road_are_cut_at_the_edge():
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lon, lat = place.to_globe(np.array([-20000.0, 20000.0]), np.array([0.0, 0.0]))
    line = shapely.LineString(np.column_stack([lon, lat]))
    streams = calakmul._streams([Feature("w1", {"waterway": "river"}, line)], window)
    assert streams[0]["surface"] == "water" and np.abs(np.array(streams[0]["points"])).max() <= place.HALF + 0.1
    assert not calakmul._roads([Feature("w1", {"highway": "footway"}, line)], window)


def test_the_buildings_hold_one_look_a_year():
    entries = place.content("landmarks")
    assert 60 <= len(entries) <= 150 and len({e["id"] for e in entries}) == len(entries)
    for entry in entries:
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b == c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]


def test_what_is_estimated_says_so():
    for entry in place.content("landmarks"):
        if entry["evidence"] == "inferred":
            assert "estimate" in entry["text"] or "reconstruction" in entry["text"], entry["id"]
    for row in place.content("population"):
        assert row["kind"] == "estimate" and row["low"] <= row["high"]


def test_the_city_is_empty_before_the_first_pilgrims():
    for ring in place.content("geography")["settled"]:
        year, share = ring["levels"][-1]
        assert place.year(year) <= 1000 and share == 0
