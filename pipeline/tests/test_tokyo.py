"""What Tokyo has that no other city has: PLATEAU's buildings, the water of each age, the great fires, and blocks of houses."""

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import shapely

from atlas.derivations.city import built, place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.tokyo import fabric, modern, waters
from atlas.importers import ghsl_built, plateau
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def tokyo():
    with place.visit(place.TOKYO):
        yield


@pytest.fixture
def geography():
    return place.content("geography")


def test_plateau_outlines_are_longitude_first(tmp_path):
    lon, lat = place.TOKYO.lon, place.TOKYO.lat
    outline = shapely.box(lon, lat, lon + 0.0002, lat + 0.0001)
    table = pa.table({
        "building_id": ["a", "b"], "usage": ["住宅", None], "class": ["普通建物", "堅ろう建物"], "measured_height": [6.5, 40.0],
        "storeys_above_ground": [2, None], "GEOM": [shapely.to_wkb(outline), shapely.to_wkb(shapely.box(0, 0, 1, 1))],
        "cal_xmin": [lon, 0.0], "cal_xmax": [lon + 0.0002, 1.0], "cal_ymin": [lat, 0.0], "cal_ymax": [lat + 0.0001, 1.0],
    })
    pq.write_table(table, tmp_path / "ward.parquet")
    found = list(plateau.read([tmp_path / "ward.parquet"], (lon - 0.01, lat - 0.01, lon + 0.01, lat + 0.01)))
    assert [h.id for h in found] == ["a"]
    assert found[0].kind == modern.WOODEN and found[0].height == 6.5
    x, y = place.plane(found[0].shape).centroid.coords[0]
    assert (x, y) == pytest.approx((9, 5.5), abs=1)


def test_the_water_of_each_age_holds_the_land_not_yet_won(geography):
    fill = next(f for f in geography["fills"] if f["name"] == "Daiba and Aomi")
    land = place.area(fill["area"]).buffer(-60)
    middle = land.representative_point()
    sea = shapely.Point(middle.x, middle.y).buffer(20_000).difference(land)
    found = waters.waters([], {**geography, "dug": [d for d in geography["dug"] if "points" in d]}, sea)
    made = place.year(fill["year"])
    assert found.before(made - 5).contains(middle)
    assert not found.before(waters.AGES[-1]).contains(middle) and not found.today.contains(middle)
    assert waters.dry_since(found, np.array([middle.coords[0]]))[0] == max(a for a in waters.AGES if a <= made)


def test_nothing_stands_in_the_water_of_its_time():
    water = shores.Waters(shapely.Polygon(), [(1600, shapely.box(0, 0, 100, 100)), (1700, shapely.Polygon())])
    later = Building(shapely.box(10, 10, 20, 20), "machiya", 6, 1500, 1800, seed=1)
    drowned = Building(shapely.box(30, 30, 40, 40), "machiya", 6, 1500, 1590, seed=2)
    dry = Building(shapely.box(200, 200, 210, 210), "machiya", 6, 1500, 1800, seed=3)
    assert [(b.seed, b.start) for b in waters.on_land(water, [later, drowned, dry])] == [(1, 1601), (3, 1500)]
    trees = np.array([[15, 15, 8, 0, 1500, 1800], [35, 35, 8, 0, 1500, 1590], [205, 205, 8, 0, 1500, 1800]], float)
    assert waters.trees_on_land(water, trees)[:, [0, 4]].tolist() == [[15, 1601], [205, 1500]]


def test_a_great_fire_ends_the_houses_in_its_area_and_others_follow():
    area = [[place.TOKYO.lat - 0.01, place.TOKYO.lon - 0.01], [place.TOKYO.lat - 0.01, place.TOKYO.lon + 0.01],
            [place.TOKYO.lat + 0.01, place.TOKYO.lon + 0.01], [place.TOKYO.lat + 0.01, place.TOKYO.lon - 0.01]]
    fires = fabric.Fires([{"year": 1923, "areas": [area]}, {"year": 1945, "areas": [area], "share": 1.0}])
    rng = np.random.default_rng(1)
    spans = list(fires.spans(1700, place.NOW, shapely.Point(0, 0), rng))
    assert spans[0] == (1700, 1923) and spans[1][1] == 1945 and spans[2][0] > 1945 and spans[-1][1] == place.NOW
    assert list(fires.spans(1700, place.NOW, shapely.Point(5000, 0), rng)) == [(1700, place.NOW)]


def test_the_houses_before_today_come_out_the_same_whatever_worker_lays_them_out():
    growth = Growth([{"year": 1700, "circles": [{"at": [place.TOKYO.lat, place.TOKYO.lon], "radius": 3000}]}], np.random.default_rng(1))
    blocks = [shapely.box(x, 0, x + 60, 50) for x in range(0, 600, 80)]
    first = fabric.later(blocks, growth, fabric.Fires([]))
    again = fabric.lay_out(growth, fabric.Fires([]), wooden=blocks[:4] + blocks[4:])["wooden"]
    assert first and [(b.shape.wkt, b.start) for b in first] == [(b.shape.wkt, b.start) for b in again]
    assert all(b.start >= fabric.MEIJI[0] + 5 and b.kind == "mokuzo" for b in first)


