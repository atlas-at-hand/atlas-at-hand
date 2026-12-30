"""San Francisco: the filled cove, the fires, the assessor's years, the camps and the roads to the bridges."""

import csv
import hashlib

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.miami import waters
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.new_york.modern import House
from atlas.derivations.san_francisco import beside, fabric, modern, roads
from atlas.fetch import LockedFile, SourceLock, raw_path
from atlas.importers import sf_buildings


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SAN_FRANCISCO):
        yield


def stored(folder, name: str, rows: list[dict]) -> LockedFile:
    sha = hashlib.sha256(name.encode()).hexdigest()
    path = raw_path(folder, sha)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return LockedFile(name=name, url="https://example.org", md5=None, md5_verified=False, sha256=sha, size=path.stat().st_size, retrieved_on="2026-12-30")


def test_a_building_takes_the_earliest_year_of_its_lot(tmp_path):
    outline = shapely.box(-122.42, 37.79, -122.4199, 37.7901).wkt
    building = {"sf16_bldgid": "a", "mblr": "SF0001001", "hgt_median_m": "9.5", "shape": outline}
    files = [
        stored(tmp_path, "lots.csv", [{"blklot": "0001001A", "mapblklot": "0001001"}]),
        stored(tmp_path, "roll.csv", [{"parcel_number": p, "year_property_built": y} for p, y in (("0001001", "1912"), ("0001001A", "1908"), ("0001001", "1492"))]),
        stored(tmp_path, "footprints-0.csv", [building, {**building, "sf16_bldgid": "b", "mblr": "SF0002001", "hgt_median_m": "0"}, {**building, "shape": ""}]),
    ]
    rows = list(sf_buildings.read(SourceLock(source_id=sf_buildings.SOURCE_ID, files=files), tmp_path))
    assert [(r.id, r.year, r.height) for r in rows] == [("a", 1908, 9.5), ("b", None, None)]


def test_no_house_in_the_burned_district_is_older_than_the_fire():
    rng = np.random.default_rng(1)
    assert all(1907 <= modern.year(1900, 1870, True, 9, rng) <= 1916 for _ in range(50))
    # Elsewhere "1900" means that the papers burned, and a tower with that year has the year of the house before it.
    old = [modern.year(1900, 1880, False, 9, rng) for _ in range(50)]
    assert min(old) >= 1880 and max(old) <= modern.LAST_OLD and len(set(old)) > 10
    assert modern.year(1900, 1870, False, 180, rng) >= 1965
    assert modern.year(1925, 1870, True, 9, rng) == 1925


def test_a_tower_on_the_map_takes_the_place_of_the_low_house_the_city_measured():
    def house(name, x, height, year=1920):
        shape = shapely.box(x, 0, x + 30, 30)
        return House(name, shape, x + 15, 15, year, height, True, {})

    def outline(name, x, **tags):
        shape = shapely.box(x, 0, x + 30, 30)
        return modern.today.Outline(name, {"building": "yes", **tags}, shape, shape.centroid)
    own, new = modern._renewed([house("low", 0, 8), house("same", 100, 8)], [outline("w1", 0, height="180"), outline("w2", 100), outline("w3", 200, start_date="2019")])
    assert [h.name for h in own] == ["same"]
    assert [h.name for h in new] == ["w1", "w3"] and new[0].start > modern.MAPPED and new[1].start == 2019


def test_houses_on_the_filled_cove_come_with_the_land():
    dry = Dry(Waters(shapely.Polygon(), [(1851, shapely.box(0, 0, 100, 100)), (1912, shapely.box(200, 0, 300, 100))]))

    def house(x, start, end):
        return Building(shapely.box(x, 10, x + 10, 20), "wooden", 4, start, end)
    kept = fabric.dry([house(10, 1849, 1906), house(30, 1849, 1851), house(210, 1890, 1950), house(400, 1849, 1906)], dry)
    assert [b.start for b in kept] == [1851, 1913, 1849]


def test_a_block_burns_and_is_built_again():
    block = shapely.box(0, 0, 120, 80)
    zones = {name: shapely.prepared.prep(shapely.Point(9000, 9000).buffer(1)) for name in ("core", "chinatown", "soma", "dunes")}
    burned = [(1906, shapely.prepared.prep(block.buffer(50)))]
    filled = np.array([[0, 0.5], [20, 1.0]], float)
    houses = fabric.before([block], np.array([1870]), [], zones, [], shapely.Polygon(), burned, filled)
    first, second = [b for b in houses if b.start < 1906], [b for b in houses if b.start >= 1906]
    assert first and second
    assert all(b.end <= 1906 for b in first)
    assert len({b.start for b in second}) > 2


def test_a_camp_stands_in_rows_for_its_years():
    lon, lat = place.to_globe(0, 0)
    camp = {"at": [float(lat), float(lon)], "from": 1906, "to": 1908, "count": 120, "spread": 120, "cottages": True}
    houses = fabric.farms([camp], shapely.box(-5, -5, 5, 5))
    assert len(houses) == 120 and {(b.start, b.end) for b in houses} == {(1906, 1908)}
    assert not any(b.shape.intersects(shapely.box(-5, -5, 5, 5)) for b in houses)


def test_a_tent_that_stood_two_years_is_kept_only_when_asked_for():
    def tents():
        return [Building(shapely.box(0, 0, 5, 5), "plastered", 1.6, 1849, 1851)]
    assert landmarks.cleared(tents(), []) == []
    assert len(landmarks.cleared(tents(), [], shortest=1)) == 1


def test_a_wharf_ends_piece_by_piece_as_the_cove_is_filled():
    cove = Waters(shapely.box(300, -500, 900, 500), [(1850, shapely.box(0, -500, 900, 500)), (1857, shapely.box(100, -500, 900, 500))])
    line = [[float(v) for v in place.to_globe(x, 0)][::-1] for x in (-20, 500)]
    pieces = roads.wharf({"from": 1849, "to": 1866, "line": line}, cove)
    assert [p["to"] for p in pieces] == [1850, 1857, 1866]
    assert [round(p["shape"].bounds[2], -1) for p in pieces] == [100, 300, 500]


def test_the_outline_of_a_landmark_is_no_house():
    def house(name, x):
        shape = shapely.box(x, 0, x + 30, 30)
        return House(name, shape, x + 15, 15, 1905, 9, True, {})
    taken = [(shapely.box(0, 0, 30, 30), 1968, place.NOW), (shapely.box(100, 0, 130, 30), 1898, 1950)]
    assert [h.name for h in beside([house("pagoda", 0), house("gone", 100)], taken)] == ["gone"]


def test_the_roads_to_the_bridges_open_with_them():
    assert roads.year({"ref": "US 101"}, shapely.Point(-3000, 6500)) == 1937
    assert roads.year({"ref": "I 880"}, shapely.Point(9000, 2500)) == 1998
    pieces = roads.off_water({"from": 1936, "points": [[0, 0], [300, 0]]}, shapely.box(100, -50, 200, 50))
    assert [(p["points"][0][0], p["points"][-1][0]) for p in pieces] == [(0, 100), (200, 300)]


def test_the_surveys_hold_land_inside_the_ground_they_cover():
    for area, land in waters.surveyed(place.content("surveys")).values():
        assert land.is_valid and land.area > 1e6
        assert land.difference(area.buffer(30)).area < 0.01 * land.area
