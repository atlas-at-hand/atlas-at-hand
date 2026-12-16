"""The city of Rome: its hand-written files, and the rules that make houses, ground and years."""

import gzip
import json

import numpy as np
import pytest
import shapely
import shapely.affinity
from made_up_city import LANDMARKS, write_city
from PIL import Image

from atlas.derivations.rome import fabric, ground, landmarks, modern, place
from atlas.derivations.rome.buildings import HIP, RING, Building, inset, roofed


def flat(z=20.0):
    return ground.Ground(np.full((64, 64), z), np.full((64, 64), z))


def block(x, y, start, end=place.NOW, size=20.0, **more):
    return Building(shapely.box(x - size / 2, y - size / 2, x + size / 2, y + size / 2), "house", 10, start, end, **more)


def test_places_go_to_the_plane_and_back():
    assert place.spot([place.LAT, place.LON]) == pytest.approx((0, 0))
    x, y = place.spot([place.LAT + 0.01, place.LON + 0.01])
    assert (x, y) == pytest.approx((827.6, 1112), abs=1)
    assert place.to_globe(x, y) == pytest.approx((place.LON + 0.01, place.LAT + 0.01))


def test_a_rectangle_faces_the_way_it_is_turned():
    # Front to the east: deep from west to east.
    west, south, east, north = place.rectangle(0, 0, width=10, depth=40, turn=90).bounds
    assert (east - west, north - south) == pytest.approx((40, 10))


def test_hand_written_years():
    assert [place.year(v) for v in (79, "509 BCE", "now")] == [79, -508, place.NOW]


def test_the_stages_and_the_population_run_forwards():
    stages = [place.year(s["year"]) for s in place.content("stages")]
    people = place.content("population")
    assert stages == sorted(set(stages)) and stages[0] == -999
    years = [place.year(p["year"]) for p in people]
    assert years == sorted(set(years))
    assert all(0 < p["low"] <= p["high"] and p["kind"] in ("estimate", "count") and (p.get("source") or p.get("note")) for p in people)
    assert all(s["sources"] and s["text"] for s in place.content("stages"))


def test_every_landmark_has_what_the_page_needs():
    entries = place.content("landmarks")
    assert len({e["id"] for e in entries}) == len(entries)
    for e in entries:
        assert e["rank"] in (1, 2, 3, 4) and e["evidence"] in ("standing", "excavated", "inferred"), e["id"]
        assert "at" in e or "osm" in e, e["id"]
        assert e["text"] and e["wiki"] and e["built"], e["id"]
    # Those without an outline from OpenStreetMap can be made here. Wrong shapes, looks and phases raise.
    made, land, _ = landmarks.landmarks([e for e in entries if "osm" not in e], [], flat())
    assert len(land) == sum(len(m["phases"]) for m in made)


def test_phases_may_not_overlap():
    wrong = {**LANDMARKS[0], "phases": [[80, 1349, "whole"], [1300, "now", "ruin"]]}
    with pytest.raises(ValueError, match="overlap"):
        landmarks.landmarks([wrong], [], flat())


def test_a_roof_rises_over_the_outline():
    ring = np.array([(0, 0), (20, 0), (20, 10), (0, 10)], float)
    np.testing.assert_allclose(inset(ring, 2), [(2, 2), (18, 2), (18, 8), (2, 8)])
    assert roofed(block(0, 0, 100), 0.4).roof == HIP
    court = block(0, 0, 100, size=40)
    court.shape = fabric.courtyard(court.shape, 8)
    assert len(court.shape.interiors) == 1 and roofed(court, 0.4).roof == RING


def test_lots_fill_a_block_without_overlap():
    area = shapely.box(0, 0, 200, 120)
    found = list(fabric.lots(area, block=4000, lot=300, gap=5, rng=np.random.default_rng(1)))
    assert 40 < len(found) < 110
    whole = shapely.union_all(found)
    assert area.buffer(1).contains(whole)
    assert sum(p.area for p in found) == pytest.approx(whole.area, rel=0.01)
    assert 0.7 < whole.area / area.area < 0.97


def test_the_box_around_a_shape_holds_it_and_is_the_smallest():
    turned = shapely.affinity.rotate(shapely.box(0, 0, 30, 10), 27)
    assert shapely.Polygon(fabric.box_around(turned)).area == pytest.approx(300)
    rng = np.random.default_rng(3)
    for _ in range(300):
        shape = shapely.MultiPoint(rng.normal(size=(8, 2)) * (900, 200)).convex_hull
        box = shapely.Polygon(fabric.box_around(shape))
        assert box.buffer(0.01).contains(shape)
        assert box.area <= shape.envelope.area * 1.0001


def test_land_lost_while_cutting_is_an_error(monkeypatch):
    # Once a box without area lost a third of the early city, and nothing said so.
    monkeypatch.setattr(fabric, "box_around", lambda piece: np.array([(0, 0), (200, 0), (200, 2), (0, 2)], float))
    with pytest.raises(ValueError, match="got lost"):
        list(fabric.halves(shapely.box(0, 0, 200, 120), 400, 5, np.random.default_rng(1)))


