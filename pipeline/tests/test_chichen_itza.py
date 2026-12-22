"""Chichen Itza: a plain under a low forest with its sinkholes, villages after the city, and a forest that made room for cattle."""

import numpy as np
import pytest
import shapely

from atlas.derivations import chichen_itza
from atlas.derivations.chichen_itza import fabric, relief, trees
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.tikal import relief as banks


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.CHICHEN_ITZA):
        yield


def surface(shape) -> ground.Ground:
    """A ground whose heights are `shape(x, y)`, in small grids."""
    return ground.Ground(*(np.asarray(shape(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def area(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(*p) for p in ((x, y), (x + side, y), (x + side, y + side), (x, y + side))]


def high(land: ground.Ground, x: float, y: float) -> float:
    return float(land.at(np.array([float(x)]), np.array([float(y)]))[0])


def plain(x, y):
    """A plain 27 metres up under trees of uneven height, a pyramid, and a dry sinkhole 300 metres wide."""
    trees = 4 + 4 * np.sin(x / 90) * np.sin(y / 70)
    return 27 + trees + 24 * (np.hypot(x - 1000, y) < 40) - 12 * (np.hypot(x + 1000, y) < 150)


def test_the_forest_and_the_pyramid_are_taken_off_and_the_sinkhole_stays():
    bare, land = relief.bare(surface(plain))
    assert high(bare, 1000, 0) == pytest.approx(high(bare, 1500, 300), abs=1)
    assert high(bare, 1500, 300) == pytest.approx(27.5, abs=1.5)
    assert high(bare, -1000, 0) < high(bare, 1500, 300) - 5
    level, hollow = relief.sample(land, np.array([1500, -1000]), np.array([300, 0]))
    assert level > 0.95 and hollow < 0.1


def test_a_terrace_rises_over_the_plain_around_it_and_a_cenote_has_cliffs():
    slope = surface(lambda x, y: 27 + x / 1000)
    levels = relief.raised([{"area": area(1000, 0, 200), "rise": 2.0}, {"area": area(-1200, 0, 200), "rise": 2.0}], slope, 27.0)
    assert [entry["height"] for entry in levels] == pytest.approx([3.1, 0.9], abs=0.15)
    out = banks.levelled(slope, levels, [({"dig": 20, "bank": 3.5}, shapely.Point(0, 800).buffer(30))], (0.0, -500.0))
    assert high(out, 1100, 100) == pytest.approx(30.1, abs=0.2) and high(out, 0, 800) == pytest.approx(7, abs=0.3)
    # Ten metres from the edge the ground is back at more than half its height.
    assert high(out, 45, 800) > 24


def test_a_village_has_as_many_houses_as_its_years_say():
    village = {"at": spot(0, 0), "turn": 10, "levels": [[1550, 20], [1800, 100], [1852, 20], [1974, 60], [1976, 0]]}
    houses = fabric.hamlets([village], shapely.box(-20, -400, 20, 400))
    alive = lambda year: sum(b.start <= year < b.end for b in houses)  # noqa: E731
    assert alive(1560) == pytest.approx(22, abs=4) and alive(1800) == pytest.approx(100, abs=3) and alive(1974) == pytest.approx(60, abs=8) and alive(1990) == 0
    assert all(b.end > b.start and not b.shape.intersects(shapely.box(-15, -400, 15, 400)) for b in houses)
    # The town of the conquerors stood for a year and a half, and all its houses with it.
    short = fabric.hamlets([{"at": spot(0, 0), "levels": [[1532, 0], [1533, 40], [1534, 40], [1535, 0]]}], shapely.Point(5000, 5000).buffer(1))
    assert len(short) == 40 and all(b.start <= 1533 and 1534 < b.end <= 1536 for b in short)
    assert len(chichen_itza._before([*houses, *short], [])) == len(houses) + 40


def test_cattle_take_the_place_of_some_trees_for_some_years():
    x, y = (a.ravel() for a in np.meshgrid(np.arange(-3000, 3000, 40.0), np.arange(-3000, 3000, 40.0)))
    stands = np.column_stack([x, y, *np.full((4, len(x)), 9.0), np.full(len(x), -510), np.full(len(x), place.NOW)])
    out = trees.grazed(stands, [{"from": 1585, "to": 1895, "open": 0.6, "area": area(-1000, -1000, 2000)}])

    def standing(half: float, year: int) -> int:
        near = (np.abs(out[:, 0]) < half) & (np.abs(out[:, 1]) < half)
        return int((near & (out[:, trees.START] <= year) & (year < out[:, trees.END])).sum())

    before = standing(950, 1500)
    assert standing(950, 1700) / before == pytest.approx(0.4, abs=0.15) and standing(950, 1950) == before
    assert standing(3000, 1700) - standing(1050, 1700) == standing(3000, 1500) - standing(1050, 1500)


def test_the_stairs_of_the_pyramid_reach_out_on_every_side():
    castillo = {"kind": "kukulkan", "width": 55.3, "height": 24}
    west, south, east, north = landmarks.footprint(castillo, "whole", 0, 0, 0, None).bounds
    assert -west == pytest.approx(east) == pytest.approx(north) == pytest.approx(-south) and 32 < east < 36
    west, south, east, north = landmarks.footprint({**castillo, "single": True}, "whole", 0, 0, 0, None).bounds
    assert south == pytest.approx(-27.65, abs=0.1) and north > 32 and east == pytest.approx(27.65, abs=0.1)
    hall = {"kind": "hypostyle", "width": 76, "depth": 9, "height": 5.5, "patio": [28, 28]}
    assert landmarks.footprint(hall, "whole", 0, 0, 0, None).area == pytest.approx(76 * 9 + 28 * 28, rel=0.02)


def test_the_buildings_hold_one_look_a_year():
    entries = place.content("landmarks")
    assert 100 <= len(entries) <= 150
    for entry in entries:
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b <= c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]


def test_a_terrace_is_paved_in_strips_from_side_to_side():
    corners = np.array(place.rectangle(0, 0, 400, 250, 20).exterior.coords)[:4]
    strips = chichen_itza._strips([{"name": "Terrace", "from": 900, "to": 1150, "area": [spot(*c) for c in corners]}])
    paved = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2, cap_style="flat") for s in strips])
    assert paved.symmetric_difference(shapely.Polygon(corners)).area < 1000 and all(s["width"] <= 23 for s in strips)
