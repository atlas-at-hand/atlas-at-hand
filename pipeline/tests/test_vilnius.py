"""Vilnius: the small sheds and summer houses far out are left out, and every landmark lies on the city's ground."""

import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.vilnius import modern
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def city():
    with place.visit(place.VILNIUS):
        yield


def square(lat: float, lon: float, side: float) -> shapely.Polygon:
    """A square of `side` metres around a place, in longitude and latitude."""
    d_lat, d_lon = side / 2 / 111_320, side / 2 / (111_320 * 0.578)
    return shapely.box(lon - d_lon, lat - d_lat, lon + d_lon, lat + d_lat)


def test_small_houses_are_kept_near_the_middle_and_left_out_far_from_it():
    near, far = (54.6810, 25.2875), (54.7300, 25.2875)
    features = [
        Feature("w1", {"building": "house"}, square(*near, 7)),
        Feature("w2", {"building": "house"}, square(*far, 7)),
        Feature("w3", {"building": "house"}, square(*far, 9)),
        Feature("w4", {"building": "shed"}, square(*near, 9)),
    ]
    kept = {o.name.split(".")[0] for o in modern.outlines(features, set())}
    assert kept == {"w1", "w3"}


def test_every_landmark_lies_inside_the_square():
    for entry in place.content("landmarks"):
        if "at" in entry:
            x, y = place.spot(entry["at"])
            assert max(abs(x), abs(y)) < place.HALF, entry["id"]