def test_no_quarter_of_the_ancient_city_is_left_out():
    geography = place.content("geography")
    river = shapely.box(-9000, -9000, -8999, -8999)
    found = fabric.ancient(geography, flat(30.0), river)
    for year, outline in ((-389, -599), (-150, -199), (150, 100)):
        shape = dict(fabric.outlines(geography["growth"]))[outline]
        standing = shapely.STRtree([b.shape for b in found if b.start <= year < b.end and b.kind != "ruin"])
        opened = [place.area(s["area"]) for s in geography["gardens"] if place.year(s["from"]) <= year < place.year(s["to"])]
        inside = shape.difference(shapely.union_all(opened)).buffer(-70)
        west, south, east, north = inside.bounds
        spots = [p for x in np.arange(west, east, 60) for y in np.arange(south, north, 60) if inside.contains(p := shapely.Point(x, y))]
        bare = sum(not len(standing.query(p.buffer(60), predicate="intersects")) for p in spots)
        assert len(spots) > 200 and bare <= len(spots) * 0.01, year


def test_a_house_comes_between_the_outlines_around_it():
    entries = [{"year": -500, "circles": [{"at": [place.LAT, place.LON], "radius": 100}]}, {"year": 100, "circles": [{"at": [place.LAT, place.LON], "radius": 500}]}]
    growth = fabric.Growth(entries, np.random.default_rng(1))
    assert all(-500 <= growth.year(shapely.Point(300, 0)) < 100 for _ in range(50))
    assert growth.year(shapely.Point(0, 0)) < -500
    assert growth.year(shapely.Point(900, 0)) is None


def test_houses_give_way_to_a_landmark_and_to_later_houses():
    land = [(shapely.box(-50, -50, 50, 50), 80, 500)]
    before, during, beside = landmarks.cleared([block(0, 0, -100), block(0, 30, 200), block(200, 0, 200)], land)
    assert (before.end, during.start, beside.start) == (80, 500, 200)
    old, = landmarks.replaced([block(0, 0, 100)], [block(5, 5, 1600), block(-5, 0, 1500)])
    assert old.end == 1500


def test_a_lost_bridge_moves_to_the_water():
    river = shapely.box(100, -1000, 200, 1000)
    assert landmarks.over_water((0, 0), 90, 120, river).centroid.x == pytest.approx(150)
    assert landmarks.over_water((150, 7), 90, 120, river).centroid.y == pytest.approx(7)


def test_years_in_openstreetmap():
    rng = np.random.default_rng(1)
    assert modern.started({"start_date": "1936-05-01"}, rng) == 1936
    assert 1501 <= modern.started({"start_date": "C16"}, rng) <= 1600
    assert modern.started({"start_date": "unknown"}, rng) is None and modern.started({}, rng) is None
    assert modern.number("12,5 m") == 12.5 and modern.number("tall") is None


def test_the_ground_is_level_under_a_floor_and_slopes_back():
    slope = np.tile(np.linspace(0, 64, 1024), (1024, 1))
    level = ground.levelled(ground.Ground(slope, slope.copy()), [(shapely.box(-100, -100, 100, 100), 32.0)])
    assert level.at([-90, 0, 90], [0, 0, 0]) == pytest.approx([32, 32, 32], abs=0.01)
    far = ground.Ground(slope, slope.copy()).at([400], [0])
    assert level.at([400], [0]) == pytest.approx(far)


def test_the_cover_holds_the_years_of_a_town_and_leaves_out_a_farm(tmp_path):
    town = [block(x * 25, y * 25, -100, 500) for x in range(-3, 4) for y in range(-3, 4)]
    later = [block(3000 + x * 25, y * 25, 1950) for x in range(-3, 4) for y in range(-3, 4)]
    ground.write_cover(tmp_path / "cover.webp", [*town, *later, block(6000, 0, 100), block(0, 3000, 100, paved=False)], [])
    codes = np.asarray(Image.open(tmp_path / "cover.webp").convert("RGB")).astype(int)
    step = 2 * place.HALF / ground.COVER_CELLS
    cell = lambda x, y: codes[int((place.HALF - y) // step), int((x + place.HALF) // step)].tolist()  # noqa: E731
    years = [int(ground.year_code(np.array(y), s)) for y, s in ((-100, ground.OLD_YEARS), (500, ground.OLD_YEARS), (1950, ground.NEW_YEARS))]
    assert cell(5, 5) == [*years[:2], 0] and cell(3005, 5) == [0, 0, years[2]]
    assert cell(6000, 0) == cell(0, 3000) == cell(1000, 1000) == [0, 0, 0]


def test_a_tile_holds_its_houses_and_trees(tmp_path):
    write_city(tmp_path)
    index = json.loads((tmp_path / "rome/index.json").read_text())
    houses = trees = 0
    for tile in index["tiles"]:
        head = np.frombuffer(gzip.decompress((tmp_path / tile["path"]).read_bytes()), "<i2")[:4]
        assert head[0] == 1 and head[1] == tile["buildings"]
        houses, trees = houses + head[1], trees + head[2]
    assert (houses, trees) == (98, 1)
    assert index["landmarks"][0]["earlier"] == {"name": "First Arena", "until": 200}
