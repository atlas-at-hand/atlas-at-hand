"""What Thessaloniki has that other cities do not: a dug harbour that silts up, a fire after which nothing is built for years
where houses stood, and a graveyard of 35 hectares under today's university."""

import numpy as np
import pytest
import shapely

from atlas.derivations import thessaloniki
from atlas.derivations.city import ground, place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.thessaloniki import fabric


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.THESSALONIKI):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [spot(x0, y0), spot(x1, y0), spot(x1, y1), spot(x0, y1)]


def _flat(height: float) -> ground.Ground:
    return ground.Ground(np.full((1300, 1300), height), np.full((512, 512), height))


def _wet(year: int, at: list[float]) -> bool:
    """Whether the hand-drawn shores alone make a place water in a year. The last entry that has it wins."""
    wet = False
    for entry in place.content("geography")["shores"]:
        if shapely.Point(place.spot(at)).within(place.area(entry["area"])):
            for key in ("water", "land"):
                if any(place.year(a) <= year < place.year(b) for a, b in entry.get(key, [])):
                    wet = key == "water"
    return wet


def test_the_harbour_of_constantine_is_cut_off_from_the_sea_and_silts_up():
    basin, mole = [40.6374, 22.9352], [40.6365, 22.9356]
    assert [_wet(year, basin) for year in (300, 330, 1400, 1700, 1900)] == [True, True, True, False, False]
    assert [_wet(year, mole) for year in (300, 330, 1400, 1700, 1900)] == [True, False, False, False, False]


def test_the_quay_of_1873_lies_where_the_sea_was():
    # The middle of Nikis Avenue at Aristotelous Square, and a place behind the old sea wall.
    assert _wet(1800, [40.6316, 22.9405]) and not _wet(1880, [40.6316, 22.9405])
    assert not _wet(1800, [40.6335, 22.9430])


def test_the_sea_reaches_the_plain_in_the_west_until_the_rivers_fill_it():
    kalochori, plain = [40.6380, 22.8600], [40.6750, 22.8300]
    assert _wet(-400, kalochori) and _wet(400, kalochori) and not _wet(1500, kalochori)
    assert _wet(-600, plain) and not _wet(0, plain)


def test_a_street_ends_at_the_sea_of_its_time():
    waters = shores.Waters(today=shapely.box(-500, -1000, 500, 0), ages=[(1873, shapely.box(-500, -1000, 500, 100))])
    lane = {"name": "Lane to the sea", "from": 700, "to": 1800, "width": 3, "points": [spot(0, 400), spot(0, -50)]}
    quay = {"name": "Street of today", "from": 1880, "to": "now", "width": 8, "points": [spot(50, 400), spot(50, -50)]}
    old, new = thessaloniki.dry([lane, quay], waters)
    assert min(y for _, y in old["points"]) == pytest.approx(100, abs=1)
    assert min(y for _, y in new["points"]) == pytest.approx(0, abs=1)


def test_the_mound_of_toumba_keeps_its_height_and_nothing_else_does():
    x, y = place.spot(thessaloniki.TOUMBA)
    kept = thessaloniki.mound(_flat(40), _flat(60))
    assert kept.at(x, y)[0] == pytest.approx(60) and kept.at(x + 400, y)[0] == pytest.approx(40)


def test_after_the_fire_of_1917_there_is_rubble_and_after_that_of_1890_new_houses():
    lots = [Building(shapely.box(x, 0, x + 10, 10), "wooden", 7, 1850, 1960, seed=x + 1) for x in range(0, 2000, 20)]
    everywhere = shapely.prepared.prep(shapely.box(-10, -10, 3000, 30))
    bare = fabric.burned([Building(**vars(b)) for b in lots], everywhere, 1917, None)
    assert {b.kind for b in bare if b.end > 1917} == {"roofless", "harappan"} and max(b.end for b in bare) < 1930
    # Walls of some houses still stand, and the others are heaps.
    heights = [b.height for b in bare if b.start == 1917]
    assert min(heights) < 1.9 and max(heights) > 4
    again = fabric.burned([Building(**vars(b)) for b in lots], everywhere, 1890, "neoclassical")
    assert sum(b.kind == "neoclassical" for b in again) > 80 and max(b.end for b in again) == 1960


def test_the_graves_fill_the_ground_outward_from_the_walls_and_all_go_at_once():
    geography = place.content("geography")
    stones = fabric.graves(geography, [])
    assert 5_000 < len(stones) < 40_000
    assert min(b.start for b in stones) >= 1493 and {b.end for b in stones} == {1943}
    walled = place.area(geography["walled"])
    away = np.array([b.shape.distance(walled) for b in stones])
    old = np.array([b.start for b in stones]) < 1650
    assert away[old].mean() < away[~old].mean() and not any(b.paved for b in stones)


def test_the_straight_streets_leave_the_forum_free():
    geography = place.content("geography")
    streets = fabric.grids(geography)
    entry = next(g for g in geography["grids"] if g["name"] == "Street of the Roman city")
    forum = place.area(entry["open"]).buffer(-2)
    lines = [place.line(s["points"]) for s in streets if s["name"] == entry["name"]]
    assert len(lines) > 30 and not any(line.intersects(forum) for line in lines)
    # Where Galerius built his palace they end in his time.
    palace = place.area(entry["under"]).buffer(-2)
    assert {s["to"] for s in streets if place.year(s["from"]) < 299 and place.line(s["points"]).intersects(palace)} == {299}


def test_every_town_has_a_style_with_an_age_and_the_oldest_cover_reaches_the_first_year():
    styles = {style for age, _ in fabric.AGES for style in age}
    assert {t["style"] for t in place.content("geography")["towns"]} == styles
    first, step = thessaloniki.OLD_YEARS
    assert first < place.THESSALONIKI.first and first + 254 * step >= thessaloniki.LATER


def test_everything_runs_forwards_in_time():
    geography = place.content("geography")
    for part in ("walls", "streets", "grids", "squares", "bare", "gardens", "groves", "graves", "quarters"):
        for entry in geography[part]:
            assert place.year(entry["from"]) < place.year(entry["to"]), entry["name"]
    for town in geography["towns"]:
        years = [place.year(y) for y, _ in town["levels"]]
        assert years == sorted(set(years)), town["name"]
