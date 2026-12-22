"""Miami: the bay's shores of each age, the county's buildings and their years, the woods before the city and its motorways."""

import hashlib
import json

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.miami import fabric, modern, roads, waters
from atlas.derivations.moscow.waters import Dry
from atlas.fetch import LockedFile, SourceLock, raw_path
from atlas.importers import miami_dade_buildings as county
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MIAMI):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(x, y), spot(x + side, y), spot(x + side, y + side), spot(x, y + side)]


def geography() -> dict:
    return {
        "shores": [{"until": 1900, "surveys": [1928]}, {"until": 1921, "surveys": [1928]}, {"until": 1980, "surveys": [1973, 1928]}],
        "filled": [{"name": "Island", "from": 1922, "islands": [spot(1000, 0)]}],
        "cuts": [{"name": "Cut", "from": 1905, "area": square(-1600, -200, 400)}],
        "channels": [{"name": "Fork", "from": -999, "to": 1912, "width": 30, "points": [spot(-4000, 2000), spot(-3000, 2000)]}],
        "dug": [{"name": "Pond", "from": 1925, "area": square(-5200, -5200, 400)}],
        "quarried": 1958,
    }


def bay() -> tuple[dict, shapely.Geometry, list]:
    """A bay with an island won from it, a cut through the land to its west, and two lakes."""
    island = shapely.Point(1000, 0).buffer(200)
    sea = shapely.union_all([shapely.box(-1000, -3000, 4000, 3000).difference(island), shapely.box(-1600, -100, -1000, 100)])
    survey = shapely.box(-2000, -2500, 3500, 2500)
    lakes = [shapely.Point(-5000, -5000).buffer(80), shapely.Point(-8000, -5000).buffer(80)]
    return {1928: (survey, survey.difference(sea)), 1973: (survey, survey.difference(sea))}, sea, lakes


def test_islands_cuts_and_lakes_come_in_their_years():
    surveys, sea, lakes = bay()
    found = waters.ages(geography(), surveys, sea, lakes)
    island, cut, fork, pond, quarry = (shapely.Point(p) for p in ((1000, 0), (-1300, 0), (-3500, 2000), (-5000, -5000), (-8000, -5000)))
    assert [found.before(y).contains(island) for y in (1890, 1920, 1960)] == [True, True, False]
    assert [found.before(y).contains(cut) for y in (1890, 1920, 1960)] == [False, True, True]
    assert [found.before(y).contains(fork) for y in (1890, 1920, 1960)] == [True, False, False]
    assert [found.before(y).contains(pond) for y in (1920, 1960)] == [False, True]
    assert [found.before(y).contains(quarry) for y in (1920, 1960)] == [False, True]
    assert found.today.contains(pond) and not found.today.contains(island)


def test_an_island_that_no_survey_has_is_an_error():
    surveys, sea, lakes = bay()
    wrong = {**geography(), "filled": [{"name": "Atlantis", "from": 1922, "islands": [spot(3000, 1500)]}]}
    with pytest.raises(ValueError, match="no island at the points of Atlantis"):
        waters.ages(wrong, surveys, sea, lakes)


def test_a_shore_drawn_a_little_differently_is_todays():
    _, sea, _ = bay()
    moved = shapely.affinity.translate(sea, 9, 0)
    assert waters._like(moved, sea, sea.buffer(waters.SLIVER)).symmetric_difference(sea).area < 0.001 * sea.area


def test_the_surveys_hold_land_inside_the_ground_they_cover():
    for area, land in waters.surveyed(place.content("surveys")).values():
        assert land.is_valid and land.area > 1e7
        assert land.difference(area.buffer(30)).area < 0.01 * land.area


def test_no_house_is_older_than_its_island():
    dry = Dry(Waters(shapely.Polygon(), [(1921, shapely.box(0, 0, 100, 100))]))
    house = fabric.Building(shapely.box(10, 10, 20, 20), "wooden", 4, 1900, 1950)
    short = fabric.Building(shapely.box(30, 10, 40, 20), "wooden", 4, 1900, 1923)
    inland = fabric.Building(shapely.box(200, 10, 210, 20), "wooden", 4, 1900, 1950)
    assert [b.start for b in fabric.on_land([house, short, inland], dry)] == [1922, 1900]


