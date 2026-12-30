"""Trier: the state's model of buildings and ground, the houses of each age, the years of today's houses and railways, and that
the hand-written content holds together."""

import gzip
import itertools
import re

import numpy as np
import pytest
import shapely
import yaml

from atlas.derivations import trier
from atlas.derivations.city import ground, place, terrain
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.city.today import Outline
from atlas.derivations.trier import fabric, modern
from atlas.importers import dgm_rlp, lod2_rlp
from atlas.importers.osm import Feature
from atlas.paths import SOURCES_DIR


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.TRIER):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


GML = """<CityModel xmlns="http://www.opengis.net/citygml/1.0" xmlns:bldg="http://www.opengis.net/citygml/building/1.0" xmlns:gml="http://www.opengis.net/gml">
<cityObjectMember><bldg:Building><bldg:function>31001_1000</bldg:function><bldg:roofType>3100</bldg:roofType>
<bldg:consistsOfBuildingPart><bldg:BuildingPart><bldg:roofType>{roof}</bldg:roofType>
<bldg:boundedBy><bldg:GroundSurface><gml:posList>0 0 130 10 0 130 10 8 130 0 8 130 0 0 130</gml:posList></bldg:GroundSurface></bldg:boundedBy>
<bldg:boundedBy><bldg:RoofSurface><gml:posList>0 0 136 10 0 136 10 4 139.5 0 4 139.5 0 0 136</gml:posList></bldg:RoofSurface></bldg:boundedBy>
</bldg:BuildingPart></bldg:consistsOfBuildingPart></bldg:Building></cityObjectMember></CityModel>"""


@pytest.mark.parametrize(("roof", "flat"), [("1000", True), ("3200", False)])
def test_the_states_model_gives_a_part_its_outline_heights_and_use(tmp_path, roof, flat):
    path = tmp_path / "a.gml.gz"
    path.write_bytes(gzip.compress(GML.format(roof=roof).encode()))
    (found,) = lod2_rlp.read(path)
    assert (found.outline.area, found.top, found.eaves, found.flat, found.use) == (80, 9.5, 6, flat, "31001_1000")


def test_the_states_tiles_cover_its_land_in_the_citys_square_once():
    for tiles in (dgm_rlp.TILES, lod2_rlp.TILES):
        assert len(set(tiles)) == len(tiles)
    assert dgm_rlp.name(330, 5513) in {d.name for d in dgm_rlp.DOWNLOADS}


