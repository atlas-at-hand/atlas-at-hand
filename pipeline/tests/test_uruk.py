"""What Uruk has that other cities do not: two villages that grow into one city, a river that leaves its bed to a canal, two tower mounds
that landmarks draw, and buildings of levels that follow one another on the same ground."""

import numpy as np
import pytest
import shapely

from atlas.derivations import uruk
from atlas.derivations.city import landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.ur import fabric as ur_fabric
from atlas.derivations.ur import river
from atlas.derivations.uruk import fabric, modern
from atlas.importers.osm import Feature

MOVED = -900


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.URUK):
        yield


def _share(town: dict, year: int) -> float:
    years, shares = zip(*town["levels"], strict=True)
    return float(np.interp(year, years, shares)) if years[0] <= year <= years[-1] else 0.0


def _hectares(year: int) -> float:
    """The ground of the quarters where at least one lot in eight was lived on."""
    towns = [t for t in place.content("geography")["towns"] if t["name"] != "Al-Khidhr"]
    return sum(place.area(t["area"]).area for t in towns if _share(t, year) > 0.12) / 1e4


def test_the_city_is_as_large_as_the_articles_say():
    assert 200 < _hectares(-3099) < 320
    # Inside its wall of about 550 hectares, with the ground of the temples and canals left out.
    assert _hectares(-2849) > 350
    assert 250 < _hectares(-219) < 350
    assert _hectares(-1650) == 0 and _hectares(400) == 0


def test_the_kings_canal_runs_on_in_the_bed_that_the_river_left():
    geography = place.content("geography")
    today = shapely.box(-12000, -13000, -11800, 13000)
    waters = river.waters(geography, today, today)
    bed, new = shapely.Point(place.spot(geography["river"]["old"]["points"][5])), shapely.Point(-11900, 0)
    assert place.year(geography["river"]["old"]["until"]) == MOVED
    old, canal, dry = (waters.before(year) for year in (MOVED - 100, -500, 900))
    assert old.contains(bed) and canal.distance(bed) < 30 and dry.distance(bed) > 300
    assert not old.contains(new) and canal.contains(new)
    near = shapely.Point(bed).buffer(400)
    assert canal.intersection(near).area < 0.5 * old.intersection(near).area


def test_the_ground_goes_without_the_two_tower_mounds():
    entries = place.content("landmarks")
    anu = next(e for e in entries if e["id"] == uruk.ANU)
    lon, lat = place.to_globe(np.array([180, 236, 236, 180]), np.array([1030, 1030, 1080, 1080]))
    tower = Feature(uruk.TOWER, {}, shapely.Polygon(zip(lon, lat, strict=True)))
    hidden = uruk.hills([tower], entries)
    assert hidden.contains(shapely.Point(place.spot(anu["at"]))) and hidden.contains(shapely.Point(208, 1055))
    assert len(place.polygons(hidden)) == 2


def test_eanna_was_built_over_level_by_level():
    """Buildings that share their ground do not stand whole at the same time."""
    inside = {"ziggurat", "ziggurat-court", "karaindash", "east-court", "ishtar-temple", "nanaya-temple", "wall-temple", "archive", "bit-resh", "anu-antu", "library", "irigal", "irigal-temple", "south-courts", "giparu"}
    whole = [(e["id"], landmarks.footprint(e["shape"], "whole", *place.spot(e["at"]), e["turn"], None), place.year(p[0]), place.year(p[1]))
             for e in place.content("landmarks") if "osm" not in e and e["id"] not in inside for p in e["phases"] if p[2] == "whole" and place.year(p[0]) < 1000]
    wrong = {(a, b) for i, (a, here, start, end) in enumerate(whole) for b, there, first, last in whole[i + 1:]
             if a != b and max(start, first) < min(end, last) and here.intersection(there).area > 0.2 * min(here.area, there.area)}
    assert not wrong


def test_no_building_of_the_old_city_stands_in_the_old_river():
    geography, entries = place.content("geography"), place.content("landmarks")
    bed = river.course(geography["river"]["old"]["points"])
    wet = {e["id"] for e in entries if place.year(e["phases"][0][0]) < MOVED and bed.contains(shapely.Point(place.spot(e["at"])))}
    assert wet <= {"reed-boat-1", "river-boat-1", "river-boat-2"}


def test_the_first_villages_stand_in_the_first_year():
    huts = [t for t in place.content("geography")["towns"] if t["style"] == "hut"]
    houses = fabric.towns({"towns": huts, "gardens": [], "excavated": []}, Waters(shapely.Polygon(), []), shapely.Polygon())
    lots = {(round(h.shape.centroid.x), round(h.shape.centroid.y)) for h in houses if h.start < -4500}
    assert len(huts) == 2 and sum(h.start <= place.URUK.first for h in houses) > 0.5 * len(lots)


def test_uruk_has_sacks_of_its_own_and_ur_keeps_its_own():
    lots = [shapely.box(k * 20, 0, k * 20 + 12, 12) for k in range(200)]
    ended = [Building(lot, "mudbrick", 4, -2500, -2333, seed=k + 1) for k, lot in enumerate(lots)]
    assert 20 < len(ur_fabric.heaps(ended, fabric.SACKS)) < 110
    assert not ur_fabric.heaps(ended)


def test_the_oldest_cover_reaches_the_first_village():
    first, step = uruk.OLD_YEARS
    assert first < place.URUK.first and first + 254 * step >= uruk.LATER


def test_the_old_village_of_al_khidhr_has_no_house_from_before_its_time():
    small, large = (Building(shapely.box(0, 0, side, side), "bayed", 7, 1790, place.NOW, seed=9) for side in (12, 40))
    assert modern.FIRST <= modern.settled(small).start < modern.LAST
    assert modern.settled(large).start >= 1960


def test_courts_that_meet_stand_on_one_floor():
    large, beside, inside, far = shapely.box(0, 0, 100, 100), shapely.box(110, 0, 160, 50), shapely.box(10, 10, 20, 20), shapely.box(300, 0, 340, 40)
    assert uruk.one_floor([(large, 10.0), (beside, 11.0), (inside, 14.0), (far, 11.0)]) == [(inside, 14.0), (far, 11.0), (beside, 10.0), (large, 10.0)]