def stored(folder, name: str, content: dict) -> LockedFile:
    data = json.dumps(content).encode()
    sha = hashlib.sha256(name.encode()).hexdigest()
    path = raw_path(folder, sha)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return LockedFile(name=name, url="https://example.org", md5=None, md5_verified=False, sha256=sha, size=len(data), retrieved_on="2026-12-22")


def feature(number: int, **more) -> dict:
    properties = {"OBJECTID": number, "FOLIO": f"f{number}", "PARENT_FOLIO": None, "TYPE": "S", "BLDG_HEIGHT": 10.0, "FLOORS": 1, "UNITS": 1, "YEAR_BUILT": 1925, "BLDG_TYPE": " HOUSE "}
    return {"properties": {**properties, **more}, "geometry": shapely.geometry.mapping(shapely.box(-80.2, 25.7, -80.1999, 25.7001))}


def test_flats_take_the_first_year_of_their_parcel(tmp_path):
    files = [
        stored(tmp_path, "outlines-000000.geojson", {"features": [feature(1), feature(2, YEAR_BUILT=None, PARENT_FOLIO="tower", FLOORS=None), feature(3, YEAR_BUILT=9999)]}),
        stored(tmp_path, "outlines-002000.geojson", {"features": [feature(1)]}),
        stored(tmp_path, "condominiums-000000.json", {"features": [{"attributes": {"PARENT_FOLIO": "tower", "year": 1974, "floors": 21}}]}),
    ]
    rows = list(county.read(SourceLock(source_id=county.SOURCE_ID, files=files), tmp_path))
    assert [(r.year, r.floors, r.use) for r in rows] == [(1925, 1, "HOUSE"), (1974, 21, "HOUSE"), (0, 1, "HOUSE")]
    assert rows[0].height == pytest.approx(3.048)


def test_a_page_with_an_error_is_not_taken_for_an_empty_one(tmp_path):
    files = [stored(tmp_path, "outlines-000000.geojson", {"error": {"code": 500}})]
    with pytest.raises(ValueError, match="sent no buildings"):
        list(county.read(SourceLock(source_id=county.SOURCE_ID, files=files), tmp_path))


def test_a_tower_does_not_take_the_year_of_an_old_house():
    def outline(height, year):
        row = county.Row("m1", shapely.box(0, 0, 1, 1), year, height, 0, "", False)
        return modern.Outline(row, "m1.0", shapely.box(0, 0, 30, 30), shapely.Point(15, 15))
    assert modern.years([outline(5, 1925), outline(90, 1925), outline(90, 1984), outline(5, 1801)]).tolist() == [1925, 0, 1984, 0]


def test_large_undated_buildings_are_not_older_than_the_city():
    row = county.Row("m1", shapely.box(0, 0, 1, 1), 1900, 5, 1, "", False)
    big, small = (modern.Outline(row, "m1.0", shapely.box(0, 0, side, 30), shapely.Point(15, 15)) for side in (60, 10))
    assert modern.years([big, small]).tolist() == [0, 1900]


def test_a_building_that_was_taken_down_is_not_drawn():
    def drawn(use, year=0, height=0, floors=0):
        row = county.Row("m1", shapely.transform(shapely.box(0, 0, 40, 40), lambda p: np.column_stack(place.to_globe(*p.T))), year, height, floors, use, False)
        return bool(modern._cleaned([row], shapely.Point(9_000, 9_000).buffer(1)))

    vacant = "VACANT LAND - COMMERCIAL : VACANT LAND"
    assert not drawn(vacant)
    assert drawn(vacant, height=6.3) and drawn(vacant, year=1950) and drawn("HOTEL OR MOTEL : HOTEL")


