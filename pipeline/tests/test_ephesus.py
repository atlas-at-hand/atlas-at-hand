"""What Ephesus has that other cities do not: a river that carried its shore from the inner valley past the city, a harbour that
men kept open behind that shore, and landmarks in storeys of columns, along a way of tombs and under six domes."""

import numpy as np
import pytest
import shapely

from atlas.derivations import ephesus
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.ephesus import fabric, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.EPHESUS):
        yield


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return height(x, y).astype(float)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 512))


def test_the_bay_shrinks_and_the_hills_stay_dry():
    # A plain at 1 metre with a hill in it.
    heights = _ground(lambda x, y: np.where(np.hypot(x + 1000, y - 4000) < 500, 40.0, 1.0))
    bays = water.bay(place.content("geography"), heights)
    assert [until for until, _ in bays] == sorted({until for until, _ in bays})
    # The first shore is older than the largest reach of the sea.
    areas = [shape.area for _, shape in bays[1:]]
    assert areas == sorted(areas, reverse=True)
    assert not any(shape.intersects(shapely.Point(-1000, 4000).buffer(300)) for _, shape in bays)


def test_the_sea_leaves_the_temple_first_and_the_city_later():
    fronts = {place.year(age["until"]): place.line(age["front"]) for age in place.content("geography")["bay"]}
    across = shapely.LineString([(-13000, 1700), (13000, 1700)])
    west = {until: shapely.bounds(line.intersection(across))[2] for until, line in fronts.items()}
    assert west[place.year("700 BCE")] > 1500 and west[place.year("1 BCE")] < 0 and west[1500] < -4000


def test_the_harbour_reaches_the_sea_until_reeds_close_it():
    geography = place.content("geography")
    basin = Feature(geography["harbour"]["osm"], {"natural": "wetland"}, shapely.Polygon([place.to_globe(x, y) for x, y in ((-900, 900), (-300, 900), (-300, 1200), (-900, 1200))]))
    shape, closed = water.harbour(geography, [basin])
    assert closed == 950 and shape.bounds[0] < -3000
    with pytest.raises(ValueError, match=geography["harbour"]["osm"]):
        water.harbour(geography, [])


def test_the_towns_start_with_the_first_farmers_and_are_split_at_lysimachus():
    towns = place.content("geography")["towns"]
    assert min(place.year(t["levels"][0][0]) for t in towns) <= place.EPHESUS.first
    assert fabric.SPLIT == place.year("292 BCE")


def test_the_landmarks_that_ephesus_brought_take_their_land():
    tombs = {"kind": "necropolis", "length": 200, "gap": 40, "height": 5, "rows": 1}
    land = landmarks.footprint(tombs, "whole", 0, 0, 0, None)
    assert land.geom_type == "MultiPolygon" and not land.contains(shapely.Point(0, 0))
    assert {"aedicula", "necropolis", "crossdomes"} <= landmarks.KINDS and "necropolis" not in landmarks.LEVEL


def test_the_city_s_names_and_its_oldest_cover_reach_its_first_years():
    assert [n["until"] for n in ephesus.NAMES] == sorted(n["until"] for n in ephesus.NAMES)
    first, step = ephesus.OLD_YEARS
    assert first < place.EPHESUS.first and first + 254 * step >= ephesus.LATER
