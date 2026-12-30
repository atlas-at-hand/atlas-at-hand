"""Novgorod: the fenced homesteads of the old town, the houses of the regular one, and the ditches outside the ramparts."""

import numpy as np
import pytest
import shapely

from atlas.derivations import novgorod
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.novgorod import fabric
from atlas.derivations.st_petersburg.waters import Dry
from atlas.importers.osm import Feature

FENCES = fabric.FENCE


@pytest.fixture(autouse=True)
def town():
    with place.visit(place.NOVGOROD):
        yield


def _globe(*points: tuple[float, float]) -> list[list[float]]:
    return [list(place.to_globe(x, y))[::-1] for x, y in points]


def _square(half: float) -> list[list[float]]:
    return _globe((-half, -half), (half, -half), (half, half), (-half, half))


def _geography(**changes) -> dict:
    return {"streets": [{"points": _globe((-300, 0), (300, 0)), "width": 6}], "sides": [_square(200)], "large": [], "cleared": [], "fires": [],
            "town": [{"year": 950, "areas": [_square(400)]}], "lived": [[900, 1.0], [1600, 1.0], [1620, 0.1], [1800, 0.4]], "opened": [],
            "growth": [{"year": 1790, "areas": [_square(200)]}, {"year": 1965, "areas": [_square(2000)]}], **changes}


def _dry() -> Dry:
    return Dry(Waters(shapely.Polygon(), [(place.NOW, shapely.Polygon())]))


def test_a_homestead_keeps_its_houses_inside_its_fence():
    houses = fabric.homesteads(_geography(), shapely.Polygon(), _dry())
    then = [b for b in houses if b.start <= 1300 < b.end]
    fences = [b for b in then if b.height == FENCES]
    inside = [b for b in then if b.height != FENCES]
    assert len(fences) > 60 and len(inside) > 2 * len(fences)
    yards = shapely.union_all([shapely.Polygon(b.shape.exterior) for b in fences])
    assert all(yards.contains(b.shape) for b in inside)
    # Nobody builds on the street.
    street = place.line(_geography()["streets"][0]["points"]).buffer(3)
    assert not any(street.intersects(b.shape) for b in then)


def test_the_town_empties_and_ends_with_the_regular_plan():
    houses = fabric.homesteads(_geography(), shapely.Polygon(), _dry())
    count = {year: sum(b.start <= year < b.end and b.height == FENCES for b in houses) for year in (1300, 1630, 1760, 1830)}
    assert count[1300] > 5 * count[1630] > 0
    assert count[1760] > count[1630]
    assert count[1830] == 0


def test_a_fire_takes_the_houses_and_leaves_the_plots():
    fire = {"year": 1211, "until": 1215, "rebuilt": 1.0, "burned": 1.0, "area": _square(400)}
    houses = [b for b in fabric.homesteads(_geography(fires=[fire]), shapely.Polygon(), _dry()) if b.start < 1205]
    dwellings = [b for b in houses if b.height != FENCES and b.end > 1205]
    assert dwellings and all(b.end == 1211 for b in dwellings)
    assert any(b.height == FENCES and b.end > 1300 for b in houses)


def test_the_regular_town_has_a_house_or_none_on_each_lot_in_every_year():
    roads = [Feature("w1", {"highway": "residential"}, shapely.LineString([place.to_globe(-300, 0), place.to_globe(300, 0)]))]
    houses, _ = fabric.lined(roads, _geography(), shapely.Polygon(), shapely.Polygon(), _dry())
    assert houses
    # The fields around the town are built on after the war, in the houses of today's map.
    assert max(np.hypot(*b.shape.centroid.coords[0]) for b in houses) < 330
    for year in (1850, 1930, 2000):
        now = [b.shape for b in houses if b.start <= year < b.end]
        assert now and sum(s.area for s in now) - shapely.union_all(now).area < 1


def test_the_ditch_lies_outside_the_town():
    for x in (-1100.0, 1200.0):
        for points in ([[x, 700, 0], [x, 800, 0], [x, 900, 0]], [[x, 900, 0], [x, 800, 0], [x, 700, 0]]):
            line = {"points": points, "ditch": [1, 10, 3]}
            novgorod._outward(line)
            (ax, ay), (bx, by) = points[0][:2], points[1][:2]
            along = np.array([bx - ax, by - ay]) / 100
            # The side is to the right of the line where it is 1.
            right = np.array([along[1], -along[0]]) * line["ditch"][0]
            assert right[0] * x > 0


def test_the_content_names_each_age():
    geography = place.content("geography")
    assert [entry["year"] for entry in geography["growth"]] == sorted(entry["year"] for entry in geography["growth"])
    stages = place.content("stages")
    assert len(stages) == 33 and stages[0]["year"] == 750
