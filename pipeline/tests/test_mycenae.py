"""What the plain of Argos has that other cities do not: finer ground away from its middle, hills that keep their height among flat
towns, a gulf that silted up in the north, and towns that burned at different times."""

import numpy as np
import pytest
import shapely

from atlas.derivations import mycenae
from atlas.derivations.city import ground, landmarks, lots, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.mycenae import fabric, modern, relief, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MYCENAE):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [spot(x0, y0), spot(x1, y0), spot(x1, y1), spot(x0, y1)]


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int, middle=(0.0, 0.0)) -> np.ndarray:
        x, y = ground.centres(half, cells, middle)
        return height(x, y).astype(float)
    return ground.Ground(grid(place.HALF, 650), grid(place.INNER, 512, place.MYCENAE.fine), place.MYCENAE.fine)


def test_the_finer_ground_lies_under_mycenae():
    # A hill 60 metres across at the citadel, which only the finer grid holds sharply.
    x0, y0 = place.spot([37.7308, 22.7562])
    fx, fy = place.MYCENAE.fine
    assert max(abs(x0 - fx), abs(y0 - fy)) < place.INNER * 0.9
    heights = _ground(lambda x, y: x * 0.001 + y * 0.002 + 20)
    for x, y in ((x0, y0), (fx + place.INNER + 40, fy), (0, 0), (3500, -9000)):
        assert heights.at(x, y)[0] == pytest.approx(x * 0.001 + y * 0.002 + 20, abs=0.1)
    marked = ground.Ground(heights.all, heights.inner + 5, heights.fine)
    assert marked.at(fx, fy)[0] - heights.at(fx, fy)[0] == pytest.approx(5)
    assert marked.at(0, 0)[0] == heights.at(0, 0)[0]
    # A floor that a landmark levels moves with the finer grid.
    level = ground.levelled(heights, [(shapely.Point(x0, y0).buffer(60), 77.0)])
    assert level.fine == heights.fine and level.at(x0, y0)[0] == pytest.approx(77, abs=0.5)


def test_hills_keep_their_height_and_towns_lose_their_roofs():
    def height(x, y):
        hill = 120 * np.exp(-((x + 300) ** 2 + (y - 8900) ** 2) / (2 * 180**2))
        roofs = 9.0 * ((np.abs(x % 60 - 30) < 12) & (np.abs(y + 1700) < 400) & (np.abs(x + 2600) < 400))
        return 30 + hill + roofs
    surface = _ground(height)
    towns = shapely.box(-3000, -2100, -2200, -1300)
    bare = relief.bare(surface, shapely.box(0, -13000, 1000, -12000), towns)
    assert bare.fine == surface.fine
    assert bare.at(-300, 8900)[0] == pytest.approx(150, abs=2)
    x, y = np.meshgrid(np.arange(-2900, -2300, 20.0), np.arange(-2000, -1400, 20.0))
    assert bare.at(x.ravel(), y.ravel()).mean() < surface.at(x.ravel(), y.ravel()).mean() - 1


def test_the_gulf_shrinks_to_the_south_and_a_dam_moves_a_stream():
    heights = _ground(lambda x, y: np.where(np.hypot(x - 1000, y + 7000) < 300, 30.0, 3.0))
    front = lambda y: [spot(-3900, -9500), spot(-3000, y), spot(3500, y), spot(3700, -9000)]  # noqa: E731
    geography = {
        "bay": [{"until": "2000 BCE", "below": 7, "front": front(-6000)}, {"until": 700, "below": 6, "front": front(-7500)}],
        "fills": [{"until": 1868, "area": ring(3000, -9300, 3300, -9200)}], "rivers_from": {"w1": "1200 BCE"},
        "old_rivers": [{"until": "1200 BCE", "width": 10, "points": [spot(7000, -4600), spot(3000, -5000)]}],
    }
    sea = shapely.box(-3000, -13000, 3000, -9300)
    new_bed = place.line([spot(7000, -4600), spot(7000, -8000)]).buffer(5)
    waters = water.ages(geography, sea, shapely.Polygon(), {"w1": new_bed}, heights)
    assert waters.years == [-1999, -1199, 700, 1868]
    early, middle, late = waters.before(-2500), waters.before(-1500), waters.before(1000)
    shore, hill = shapely.Point(0, -6500), shapely.Point(1000, -7000)
    assert early.contains(shore) and not middle.contains(shore) and not early.contains(hill)
    assert middle.contains(shapely.Point(0, -8000)) and not late.contains(shapely.Point(0, -8000))
    old_bed, moved = shapely.Point(5000, -4800), shapely.Point(7000, -6000)
    assert middle.contains(old_bed) and not middle.contains(moved)
    assert late.contains(moved) and not late.contains(old_bed) and waters.today.contains(moved)
    assert late.contains(shapely.Point(3150, -9250)) and not waters.today.contains(shapely.Point(3150, -9250))


