"""Carthage and Tunis: the water of each age."""

import shapely

from atlas.derivations.city import place
from atlas.derivations.tunis import waters


def test_the_harbours_are_land_before_they_are_dug_and_the_lake_water_before_it_is_filled():
    with place.visit(place.TUNIS):
        # Today's water: a lake west of x = 0 and a harbour basin in the east.
        today = shapely.union_all([shapely.box(-3000, -1000, 0, 1000), shapely.box(2000, -100, 2200, 100)])
        lake_shore, harbour = shapely.Point(200, 0), shapely.Point(2100, 0)
        square = lambda x0, x1: [list(place.to_globe(x, y))[::-1] for x, y in ((x0, -1000), (x1, -1000), (x1, 1000), (x0, 1000))]  # noqa: E731
        geography = {"fills": [{"year": 1893, "area": square(0, 500)}], "dug": [{"year": "200 BCE", "area": square(1990, 2210)}]}
        ages = waters.ages(geography, today)
        assert ages.years == [-200, 1892]
        assert [(ages.before(y).contains(lake_shore), ages.before(y).contains(harbour)) for y in (-300, 1000)] == [(True, False), (True, True)]
        assert not ages.today.contains(lake_shore)
