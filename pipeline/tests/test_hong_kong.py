"""What Hong Kong has that no other city has: a sea that is filled piece by piece, houses that wait for their ground, and the Walled City."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.hong_kong import fabric, harbour, trees
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HONG_KONG):
        yield


def filled(name: str, box: shapely.Polygon, last: str | None) -> Feature:
    """A piece of sea as OpenHistoricalMap has it, `last` being the year in which it was still water."""
    tags = {"natural": "bay", "name": name} | ({"end_date": last} if last else {})
    return Feature(name, tags, shapely.Polygon([place.to_globe(x, y) for x, y in box.exterior.coords]))


SEA = shapely.box(0, 0, 1000, 1000)
WRITTEN = {"ages": [1841, 1904, 1997], "islands": [], "instead": [], "leave": [], "made": {}, "more": [], "lakes": []}


def shore(*pieces: Feature) -> harbour.Harbour:
    return harbour.harbour(SEA, pieces, [], WRITTEN)


def test_a_piece_of_the_sea_is_water_until_the_age_in_which_it_was_filled():
    made = shore(filled("praya", shapely.box(-100, 0, 0, 1000), "1904"), filled("phase one", shapely.box(-50, 1000, 1000, 1100), "1997"))
    on_praya, on_phase = shapely.Point(-60, 500), shapely.Point(500, 1050)
    assert made.before(1850).contains(on_praya) and made.before(1850).contains(on_phase)
    assert not made.before(1990).contains(on_praya) and made.before(1990).contains(on_phase)
    assert not made.today.contains(on_praya) and not made.today.contains(on_phase)


def test_a_thread_of_land_between_two_pieces_is_water_but_a_real_strip_is_not():
    made = shore(filled("one", shapely.box(-100, 0, 0, 480), "1904"), filled("two", shapely.box(-100, 490, 0, 1000), "1904"))
    assert made.before(1850).contains(shapely.Point(-50, 485))
    apart = shore(filled("one", shapely.box(-100, 0, 0, 400), "1904"), filled("two", shapely.box(-100, 490, 0, 1000), "1904"))
    assert not apart.before(1850).contains(shapely.Point(-50, 445))


def test_a_house_on_new_land_waits_for_the_land():
    made = shore(filled("praya", shapely.box(-100, 0, 0, 1000), "1904"))
    won, old, afloat = (Building(shapely.box(x, 500, x + 10, 510), "shikumen", 7, 1880, 1950) for x in (-60, -300, 400))
    houses = fabric.dry([won, old, afloat], made)
    assert [(b.shape.bounds[0], b.end) for b in houses] == [(-60, 1950), (-300, 1950)]
    assert houses[0].start > 1900 and houses[1].start == 1880


def test_a_tree_on_new_land_waits_for_the_land():
    made = shore(filled("praya", shapely.box(-100, 0, 0, 1000), "1904"))
    planted = np.array([[-60, 500, 9, 0, 1880, 2026], [-300, 500, 9, 0, 1880, 2026], [-60, 500, 9, 0, 1800, 1890]], float)
    assert trees.dry(planted, made, (2004, shapely.box(-900, 0, -800, 100)))[:, [0, 4]].tolist() == [[-60, 1905], [-300, 1880]]


def test_a_walled_village_stands_in_rows_inside_its_wall():
    entry = next(v for v in place.content("geography")["villages"] if v["name"] == "Nga Tsin Wai")
    houses = [b for b in fabric._in_rows(entry, np.random.default_rng(1)) if b.start <= 1800 < b.end]
    assert 60 < len(houses) < 130
    inside = place.area(entry["rows"]).buffer(0.5)
    assert all(inside.contains(b.shape) for b in houses)
    assert shapely.union_all([b.shape for b in houses]).area == pytest.approx(sum(b.shape.area for b in houses), rel=0.01)


def test_the_walled_city_grows_tall_and_is_gone_in_1994():
    rng = np.random.default_rng(1)
    made = [b for _ in range(60) for b in fabric._walled(shapely.box(0, 0, 9, 9), 1952, 1994, rng, 1)]
    assert {b.end for b in made if b.height > 20} == {1993, 1994}
    assert max(b.height for b in made if b.start < 1960) <= 12
    assert 25 < max(b.height for b in made) < 42


def test_shophouses_grow_with_the_years():
    rng = np.random.default_rng(1)
    heights = {year: np.mean([fabric.storeys(year, rng) for _ in range(50)]) for year in (1700, 1850, 1890, 1920, 1960)}
    assert heights[1700] == pytest.approx(heights[1850], abs=0.3)
    assert heights[1850] < heights[1890] < heights[1920] < heights[1960]


def test_a_resettlement_estate_is_made_of_slabs_of_seven_storeys():
    quarter = Quarter("Estate", shapely.box(0, 0, 220, 160), np.array([1953, 1955, 1975, 1980]), np.array([0.0, 1, 1, 0]), 700)
    slabs = fabric.blocks(quarter, shapely.Polygon(), np.random.default_rng(1))
    assert len(slabs) > 6 and all(b.height == fabric.SEVEN and 1953 <= b.start < b.end <= place.NOW for b in slabs)
    assert shapely.union_all([b.shape for b in slabs]).area == pytest.approx(sum(b.shape.area for b in slabs))


def test_the_huts_of_shek_kip_mei_stand_until_the_fire_of_christmas_1953():
    geography = place.content("geography")
    entry = next(e for e in geography["towns"] if e["name"] == "The huts of Shek Kip Mei")
    huts = fabric.towns(geography | {"towns": [entry]}, [], shapely.Polygon())
    assert sum(b.start <= 1953 < b.end for b in huts) > 500 and max(b.end for b in huts) == 1954