def test_each_town_burns_in_its_own_year():
    def house(x, y, start, end):
        return Building(shapely.box(x, y, x + 9, y + 9), "house", 4, start, end)
    outside, tiryns, argos = house(-500, 8700, -1300, -1229), house(3500, -5700, -1300, -1189), house(-2800, -1700, 1750, 1822)
    assert all(fabric.burned(b) for b in (outside, tiryns, argos))
    # Nafplio was handed over in 1822 and did not burn, and a house that somebody pulled down leaves no heap.
    assert not fabric.burned(house(3300, -9400, 1750, 1822)) and not fabric.burned(house(-2800, -1700, 1500, 1600))
    # A new house on the lot ends the heap.
    heaps = fabric.heaps([argos, house(-2800, -1700, 1829, 2000)])
    assert [h.kind for h in heaps] == ["ruin"] and heaps[0].start == 1822 and heaps[0].end <= 1829


def test_a_bronze_age_quarter_leaves_its_footings_where_it_was_dug():
    geography = {
        "towns": [{"name": "Lower town", "style": "bronze", "exact": True, "lot": 180, "area": ring(-600, 8500, -400, 8700),
                   "levels": [["1400 BCE", 0], ["1380 BCE", 0.9], ["1230 BCE", 0.9], ["1226 BCE", 0]]}],
        "excavated": [{"area": ring(-600, 8500, -500, 8700), "from": 1951}], "streets": [],
    }
    houses = fabric.towns(geography, _ground(lambda x, _: x * 0 + 200))
    footings = [h for h in houses if h.kind == "inca"]
    assert footings and all(h.start == 1951 and h.end == place.NOW and h.shape.centroid.x < -499 for h in footings)
    assert any(h.kind == "ruin" for h in houses)
    assert max(h.end for h in houses if h.kind in ("mudbrick", "adobe")) <= -1229 + 62


def test_the_old_railway_counts_as_one_but_its_sidings_do_not():
    line = shapely.LineString([(22.75, 37.6), (22.76, 37.6)])
    main, siding = Feature("w1", {"railway": "disused"}, line), Feature("w2", {"railway": "disused", "service": "siding"}, line)
    found = mycenae.railway([main, siding])
    assert [f.tags["railway"] for f in found] == ["rail", "disused"] and main.tags["railway"] == "disused"


def test_the_town_middles_have_flats_and_the_fields_do_not():
    assert modern.nearness(shapely.Point(modern.MIDDLES[0])) == 1 and modern.nearness(shapely.Point(1300, 4700)) == 0


def test_the_landmarks_that_mycenae_brought_take_their_land():
    tomb = {"kind": "beehive", "diameter": 14.5, "height": 13.2, "dromos": [6, 36], "door": [2.7, 5.4]}
    # The passage runs out of the front, here to the east.
    west, _, east, _ = landmarks.footprint(tomb, "whole", 0, 0, 90, None).bounds
    assert east > 36 and west > -15
    assert {"beehive", "liongate", "shaftgraves", "palatial", "postern", "rundbau"} <= landmarks.KINDS


def test_towns_grow_outward_and_the_oldest_cover_reaches_the_first_ones():
    later = place.content("geography")["later"]
    years = [year for year, _ in lots.outlines(later)]
    assert years == sorted(years)
    first, step = mycenae.OLD_YEARS
    assert first + 254 * step >= mycenae.LATER and [n["until"] for n in mycenae.NAMES] == sorted(n["until"] for n in mycenae.NAMES)
