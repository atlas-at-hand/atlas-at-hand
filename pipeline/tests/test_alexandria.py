"""Alexandria's water of each age, its street grid and its houses before today's."""

import numpy as np
import shapely

from atlas.derivations.alexandria import fabric, waters
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building


def square(x, y, side):
    return shapely.box(x - side / 2, y - side / 2, x + side / 2, y + side / 2)


def latlon(shape):
    lon, lat = place.to_globe(*np.array(shape.exterior.coords).T)
    return [[float(a), float(b)] for a, b in zip(lat, lon, strict=True)]


def test_changes_add_water_while_it_is_water_and_take_it_while_it_is_land():
    with place.visit(place.ALEXANDRIA):
        sea = shapely.box(-13_000, 0, 13_000, 13_000)
        bay, silt = square(0, -500, 600), square(0, -500, 200)
        entries = [{"area": latlon(bay), "water": [["1000 BCE", 1400]]}, {"area": latlon(silt), "land": [[900, 1400]]}]
        changes = waters.Changes(sea, entries)
        assert changes.water(500).contains(square(0, -500, 590))
        # The later change wins: the silt is land in the bay from 900 on.
        assert not changes.water(1000).contains(silt.centroid) and changes.water(1000).contains(shapely.Point(0, -750))
        # Outside their years they do nothing, so today's water comes back.
        assert changes.water(1500).equals_exact(sea.buffer(3).buffer(-3), 1)
        assert changes.years == [900, 1400]
        assert changes.sunk().is_empty


def test_the_ages_end_as_todays_water_and_the_city_stood_on_land():
    """After the last change the water is today's again, and no landmark stands in the water that the changes add in its years."""
    with place.visit(place.ALEXANDRIA):
        geography = place.content("geography")
        sea = shapely.Polygon()
        changes = waters.Changes(sea, geography["shores"])
        last = changes.years[-1]
        assert last == 2020 and changes.water(last).is_empty
        ages = waters.Waters(sea, [(until, changes.water(until - 1)) for until in changes.years])
        wet = waters.Wet(ages)
        for entry in place.content("landmarks"):
            if "at" not in entry or entry["id"] in ("pharos", "qaitbay", "colossus-king", "colossus-queen"):
                continue
            x, y = place.spot(entry["at"])
            for start, end, *_ in entry["phases"]:
                for a, b in wet.at(np.array([[x, y]]))[0]:
                    assert not (a < place.year(end) and place.year(start) < b), (entry["id"], start, end, a, b)


def test_buildings_leave_the_years_in_which_their_ground_was_water():
    with place.visit(place.ALEXANDRIA):
        lake = square(0, 0, 400)
        wet = waters.Wet(waters.Waters(shapely.Polygon(), [(1550, lake), (1801, shapely.Polygon()), (1960, lake)]))
        old, drained, never = (Building(square(0, 0, 10), "house", 5, start, end) for start, end in ((-300, 1700), (1600, 1900), (1700, 1750)))
        kept = waters.on_land([old, drained, never], wet)
        # One house of the ancient lake shore would stand in water: it begins when the lake dries.
        assert [(b.start, b.end) for b in kept][:1] == [(1550 + old.seed % 12, 1700)]
        assert drained.end == 1801 and never in kept
        assert wet.since(0, 0) == 1960 and wet.dry(0, 0, 1500, 1900) == (1550, 1801)


def test_the_grid_lays_out_lots_along_its_streets():
    with place.visit(place.ALEXANDRIA):
        geography = place.content("geography")
        grid = fabric.Grid(geography["grid"])
        blocks = place.polygons(grid.blocks())
        e = geography["grid"]
        assert len(blocks) == (e["rows"][1] - e["rows"][0]) * (e["columns"][1] - e["columns"][0])
        assert all(abs(b.area - (e["along"] - e["width"] - 2) * (e["across"] - e["width"] - 2)) < 2500 for b in blocks)
        ancient = place.area(geography["walls"][0]["points"])
        houses = fabric.houses(geography, ancient, grid.blocks(), shapely.Polygon())
        # The street ground less its edge, which the lots touch.
        streets = grid.streets().buffer(-1.5)
        inside = [h for h in houses if h.start < 0 and ancient.contains(h.shape.centroid)]
        assert len(inside) > 1000
        assert sum(h.shape.intersects(streets) for h in inside) < len(inside) * 0.01
