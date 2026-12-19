"""Kaifeng: the water of each age, with the floods that buried the city."""

import shapely

from atlas.derivations.city import place
from atlas.derivations.kaifeng import waters


def test_a_flood_covers_the_city_only_in_its_years_and_a_canal_only_while_it_runs():
    with place.visit(place.KAIFENG):
        square = lambda x0, y0, x1, y1: [list(place.to_globe(x, y))[::-1] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]  # noqa: E731
        lake = shapely.box(2000, 2000, 2300, 2300)
        geography = {"waters": {"others": 1950, "entries": [
            {"name": "Canal", "from": 605, "to": 1300, "width": 40, "silt": True, "points": [list(place.to_globe(-3000, 0))[::-1], list(place.to_globe(3000, 0))[::-1]]},
            {"name": "Flood", "from": 1642, "to": 1643, "flood": True, "area": square(-5000, -5000, 5000, 5000), "dry": [square(-100, 500, 100, 700)]},
        ]}}
        ages = waters.waters([], geography, [lake])
        canal, city, mound, park = shapely.Point(0, 0), shapely.Point(0, -2000), shapely.Point(0, 600), shapely.Point(2150, 2150)
        assert ages.years == [605, 1300, 1642, 1643, 1950]
        assert [ages.before(y + 1).contains(canal) for y in (600, 1000, 1500)] == [False, True, False]
        # The map shows a picture in the years before its `until`.
        assert [ages.before(y + 1).contains(city) for y in (1641, 1642, 1643)] == [False, True, False]
        assert not ages.before(1643).contains(mound)
        assert not ages.before(1900).contains(park) and ages.today.contains(park)
        assert waters.flood(1643) and not waters.flood(1642)
        assert shapely.union_all(waters.SILT).contains(canal)