def test_an_embankment_is_taken_out_of_the_ground():
    cells = 520
    flat = np.full((cells, cells), 130.0)
    raised = flat.copy()
    raised[:, cells // 2 - 1:cells // 2 + 1] = 138.0
    line = shapely.LineString([(lon, lat) for lat, lon in (latlon(0, -12000), latlon(0, 12000))])
    heights = terrain.without_embankments(ground.Ground(raised, flat), [Feature("w1", {"railway": "rail"}, line)], shapely.Polygon())
    assert np.abs(heights.all[40:-40, cells // 2 - 1:cells // 2 + 1] - 130).max() < 0.5


def quarter(name):
    return Quarter(name, shapely.box(0, 0, 100, 100), np.array([0, 1]), np.array([0.0, 1.0]), 400)


@pytest.mark.parametrize(("name", "start", "kinds"), [
    ("Farms of the Treveri", -80, {"danish_thatched"}), ("The first town", 10, {"house"}), ("The first town", 150, {"house", "domus"}),
    ("Hamlets", 500, {"house", "danish_thatched"}), ("Hamlets", 800, {"timbered", "danish_thatched"})])
def test_houses_before_the_medieval_streets_look_their_age(name, start, kinds):
    rng = np.random.default_rng(1)
    assert {fabric._early(quarter(name), shapely.box(0, 0, 20, 24), start, start + 90, rng).kind for _ in range(80)} == kinds


@pytest.mark.parametrize(("start", "kinds"), [
    (1000, {"medieval", "timbered", "danish_thatched"}), (1400, {"medieval", "timbered"}), (1650, {"plastered", "timbered"}),
    (1830, {"biedermeier"}), (1890, {"gruenderzeit"}), (1930, {"gemeindebau"})])
def test_houses_along_the_streets_look_their_age(start, kinds):
    rng = np.random.default_rng(3)
    assert {fabric.house(shapely.box(0, 0, 9, 14), start, start + 100, True, rng).kind for _ in range(80)} == kinds


def test_a_listed_house_takes_the_years_of_the_outline_nearest_to_its_point():
    rows = [Outline(f"w{i}", {"building": "yes"}, shapely.box(x, 0, x + 10, 10), shapely.Point(x + 5, 5)) for i, x in enumerate((0, 40))]
    assert modern.listed(rows, [(*latlon(44, 5), 1735, 1738), (*latlon(300, 0), 1900, 1900)], [False, False]) == {1: (1735, 1738)}


def test_a_department_store_over_a_medieval_cellar_is_not_medieval():
    rows = [Outline("w1", {"building": "retail"}, shapely.box(0, 0, 60, 60), shapely.Point(30, 30))]
    assert modern.listed(rows, [(*latlon(5, 5), 1300, 1395)], [False]) == {}
    assert modern.listed(rows, [(*latlon(5, 5), 1908, 1908)], [True]) == {0: (1908, 1908)}


def test_a_large_hall_without_a_year_is_from_after_the_war():
    assert min(modern._by_size(6, 2000, "industrial", np.random.default_rng(i)) for i in range(50)) >= 1948


def test_a_large_building_has_windows_if_it_is_high_and_is_a_hall_if_it_is_low():
    def kind(use, walls):
        row = Outline("w1", {"building": use}, shapely.box(0, 0, 60, 60), shapely.Point(30, 30))
        return modern.looks(row, 1975, walls, np.random.default_rng(0))[0]
    assert [kind("yes", 18), kind("retail", 18), kind("yes", 7), kind("industrial", 18)] == ["flats", "flats", "hall", "hall"]


def test_the_railway_on_the_citys_bank_is_younger_than_the_one_across_the_river():
    bank = shapely.box(0, -20_000, 20_000, 20_000)
    line = {"surface": "rail", "from": 1860}
    def opened(x, lat):
        y = float(place.to_plane(place.TRIER.lon, lat)[1])
        return trier._opened({**line, "points": [[x, y - 50], [x, y + 50]]}, bank)["from"]
    assert (opened(-900, 49.75), opened(-900, 49.80), opened(900, 49.75), opened(900, 49.695)) == (1860, 1871, 1878, 1860)
    assert trier._opened({"surface": "street", "from": 1700, "points": []}, bank)["from"] == 1700


def test_bridges_that_were_blown_up_have_a_gap_in_their_years():
    for name, spans in place.content("geography")["bridge_years"].items():
        if isinstance(spans, list):
            for (_, end), (start, _) in itertools.pairwise(spans):
                assert place.year(end) < place.year(start), name


def test_the_roman_town_does_not_lose_its_ground_to_the_farms_before_it():
    farms, town = place.content("geography")["early"][:2]
    assert place.year(farms["levels"][-1][0]) <= place.year(town["levels"][0][0])


def test_listed_houses_have_a_place_in_the_square_and_years_in_order():
    for lat, lon, first, last in place.content("dated"):
        assert max(map(abs, place.spot((lat, lon)))) < place.HALF
        assert 1000 <= first <= last <= 2026


def test_the_credits_name_the_state_as_its_licence_asks():
    assert re.search(r"©GeoBasis-DE / LVermGeoRP\d{4}, dl-de/by-2-0, www\.lvermgeo\.rlp\.de \[data changed\]", trier.ATTRIBUTION)
    for source in (dgm_rlp.SOURCE_ID, lod2_rlp.SOURCE_ID):
        assert "by-2-0" in str(yaml.safe_load((SOURCES_DIR / f"{source}.yaml").read_text())["licence"])
