"""Hillerød: the looks of houses through time, the fire of 1834, the farms of the villages and the years of the railways."""

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.today import Outline
from atlas.derivations.hillerod import fabric, modern
from atlas.importers.osm import Feature


def outline(use: str, size: float = 20.0, **tags) -> Outline:
    shape = shapely.box(0, 0, size, size)
    return Outline("w1", {"building": use, **tags}, shape, shape.centroid)


def test_today_s_houses_look_like_their_age():
    rng = np.random.default_rng(1)
    flats = {year: modern.looks(outline("apartments", 30, **{"building:levels": "4"}), year, 12.0, 4.0, rng)[0] for year in (1800, 1890, 1950)}
    assert flats == {1800: "biedermeier", 1890: "plastered", 1950: "council"}
    houses = {year: modern.looks(outline("house", 12), year, 6.0, None, rng)[0] for year in (1820, 1880, 1960)}
    assert houses == {1820: "timbered", 1880: "plastered", 1960: "villa"}
    assert modern.looks(outline("church", 20), 1900, 10.0, None, rng)[0] == "church"


def test_sheds_and_allotment_huts_are_left_out():
    with place.visit(place.HILLEROD):
        features = [Feature(f"w{i}", {"building": use}, shapely.transform(shapely.box(0, 0, 12, 12), lambda c: np.column_stack(place.to_globe(c[:, 0] + i * 50, c[:, 1]))))
                    for i, use in enumerate(("allotment_house", "shed", "carport", "house"))]
        assert [o.tags["building"] for o in modern.outlines(features, set())] == ["house"]


def test_the_fire_ends_the_timbered_house_and_brick_follows():
    rng = np.random.default_rng(3)
    lot = shapely.box(0, 0, 10, 11)
    houses = fabric._lot(lot, 1790, 100.0, rng, burned=1834)
    timbered = [h for h in houses if h.kind == "timbered"]
    assert timbered and timbered[-1].end == 1834
    assert houses[-1].kind == "biedermeier" and 1835 <= houses[-1].start <= 1840
    assert all(h.kind == "timbered" for h in fabric._lot(lot, 1700, 100.0, np.random.default_rng(3), burned=None)[:-1])


def test_farms_are_long_houses_before_1200_then_timbered():
    rng = np.random.default_rng(4)
    lot = shapely.box(0, 0, 24, 22)
    early = fabric._farm(lot, True, 1000, 1150, rng)
    later = fabric._farm(lot, True, 1300, 1700, rng)
    assert {b.kind for b in early} == {"hut"} and {b.kind for b in later} == {"timbered"}
    assert later[0].start == 1300 and later[-1].end == 1700


def test_rails_take_the_year_of_their_line_and_country_roads_are_old():
    with place.visit(place.HILLEROD):
        geography = {
            "railways": [{"name": "a", "from": 1864, "points": [[55.92, 12.30], [55.94, 12.30]]}, {"name": "b", "from": 1897, "points": [[55.92, 12.20], [55.94, 12.20]]}],
            "growth": [{"year": 1950, "areas": [[[55.929, 12.299], [55.929, 12.301], [55.931, 12.301], [55.931, 12.299]]]}],
            "country_roads": 1100,
        }
        rail = {"surface": "rail", "width": 4, "from": 2000, "points": [place.spot([55.925, 12.2005]), place.spot([55.935, 12.2005])]}
        road = {"surface": "asphalt", "width": 6, "from": 1990, "points": [place.spot([55.95, 12.25]), place.spot([55.96, 12.25])]}
        town = {"surface": "asphalt", "width": 6, "from": 1990, "points": [place.spot([55.9295, 12.2995]), place.spot([55.9305, 12.3005])]}
        out = fabric.road_years([rail, road, town], geography)
        assert [r["from"] for r in out] == [1897, 1100, 1990]
