"""Lahore: the Ravi's courses of each age, the landmarks beside them, and the walled city's quarters."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.delhi import river
from atlas.derivations.lahore import fabric


@pytest.fixture(autouse=True)
def lahore():
    with place.visit(place.LAHORE):
        yield


def courses():
    return river.waters(place.content("geography"), shapely.Polygon(), shapely.Polygon())


def wet(found, year: int, point) -> bool:
    return next(shape for until, shape in found.ages if year <= until).contains(shapely.Point(place.spot(point)))


def test_the_ravi_runs_under_the_fort_until_it_moves_away():
    found = courses()
    below_the_fort = [31.5925, 74.3140]
    assert wet(found, 1700, below_the_fort)
    assert not wet(found, 1900, below_the_fort)


def test_kamrans_baradari_stands_on_the_west_bank_and_the_old_bed_stays_narrow():
    found = courses()
    assert not any(wet(found, year, [31.61420, 74.30566]) for year in (1600, 1800, 1900))
    # The old channel of 1911 is narrower than the river that left it.
    old, budha = (place.line(place.content("geography")["river"]["channels"][name]).length for name in ("old", "budha"))
    assert old == pytest.approx(budha)
    widths = {name: np.mean([p[2] for p in place.content("geography")["river"]["channels"][name]]) for name in ("mughal", "old", "budha")}
    assert widths["mughal"] > widths["old"] > widths["budha"] > 20


def test_no_landmark_stands_in_the_river_while_it_stands():
    found = courses()
    for entry in place.content("landmarks"):
        if "at" not in entry:
            continue
        for start, end, *_ in entry["phases"]:
            begins = -100_000
            for until, water in found.ages:
                if place.year(start) < until and place.year(end) > begins:
                    assert not water.contains(shapely.Point(place.spot(entry["at"]))), f"{entry['id']} stands in the Ravi before {until}"
                begins = until


def test_akbars_city_is_open_ground_before_his_walls():
    towns = {t["name"]: t for t in place.content("geography")["towns"]}
    first_year, first_share = towns["Akbar's city"]["levels"][0]
    assert first_year == 1584 and first_share == 0
    assert towns["The old city"]["levels"][0][0] == place.LAHORE.first
    assert fabric.MUGHAL < 1584


def test_suburbs_follow_their_roads():
    """The Mughal suburbs are ribbons along roads with fields between them, not round patches."""
    with place.visit(place.LAHORE):
        for town in place.content("geography")["towns"]:
            if len(town.get("roads", [])) > 1 and "area" not in town:
                land = fabric.land(town)
                assert land.area < 0.6 * land.convex_hull.area, town["name"]