def test_low_houses_close_together_become_one_block_with_their_median_year():
    houses = [Building(shapely.box(x, 0, x + 8, 10), "jutaku", 6 + x / 10, 1960 + x, place.NOW, seed=x) for x in (0, 9, 18)]
    alone = Building(shapely.box(100, 0, 108, 10), "jutaku", 6, 1990, place.NOW, seed=4)
    blocks = sorted(modern._join([*houses, alone]), key=lambda b: b.shape.bounds[0])
    assert len(blocks) == 2
    assert blocks[0].shape.bounds == pytest.approx((0, 0, 26, 10), abs=0.5) and blocks[0].start == 1969
    assert blocks[1].start == 1990


def test_years_from_satellites_match_the_shared_rule_after_1980():
    rng = np.random.default_rng(2)
    shares = np.sort(rng.uniform(0, 10_000, (500, len(ghsl_built.EPOCHS))), axis=1)
    shares[:50] = 0
    throws = rng.random(500)
    shared, here = built.years(shares, throws), modern._seen(shares, throws)
    late = shared > 1980
    assert np.array_equal(shared[late], here[late]) and np.array_equal(late, here > 1980)


def test_temples_and_shrines_count_as_holy_ground():
    hall = Feature("way/1", {"amenity": "place_of_worship", "religion": "buddhist"}, shapely.box(place.TOKYO.lon, place.TOKYO.lat, place.TOKYO.lon + 0.0005, place.TOKYO.lat + 0.0005))
    church = Feature("way/2", {"amenity": "place_of_worship", "religion": "christian"}, shapely.box(place.TOKYO.lon + 0.001, place.TOKYO.lat, place.TOKYO.lon + 0.0015, place.TOKYO.lat + 0.0005))
    holy = modern.worship([hall, church])
    assert holy.contains(shapely.Point(20, 20)) and not holy.contains(shapely.Point(110, 20))


def test_landmarks_drawn_from_outlines_use_walls_and_roofs_the_page_knows():
    # web/src/city/landmarks.ts, `outline`: anything else leaves the map without a city.
    walls, roofs = {"brick", "plaster", "travertine", "marble", "glass", "concrete", "lead"}, {"tiles", "flat", "lead", "paving", "grass"}
    for e in place.content("landmarks"):
        for shape in [e["shape"], *(p[3] for p in e["phases"] if len(p) > 3)]:
            if shape["kind"] == "outline":
                assert shape.get("wall", "plaster") in walls and shape.get("roof", "tiles") in roofs, e["id"]


class _Hill:
    """Made-up ground: a round hill 20 metres high at the city's middle on land 4 metres high, and 800 metres east of
    it a valley 6 metres deep, running down to the south."""

    def at(self, x, y):
        x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        hill = 4 + 16 * np.exp(-(x**2 + y**2) / (2 * 150**2))
        valley = 12 - 6 * np.exp(-((x - 800) ** 2) / (2 * 80**2)) - y / 400
        return np.where(x < 400, hill, valley)


def test_banks_follow_the_hill_and_keep_out_of_the_water():
    with place.visit(place.TOKYO):
        middle = place.spot([35.685, 139.76])
        bay = shapely.Point(middle[0] + 200, middle[1]).buffer(90)
        walls = [{"name": "bank", "from": 1457, "width": 10, "bluff": {"at": [35.685, 139.76], "level": 10, "reach": 400}}]
        from atlas.derivations.tokyo import early

        early.banks(walls, _Hill(), lambda year: bay)
        line = walls[0]["lines"][0]
        assert line.is_closed and 800 < line.length < 1500
        assert line.distance(bay) >= 20


def test_rice_fields_lie_on_the_valley_floor_in_many_small_fields():
    from atlas.derivations.tokyo import early

    with place.visit(place.TOKYO):
        x, y = place.spot([35.685, 139.76])
        at = [35.685, 139.76 + 800 / (111_320 * np.cos(np.radians(35.685)))]
        entry = {"id": "fields", "at": at, "shape": {"kind": "tanbo", "valley": {"level": 8, "reach": 200, "along": 180}}}
        early.paddies([entry], _Hill(), shapely.Point(0, 0).buffer(1))
        shape = entry["shape"]
        assert "valley" not in shape and len(shape["fields"]) > 40
        hill = _Hill()
        for z, ring in shape["fields"]:
            ring = np.array(ring) + place.spot(at)
            assert shapely.Polygon(ring).area < 800
            assert z >= hill.at(ring[:, 0], ring[:, 1]).max()


def test_houses_before_1590_are_low_and_give_way_to_the_later_ones():
    shop = Building(shapely.box(0, 0, 8, 12), "machiya", 7.0, 1400, 1700, seed=1234)
    hut, later = fabric.medieval([shop], 1590)
    assert hut.kind == "hut" and hut.height < 4 and hut.start == 1400 and 1590 <= hut.end < 1640
    assert later.kind == "machiya" and later.start == hut.end and later.end == 1700
    assert fabric.medieval([Building(shapely.box(0, 0, 8, 12), "machiya", 7.0, 1600, 1700)], 1590)[0].kind == "machiya"