def test_a_block_with_a_tower_becomes_a_base_and_its_tower():
    row = county.Row("m1", shapely.box(0, 0, 1, 1), 2008, 170, 0, "", False)
    block = modern.Outline(row, "m1.0", shapely.box(0, 0, 80, 60), shapely.Point(40, 30))
    tower = shapely.box(20, 20, 50, 50)

    def mapped(shape, **tags):
        lon, lat = place.to_globe(*np.array(shape.exterior.coords).T)
        return Feature("w1", tags, shapely.Polygon(np.column_stack([lon, lat])))
    base, found = modern.sharpened([block], [mapped(tower, **{"building:part": "yes", "height": "160 m"})])
    assert base.shape.equals(block.shape) and base.row.height < 25
    assert found.row.height == 160 and found.shape.symmetric_difference(tower).area < 20 and found.row.year == 2008
    # Without a map of the tower its place is a guess, and its size too.
    base, guessed = modern.sharpened([block], [])
    assert guessed.row.height == 170 and guessed.shape.area == pytest.approx(modern.SLENDER, rel=0.01)
    # A block of several buildings is taken apart into them.
    houses = [mapped(shapely.box(x, 2, x + 24, 58), building="yes") for x in (2, 28, 54)]
    low = modern.Outline(county.Row("m2", row.shape, 1925, 12, 0, "", False), "m2.0", block.shape, block.middle)
    assert len(modern.sharpened([low], houses)) == 3


def test_a_street_on_made_ground_comes_after_the_ground():
    bay = Waters(shapely.box(100, 0, 200, 50), [(1900, shapely.box(50, 0, 200, 50)), (1950, shapely.box(80, 0, 200, 50))])
    pieces = roads.on_land([{"from": 1890, "width": 9, "points": [[0, 20], [150, 20]]}], bay)
    # The end over today's water is a bridge and keeps its year.
    assert sorted((p["points"][0][0], p["from"]) for p in pieces) == [(0, 1890), (50, 1901), (80, 1951), (96, 1890)]


def test_the_beach_is_painted_and_the_first_houses_are_of_pine():
    rng = np.random.default_rng(1)
    flats = {modern.looks("RESIDENTIAL - MULTIFAMILY", 1937, 11, 500, True, False, rng)[0] for _ in range(50)}
    assert flats == {"painted"}
    house = "RESIDENTIAL - SINGLE FAMILY : 1 UNIT"
    assert modern.looks(house, 1912, 5, 120, False, False, rng)[0] == "wooden"
    assert modern.looks(house, 1955, 4, 150, False, False, rng)[0] in ("whitewashed", "jutaku")
    assert modern.looks("OFFICE", 1984, 150, 1500, False, True, rng)[0] == "glass"


def test_the_motorways_open_from_the_north():
    north, south = shapely.Point(0, 6000), shapely.Point(0, 500)
    assert (roads.year({"ref": "I 95"}, north), roads.year({"ref": "I 95"}, south)) == (1961, 1968)
    assert roads.year({"ref": "I 195", "name": "Julia Tuttle Causeway"}, north) == 1961
    assert roads.year({"ref": "I 95 Express", "name": "95 Express Lanes"}, north) is None


def test_the_village_stands_from_the_first_year_until_the_people_have_gone():
    huts = fabric.villages([{"name": "Tequesta", "at": spot(0, 0), "radius": 130, "levels": [[-500, 0.35], [-499, 0.4], [1567, 0.8], [1763, 0.0]]}], shapely.Polygon())
    standing = {year: sum(b.start <= year < b.end for b in huts) for year in (-499, 1567, 1800)}
    assert standing[-499] >= 5 and standing[1567] > standing[-499] and standing[1800] == 0


def test_the_tower_twisted_by_the_hurricane_is_cut_down():
    tower = next(e for e in place.content("landmarks") if e["id"] == "meyer-kiser")
    (_, until, _, before), (since, *_) = tower["phases"]
    assert (until, since) == (1926, 1927) and before["height"] > 2 * tower["shape"]["height"]
