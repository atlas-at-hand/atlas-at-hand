"""The cities close up: their hand-written files, and the rules that make houses, ground and years. Rome stands for what they share."""

import gzip
import json
import re
import tempfile
from pathlib import Path

import numpy as np
import pytest
import shapely
import shapely.affinity
from made_up_city import LANDMARKS, write_city
from PIL import Image

from atlas.derivations import baghdad
from atlas.paths import REPO
from atlas.derivations.city import (
    buildings,
    built,
    ground,
    landmarks,
    lots,
    place,
    quarters,
    shores,
    today,
)
from atlas.derivations.city.buildings import HIP, RING, Building, inset, roofed
from atlas.derivations.baghdad import river as baghdad_river
from atlas.derivations.cairo import mosques as cairo_mosques
from atlas.derivations.cairo import river
from atlas.derivations.mexico_city import lake
from atlas.derivations.constantinople import mosques
from atlas.derivations.agra import river as agra_river
from atlas.derivations.delhi import mosques as delhi_mosques
from atlas.derivations.delhi import river as yamuna
from atlas.derivations.isfahan import fabric as isfahan_fabric
from atlas.derivations.isfahan import mosques as isfahan_mosques
from atlas.derivations.isfahan import river as zayandeh
from atlas.derivations.lisbon import churches as lisbon_churches
from atlas.derivations.lisbon import fabric as lisbon_fabric
from atlas.derivations.lisbon import modern as lisbon_modern
from atlas.derivations.paris import fabric as paris_fabric
from atlas.derivations.paris import modern
from atlas.derivations.rome import fabric
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def rome():
    with place.visit(place.ROME):
        yield


@pytest.fixture(params=place.CITIES, ids=lambda city: city.id)
def each(request):
    with place.visit(request.param):
        yield request.param


def flat(z=20.0):
    return ground.Ground(np.full((64, 64), z), np.full((64, 64), z))


def block(x, y, start, end=place.NOW, size=20.0, **more):
    return Building(shapely.box(x - size / 2, y - size / 2, x + size / 2, y + size / 2), "house", 10, start, end, **more)


def test_places_go_to_the_plane_and_back():
    assert place.spot([place.ROME.lat, place.ROME.lon]) == pytest.approx((0, 0))
    x, y = place.spot([place.ROME.lat + 0.01, place.ROME.lon + 0.01])
    assert (x, y) == pytest.approx((827.6, 1112), abs=1)
    assert place.to_globe(x, y) == pytest.approx((place.ROME.lon + 0.01, place.ROME.lat + 0.01))


def test_a_rectangle_faces_the_way_it_is_turned():
    # Front to the east: deep from west to east.
    west, south, east, north = place.rectangle(0, 0, width=10, depth=40, turn=90).bounds
    assert (east - west, north - south) == pytest.approx((40, 10))


def test_hand_written_years():
    assert [place.year(v) for v in (79, "509 BCE", "now")] == [79, -508, place.NOW]


def test_the_stages_and_the_population_run_forwards(each):
    stages = [place.year(s["year"]) for s in place.content("stages")]
    people = place.content("population")
    assert stages == sorted(set(stages)) and stages[0] == each.first
    years = [place.year(p["year"]) for p in people]
    assert years == sorted(set(years))
    assert all(0 < p["low"] <= p["high"] and p["kind"] in ("estimate", "count") and (p.get("source") or p.get("note")) for p in people)
    assert all(s["sources"] and s["text"] for s in place.content("stages"))


def by_hand() -> list[dict]:
    """The landmarks whose place is in the file. Those of Varanasi's bank get it from the river (test_varanasi.py)."""
    return [e for e in place.content("landmarks") if "ghat" not in e and "above" not in e]


def test_every_landmark_has_what_the_page_needs(each):
    entries = place.content("landmarks")
    assert len({e["id"] for e in entries}) == len(entries)
    for e in entries:
        assert e["rank"] in (1, 2, 3, 4) and e["evidence"] in ("standing", "excavated", "inferred"), e["id"]
        assert e["text"] and e["wiki"] and e["built"], e["id"]
    entries = by_hand()
    for e in entries:
        assert "at" in e or "osm" in e, e["id"]
        # Without it the page draws nothing of the church and says nothing.
        for shape in [e["shape"], *(p[3] for p in e["phases"] if len(p) > 3)]:
            assert shape["kind"] != "church" or "dome" not in shape or "along" in shape["dome"], e["id"]
            landmarks.check_roof(shape, e["id"])
    # Those without an outline from OpenStreetMap can be made here. Wrong shapes, looks and phases raise.
    made, land, _ = landmarks.landmarks([e for e in entries if "osm" not in e], [], flat())
    assert len(land) == sum(len(m["phases"]) for m in made)


def test_the_parts_of_a_landmark_lie_near_it(each):
    # Towers, spires, domes, porches and paths are [latitude, longitude]. Written in metres they stand thousands of km away.
    for e in by_hand():
        for shape in [e["shape"], *(p[3] for p in e["phases"] if len(p) > 3)]:
            if shape["kind"] == "bastions" and "trace" not in shape:
                continue
            if "at" in e:
                landmarks.placed(shape, *place.spot(e["at"]), of=e["id"])
            else:
                # Without the outline from OpenStreetMap the place is unknown here, but the parts must lie on the city's
                # ground. placed() checks the distance from the place when the city is derived.
                landmarks.placed(shape, 0, 0, of=e["id"], near=place.HALF * 2**0.5)


def test_a_part_written_in_metres_raises():
    shape = {"kind": "fort", "wall": 8, "towers": [[-42, -42, 10, 11], [42, -42, 10, 11], [42, 42, 10, 11]]}
    with pytest.raises(ValueError, match="camp: a part of its fort lies"):
        landmarks.placed(shape, 0, 0, of="camp")
    near = {**shape, "towers": [[place.ROME.lat + dy, place.ROME.lon + dx, 10, 11] for dy, dx in ((0, 0), (0.001, 0), (0, 0.001))]}
    assert landmarks.reach(landmarks.placed(near, 0, 0)) == pytest.approx(111, abs=1)


def test_phases_may_not_overlap():
    wrong = {**LANDMARKS[0], "phases": [[80, 1349, "whole"], [1300, "now", "ruin"]]}
    with pytest.raises(ValueError, match="overlap"):
        landmarks.landmarks([wrong], [], flat())


def test_a_roof_rises_over_the_outline():
    ring = np.array([(0, 0), (20, 0), (20, 10), (0, 10)], float)
    np.testing.assert_allclose(inset(ring, 2), [(2, 2), (18, 2), (18, 8), (2, 8)])
    assert roofed(block(0, 0, 100), 0.4).roof == HIP
    court = block(0, 0, 100, size=40)
    court.shape = lots.courtyard(court.shape, 8)
    assert len(court.shape.interiors) == 1 and roofed(court, 0.4).roof == RING


def test_a_pitched_roof_says_what_the_web_app_knows():
    good = {"kind": "facade", "height": 20, "colour": "brick", "roof": {"kind": "gable", "pitch": 55, "colour": "copper", "gables": "stepped", "dormers": True}}
    landmarks.check_roof(good, "castle")
    landmarks.check_roof({**good, "roof": {"kind": "hipped", "colour": "#b4dec8", "rise": 9}}, "castle")
    landmarks.check_roof({**good, "roof": "green"}, "castle")
    wrong = [{"kind": "mansard"}, {"kind": "gable", "pitch": 85}, {"kind": "gable", "colour": "gold"}, {"kind": "gable", "gables": "curved"},
             {"kind": "gable", "ridge": 3}, {"kind": "hipped", "rise": 0}]
    for roof in wrong:
        with pytest.raises(ValueError, match="castle: its roof is wrong"):
            landmarks.check_roof({**good, "roof": roof}, "castle")
    with pytest.raises(ValueError, match="a temple has no pitched roof"):
        landmarks.check_roof({"kind": "temple", "roof": {"kind": "gable"}}, "castle")


def test_the_name_of_a_landmark_stands_above_its_pitched_roof():
    shape = {"kind": "facade", "height": 20, "colour": "brick", "roof": {"kind": "hipped", "pitch": 45}}
    wing = shapely.box(-40, -6, 40, 6)
    assert landmarks.roof_top(shape, wing) == pytest.approx(20.7 + 6, abs=0.3)
    assert landmarks.roof_top({**shape, "roof": {"kind": "hipped", "rise": 3}}, wing) == pytest.approx(23.7)
    assert landmarks.roof_top({**shape, "width": 30, "depth": 10}, None) == pytest.approx(25.7)
    assert landmarks.roof_top({**shape, "roof": "iron"}, wing) == 0


def test_lots_fill_a_block_without_overlap():
    area = shapely.box(0, 0, 200, 120)
    found = list(lots.lots(area, block=4000, lot=300, gap=5, rng=np.random.default_rng(1)))
    assert 40 < len(found) < 110
    whole = shapely.union_all(found)
    assert area.buffer(1).contains(whole)
    assert sum(p.area for p in found) == pytest.approx(whole.area, rel=0.01)
    assert 0.7 < whole.area / area.area < 0.97


def test_the_box_around_a_shape_holds_it_and_is_the_smallest():
    turned = shapely.affinity.rotate(shapely.box(0, 0, 30, 10), 27)
    assert shapely.Polygon(lots.box_around(turned)).area == pytest.approx(300)
    rng = np.random.default_rng(3)
    for _ in range(300):
        shape = shapely.MultiPoint(rng.normal(size=(8, 2)) * (900, 200)).convex_hull
        box = shapely.Polygon(lots.box_around(shape))
        assert box.buffer(0.01).contains(shape)
        assert box.area <= shape.envelope.area * 1.0001


def test_land_lost_while_cutting_is_an_error(monkeypatch):
    # Once a box without area lost a third of the early city, and nothing said so.
    monkeypatch.setattr(lots, "box_around", lambda piece: np.array([(0, 0), (200, 0), (200, 2), (0, 2)], float))
    with pytest.raises(ValueError, match="got lost"):
        list(lots.halves(shapely.box(0, 0, 200, 120), 400, 5, np.random.default_rng(1)))


def test_no_quarter_of_the_ancient_city_is_left_out():
    geography = place.content("geography")
    river = shapely.box(-9000, -9000, -8999, -8999)
    found = fabric.ancient(geography, flat(30.0), river)
    for year, outline in ((-389, -599), (-150, -199), (150, 100)):
        shape = dict(lots.outlines(geography["growth"]))[outline]
        standing = shapely.STRtree([b.shape for b in found if b.start <= year < b.end and b.kind != "ruin"])
        opened = [place.area(s["area"]) for s in geography["gardens"] if place.year(s["from"]) <= year < place.year(s["to"])]
        inside = shape.difference(shapely.union_all(opened)).buffer(-70)
        west, south, east, north = inside.bounds
        spots = [p for x in np.arange(west, east, 60) for y in np.arange(south, north, 60) if inside.contains(p := shapely.Point(x, y))]
        bare = sum(not len(standing.query(p.buffer(60), predicate="intersects")) for p in spots)
        assert len(spots) > 200 and bare <= len(spots) * 0.01, year


def test_a_house_comes_between_the_outlines_around_it():
    entries = [{"year": -500, "circles": [{"at": [place.ROME.lat, place.ROME.lon], "radius": 100}]}, {"year": 100, "circles": [{"at": [place.ROME.lat, place.ROME.lon], "radius": 500}]}]
    growth = lots.Growth(entries, np.random.default_rng(1))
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
    assert today.started({"start_date": "1936-05-01"}, rng) == 1936
    assert 1501 <= today.started({"start_date": "C16"}, rng) <= 1600
    assert today.started({"start_date": "unknown"}, rng) is None and today.started({}, rng) is None
    assert today.number("12,5 m") == 12.5 and today.number("tall") is None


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
    cell = lambda x, y: codes[int((place.HALF - y) // step), int((x + place.HALF) // step)].tolist()
    years = [int(ground.year_code(np.array(y), s)) for y, s in ((-100, ground.OLD_YEARS), (500, ground.OLD_YEARS), (1950, ground.NEW_YEARS))]
    assert cell(5, 5) == [*years[:2], 0] and cell(3005, 5) == [0, 0, years[2]]
    assert cell(6000, 0) == cell(0, 3000) == cell(1000, 1000) == [0, 0, 0]


def test_the_pictures_at_half_size_pick_codes_and_keep_banks_and_canals(tmp_path):
    a, b, c, d = [10, 20, 30], [40, 50, 60], [70, 80, 90], [1, 2, 3]
    cover = np.array([[a, a, b, c], [b, c, d, c], [a, b, d, b], [a, a, c, a]], np.uint8)
    ground._save(tmp_path / "cover.webp", cover)
    half = np.asarray(Image.open(tmp_path / ground.write_half(tmp_path, "cover.webp", "codes")))
    # The codes most of the four share, the first where none do, and never a mix.
    assert half.tolist() == [[a, c], [a, d]]
    # Red: a bank at x = 40.5 cells, sloping two half metres a cell, and a canal one cell wide at x = 20. Alpha: strips.
    x = np.arange(64, dtype=float)
    red = np.clip(128 + 2 * (x - 40.5), 0, 255)
    red[20] = 140
    land = np.zeros((64, 64, 4), np.uint8)
    land[..., 0] = np.rint(red)
    land[..., 1] = np.rint(x * 2)
    land[..., 3] = np.where(x % 8 < 1, 0, 100 + 10 * (x // 8))
    ground._save(tmp_path / "land.webp", land)
    small = np.asarray(Image.open(tmp_path / ground.write_half(tmp_path, "land.webp", "land"))).astype(float)
    row = small[5, :, 0]
    # Linear sampling crosses 128 where the picture did: at x = 40.5, which is the middle of the copy's cell 20.
    crossing = next(i + (128 - row[i]) / (row[i + 1] - row[i]) for i in range(11, 31) if row[i] <= 128 < row[i + 1])
    assert crossing == pytest.approx(20, abs=0.05)
    assert row[10] > 128
    assert small[5, :, 1].tolist() == np.rint(x.reshape(32, 2).mean(axis=1) * 2).tolist()
    assert set(small[..., 3].ravel().tolist()) <= set(land[..., 3].ravel().tolist())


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


def test_a_city_is_only_known_while_it_is_visited():
    with place.visit(place.CONSTANTINOPLE):
        assert place.spot([41.0130, 28.9550]) == pytest.approx((0, 0))
    assert place.here() is place.ROME


def test_a_mosque_stands_behind_its_court():
    with place.visit(place.CONSTANTINOPLE):
        outline = place.rectangle(0, 0, 40, 80, turn=0)
        entry = {"turn": 0, "shape": {"kind": "mosque", "width": 40, "depth": 40, "height": 15, "dome": 20, "top": 30, "court": [40, 40]}}
        assert landmarks.spot_of(entry, outline) == pytest.approx((0, -20), abs=0.1)
        # An outline of the hall alone is its place.
        assert landmarks.spot_of(entry, place.rectangle(0, 0, 40, 45, turn=0)) == pytest.approx((0, 0), abs=0.1)


def test_the_sea_lies_to_the_right_of_the_coast():
    with place.visit(place.CONSTANTINOPLE):
        lon, lat = place.to_globe([0, 0], [20_000, -20_000])
        # Going south, the right hand is the west.
        coast = Feature("w1", {"natural": "coastline"}, shapely.LineString(np.column_stack([lon, lat])))
        water = shores.sea([coast], [], flat())
        assert water.contains(shapely.Point(-500, 0)) and not water.contains(shapely.Point(500, 0))


def test_won_land_is_water_until_its_year():
    shore = shores.Shores(shapely.box(-1000, -1000, 0, 1000), [(1580, shapely.box(0, -100, 100, 100)), (1958, shapely.box(0, 300, 100, 500))])
    harbour, road = shapely.Point(50, 0), shapely.Point(50, 400)
    assert shore.years == [1580, 1958]
    assert [(shore.before(y).contains(harbour), shore.before(y).contains(road)) for y in shore.years] == [(True, True), (False, True)]
    assert shore.land_since(harbour) == 1580 and shore.land_since(shapely.Point(500, 0)) is None


def test_the_sea_keeps_its_islands_and_loses_specks():
    water = shapely.box(0, 0, 500, 500).difference(shapely.union_all([shapely.box(100, 100, 120, 120), shapely.box(300, 300, 340, 340)]))
    left = shores.without_specks(water)
    assert left.contains(shapely.Point(110, 110)) and not left.contains(shapely.Point(320, 320))


def test_the_shores_of_constantinople_keep_its_monuments_dry():
    with place.visit(place.CONSTANTINOPLE):
        fills = [place.area(e["area"]) for e in place.content("geography")["fills"]]
        for entry in place.content("landmarks"):
            first = place.year(entry["phases"][0][0])
            if "at" in entry and entry.get("base") != "low" and first < 1100:
                assert not any(fill.contains(shapely.Point(place.spot(entry["at"]))) for fill in fills), entry["id"]


def test_a_quarter_empties_and_fills_lot_by_lot():
    quarter = quarters.Quarter("made up", shapely.box(0, 0, 1, 1), np.array([0, 100, 200, 300, 400]), np.array([0, 1, 0.2, 0.8, 0]), 360)
    rng = np.random.default_rng(1)
    assert len(quarter.spans(0.1, rng)) == 1 and len(quarter.spans(0.5, rng)) == 2 and len(quarter.spans(0.9, rng)) == 1
    ranks = rng.random(400)
    standing = sum(any(a <= 200 < b for a, b in quarter.spans(r, rng)) for r in ranks)
    assert standing / 400 == pytest.approx(0.2, abs=0.07)


def test_new_houses_share_out_as_the_built_ground_grew():
    row = np.array([0, 0, 0, 1000, 1000, 2000, 2000, 2000, 2000, 2000], float)
    years = built.years(np.tile(row, (200, 1)), np.linspace(0.001, 0.999, 200))
    assert years.min() >= 1985 and years.max() <= 2000
    assert np.mean(years <= 1990) == pytest.approx(0.5, abs=0.02)


def test_lesser_mosques_look_away_from_mecca():
    with place.visit(place.CONSTANTINOPLE):
        shape = shapely.geometry.polygon.orient(place.rectangle(0, 0, 18, 24, turn=325))
        row = today.Outline("w1.0", {"building": "mosque", "start_date": "1562"}, shape, shape.centroid)
        nothing = shapely.Polygon()
        (found,), names, land = mosques.minor([row], flat(), shapely.box(-99, -99, 99, 99), nothing, shores.Shores(nothing, []), nothing)
    assert found["turn"] == pytest.approx(325, abs=0.5) and found["phases"][0]["from"] == 1562
    assert names == {"w1.0"} and len(land) == 1


def test_a_steep_roof_goes_around_the_yard_and_stays_inside_the_house():
    outline = shapely.Polygon([(0, 0), (20, 0), (20, 20), (0, 20)], [[(8, 8), (8, 12), (12, 12), (12, 8)]])
    house = buildings.mansard(buildings.Building(outline, "haussmann", 18, 1870, place.NOW))
    assert house.roof == buildings.MANSARD and house.rise > 0 and house.inset > 0
    narrow = buildings.mansard(buildings.Building(place.rectangle(0, 0, 3, 20, 0).normalize().reverse(), "haussmann", 18, 1870, place.NOW))
    assert narrow.roof != buildings.MANSARD or narrow.inset < 1.5


def test_old_banks_hold_until_their_year():
    today, early, later = shapely.box(0, 0, 10, 1), shapely.box(0, 0, 10, 4), shapely.box(0, 0, 10, 2)
    waters = shores.Waters(today, [(1356, early), (1850, later)])
    assert waters.years == [1356, 1850]
    assert [waters.before(year).area for year in (-500, 1356, 1357, 1850)] == [40, 40, 20, 20]


def test_a_house_on_a_plot_ends_with_the_first_that_takes_its_ground():
    def house(x, start, end):
        return buildings.Building(place.rectangle(x, 0, 10, 10, 0).normalize().reverse(), "plastered", 12, start, end)

    old = [house(0, 1600, place.NOW), house(100, 1600, place.NOW), house(200, 1600, place.NOW)]
    new = [house(2, 1870, place.NOW), *(house(x, 1858, place.NOW) for x in (180, 182, 220, 222))]
    ends = {round(b.shape.centroid.x): b.end for b in paris_fabric.until(old, new, [(1853, shapely.box(90, -20, 110, 20))])}
    assert ends[0] == 1870
    assert 1850 <= ends[100] <= 1853
    # Nothing is known of the last one, so it went when its neighbours came.
    assert ends[200] == 1858


def test_round_years_are_spread_out_inside_their_period():
    rng = np.random.default_rng(1)
    years = [modern.drawn(1900, 3, rng) for _ in range(200)]
    low, high = modern.apur_buildings.PERIODS[3]
    assert min(years) >= max(low, 1894) and max(years) <= min(high, 1906) and len(set(years)) > 5


def test_a_course_of_the_river_is_as_wide_as_its_points_say():
    with place.visit(place.CAIRO):
        lat, lon = place.CAIRO.lat, place.CAIRO.lon
        course = river.channel([[lat - 0.05, lon, 400], [lat + 0.05, lon, 800]])
        _, south = place.spot([lat - 0.045, lon])
        _, north = place.spot([lat + 0.045, lon])
        widths = [course.intersection(shapely.LineString([(-2000, y), (2000, y)])).length for y in (south, north)]
    assert widths == pytest.approx([420, 780], abs=30)


def test_the_nile_leaves_its_landmarks_dry():
    """Every landmark stands on land in each phase, whichever way the river ran then. The Nilometer stands in it."""
    with place.visit(place.CAIRO):
        geography = place.content("geography")
        waters = river.waters(geography, shapely.Polygon(), shapely.Polygon())
        for entry in place.content("landmarks"):
            if "osm" in entry or entry["id"] == "nilometer":
                continue
            at = shapely.Point(place.spot(entry["at"]))
            for start, end, *_ in entry["phases"]:
                begins = -100_000
                for until, water in waters.ages:
                    if place.year(start) < until and place.year(end) > begins:
                        assert not water.contains(at), f"{entry['id']} stands in the river before {until}"
                    begins = until


def test_mosques_of_cairo_have_mecca_at_the_back():
    with place.visit(place.CAIRO):
        along = shapely.affinity.rotate(shapely.box(380, 490, 420, 510), 30)
        beside = shapely.affinity.translate(along, 200, 0)
        rows = [today.Outline("w1", {"building": "mosque"}, along, along.centroid), today.Outline("w2", {"building": "yes"}, beside, beside.centroid)]
        found, names, land = cairo_mosques.minor(rows, flat(), shapely.Point(0, 0).buffer(2000), shapely.Polygon())
    assert names == {"w1"} and len(found) == len(land) == 1
    assert abs(found[0]["turn"] - cairo_mosques.FRONT) <= 45
    assert found[0]["shape"]["kind"] == "cairene" and found[0]["phases"][0]["to"] == place.NOW


def test_the_yamuna_leaves_the_landmarks_of_delhi_dry():
    """Firozabad, Purana Qila and the Red Fort stood on the bank, but never in the river."""
    with place.visit(place.DELHI):
        geography = place.content("geography")
        waters = yamuna.waters(geography, shapely.Polygon(), shapely.Polygon())
        assert len(waters.ages) > 4
        for entry in place.content("landmarks"):
            if "osm" in entry or entry["id"] in ("signature-bridge", "raj-ghat"):
                continue
            at = shapely.Point(place.spot(entry["at"]))
            for start, end, *_ in entry["phases"]:
                begins = -100_000
                for until, water in waters.ages:
                    if place.year(start) < until and place.year(end) > begins:
                        assert not water.contains(at), f"{entry['id']} stands in the river before {until}"
                    begins = until


def test_mosques_of_delhi_face_east():
    with place.visit(place.DELHI):
        hall = shapely.affinity.rotate(shapely.box(380, 490, 410, 510), 10)
        rows = [today.Outline("w1", {"building": "mosque"}, hall, hall.centroid)]
        found, names, land = delhi_mosques.minor(rows, flat(), shapely.Point(0, 0).buffer(2000), shapely.Polygon())
    assert names == {"w1"} and len(found) == len(land) == 1
    assert abs(found[0]["turn"] - delhi_mosques.FRONT) <= 45
    assert found[0]["shape"]["kind"] == "masjid" and 1650 <= found[0]["phases"][0]["from"] <= 2015


def test_the_zayandeh_rud_flows_until_2000_and_is_dry_today():
    with place.visit(place.ISFAHAN):
        geography = place.content("geography")
        bed, pond = shapely.box(-5000, -1200, 5000, -1000), shapely.Point(0, 3000).buffer(100)
        waters, others = zayandeh.waters(geography, bed, [pond])
        assert waters.before(1600).contains(shapely.Point(0, -1100)) and waters.before(1600).contains(pond.centroid)
        assert not waters.before(2001).contains(shapely.Point(0, -1100))
        assert not waters.today.contains(shapely.Point(0, -1100)) and waters.today.contains(pond.centroid)
        assert others.equals(pond)


def test_mosques_of_isfahan_face_away_from_mecca():
    with place.visit(place.ISFAHAN):
        hall = shapely.affinity.rotate(shapely.box(380, 490, 420, 530), 12)
        rows = [today.Outline("w1", {"building": "mosque"}, hall, hall.centroid)]
        found, names, land = isfahan_mosques.minor(rows, flat(), shapely.Point(0, 0).buffer(2000), shapely.Polygon())
    assert names == {"w1"} and len(found) == len(land) == 1
    assert abs(found[0]["turn"] - isfahan_mosques.FRONT) <= 45
    assert found[0]["shape"]["kind"] == "iwan" and 1650 <= found[0]["phases"][0]["from"] <= 2015


def test_pigeon_towers_stand_among_the_fields_of_isfahan():
    with place.visit(place.ISFAHAN):
        geography = {"villages": [{"name": "A", "at": [32.70, 51.60], "radius": 150, "levels": [[600, 0], [1000, 0.3]], "dovecotes": 6}]}
        village = shapely.Point(place.spot([32.70, 51.60]))
        towers = isfahan_fabric.dovecotes(geography, shapely.Polygon(), village.buffer(300), [(100.0, 200.0)], flat())
    assert towers[0]["at"][:2] == [100.0, 200.0] and towers[0]["shape"]["kind"] == "dovecote"
    for tower in towers[1:]:
        assert 300 < village.distance(shapely.Point(tower["at"][:2])) < 1400
        assert 1580 <= tower["phases"][0]["from"] < tower["phases"][0]["to"] <= 2000


def test_land_under_a_pyramid_is_a_plain():
    """The model of roofs has the pyramid itself in it, which the landmark builds again."""
    with place.visit(place.CAIRO):
        steps = np.linspace(-place.HALF, place.HALF, 64)
        x, _ = np.meshgrid(steps, steps)
        plain = 20 + x / 1000
        hill = plain + 100 * (np.hypot(x, np.meshgrid(steps, steps)[1]) < 1500)
        model = ground.Ground(hill, hill)
        done = river.relief(model, model, shapely.Polygon(), shapely.box(-2500, -2500, 2500, 2500))
        assert float(done.at(0, 0)[0]) == pytest.approx(20, abs=1)


def test_rough_edges_still_meet_and_a_fort_with_a_town_takes_only_its_walls():
    left, right = shapely.box(0, 0, 500, 500), shapely.box(500, 0, 1000, 500)
    a, b = river.rough(left, 24, 190), river.rough(right, 24, 190)
    assert a.intersection(b).area < 1 and shapely.union_all([a, b]).area == pytest.approx(a.area + b.area, abs=1)
    assert 2 < a.hausdorff_distance(left) < 40
    fort = {"kind": "fort", "wall": 10, "towers": [[-50, -50, 8, 15], [50, -50, 8, 15], [50, 50, 8, 15], [-50, 50, 8, 15]]}
    middle = shapely.Point(0, 0)
    assert landmarks.footprint(fort, "whole", 0, 0, 0, None).contains(middle)
    assert not landmarks.footprint({**fort, "town": True}, "whole", 0, 0, 0, None).contains(middle)


def test_the_walls_of_the_round_city_are_circles():
    with place.visit(place.BAGHDAD):
        geography = baghdad.rounded(place.content("geography"))
        middle = np.array(place.spot(geography["round"]["at"]))
        rings = [w for w in geography["walls"] if "circle" in w]
        assert len(rings) == 3
        for wall in rings:
            spots = np.array([place.spot(p) for p in wall["points"]])
            assert np.hypot(*(spots - middle).T) == pytest.approx(wall["circle"], abs=1)


def test_the_canals_of_baghdad_leave_its_landmarks_dry():
    """No landmark stands in a canal or in the ditch of the round city while they hold water."""
    with place.visit(place.BAGHDAD):
        geography = place.content("geography")
        lines = [*baghdad_river.canals(geography), baghdad_river.moat(geography)]
        for entry in place.content("landmarks"):
            if "at" not in entry:
                continue
            at = shapely.Point(place.spot(entry["at"]))
            for start, end, *_ in entry["phases"]:
                for shape, first, last in lines:
                    if place.year(start) < last and place.year(end) > first:
                        assert not shape.buffer(8).contains(at), entry["id"]


def test_heights_of_a_high_city_fit_its_code():
    """Mexico City lies 2,240 metres up, far above the heights that the default lowest one lets 16 bits hold."""
    with place.visit(place.MEXICO_CITY), tempfile.TemporaryDirectory() as folder:
        grid = np.full((8, 8), 2240.37)
        ground.write_heights(Path(folder) / "ground.webp", grid)
        pixels = np.asarray(Image.open(Path(folder) / "ground.webp")).astype(int)
        code = pixels[..., 0] * 256 + pixels[..., 1]
        assert code * ground.STEP + place.MEXICO_CITY.low == pytest.approx(grid, abs=ground.STEP)


def test_the_lake_shrinks_and_its_islands_and_bed_are_land():
    """Tenochtitlan is an island in 1519 and stands on land in 1700, and the lake is gone before today."""
    with place.visit(place.MEXICO_CITY):
        steps = np.linspace(-place.HALF, place.HALF, 260)
        x, y = np.meshgrid(steps, -steps)
        # A bowl that is lowest east of the middle, as the valley is.
        bowl = 2225 + 3e-7 * ((x - 3000) ** 2 + y**2)
        geography = place.content("geography")
        found = lake.lake(geography, ground.Ground(bowl, bowl[100:160, 100:160]))
        templo, south = shapely.Point(place.spot([19.4351, -99.1314])), shapely.Point(place.spot([19.418, -99.136]))
        east = shapely.Point(place.spot([19.43, -99.07]))
        assert found.at(1420).contains(south) and not found.at(1519).contains(south) and found.at(1519).contains(east)
        assert not found.at(1700).contains(templo) and found.at(1700).contains(east)
        assert found.at(1630).contains(templo), "the flood of 1629 covers the city"
        assert not found.at(2020).contains(east)
        assert lake.Dry(found).since(templo) < 1325
        levelled = lake.levelled(ground.Ground(bowl, bowl[100:160, 100:160]), found)
        assert float(levelled.at(*east.coords[0])[0]) == pytest.approx(geography["lake"]["level"], abs=0.01)


def test_houses_of_a_city_above_3276_metres_count_from_its_datum(tmp_path):
    """Cusco lies 3,400 metres up, higher than 16 bits of decimetres reach, so its tiles count from its datum."""
    with place.visit(place.CUSCO):
        house = Building(place.rectangle(5, 5, 10, 10, 0).normalize().reverse(), "courtyard", 8, 1700, place.NOW)
        buildings.write(tmp_path, [house], np.empty((0, 6)), flat(3401.5))
        numbers = np.frombuffer(gzip.decompress(next(tmp_path.glob("*.bin")).read_bytes()), "<i2")
        assert numbers[4 + 4] == 0 and numbers[4 + 5] == 15, "foot and floor in decimetres above 3,400 metres"


def test_terraces_follow_the_lines_of_equal_height():
    from atlas.derivations.cusco import terraces

    with place.visit(place.CUSCO):
        steps = np.linspace(-place.HALF, place.HALF, 400)
        x, y = np.meshgrid(steps, -steps)
        slope = ground.Ground(3400 + 0.2 * y, 3400 + 0.2 * y[150:250, 150:250])
        lines = terraces.contours(shapely.box(-200, -200, 200, 200), slope, 3.0)
        assert len(lines) > 20
        for line in lines:
            points = np.array(line.coords)
            assert np.ptp(slope.at(points[:, 0], points[:, 1])) < 1.5


def test_the_huatanay_winds_until_its_channel_and_early_farms_gather_in_hamlets():
    from atlas.derivations.cusco import fabric, rivers

    with place.visit(place.CUSCO):
        river = shapely.LineString([(-3000, -2000), (3000, -2600)]).buffer(5, cap_style="flat")
        waters = rivers.waters(place.content("geography"), river)
        old, now = waters.before(1900), waters.today
        assert now.equals(river) and old.area > river.area * 1.5 and not old.buffer(1).contains(river)
        # Farms of a few houses, some lots only fields and some larger groups, so they do not stand evenly.
        rng, lot = np.random.default_rng(3), shapely.box(0, 0, 40, 40)
        counts = [len([h for h in fabric.homestead(lot, 1100, 1440, rng) if h.height > 1.5]) for _ in range(60)]
        assert counts.count(0) >= 5 and max(counts) >= 5 and sum(2 <= c <= 4 for c in counts) >= 20
        # Farms gather in hamlets with empty land between, and each hamlet gets a corral.
        hamlets = fabric.Hamlets(place.content("geography"))
        held = [hamlets.holds(shapely.box(x, y, x + 20, y + 20), 1100, 1440) for x in range(-3000, 3000, 20) for y in range(-3000, -2400, 20)]
        pens, _ = hamlets.around()
        assert 0.05 < np.mean(held) < 0.5 and len(pens) >= len(hamlets.lived)


def test_the_earthquake_of_1755_ends_the_houses_of_the_baixa():
    with place.visit(place.LISBON):
        geography = place.content("geography")
        houses = lisbon_fabric.baixa(geography, shapely.Polygon())
        assert houses and all(h.end <= lisbon_fabric.QUAKE for h in houses)
        rng = np.random.default_rng(1)
        lot = shapely.box(0, 0, 12, 20)
        before = list(lisbon_modern.before(lot, 1500, 1790, [lisbon_modern.QUAKE], rng))
        assert before and not any(h.start < lisbon_modern.QUAKE < h.end for h in before)


def test_land_won_from_the_tagus_since_the_1860s_ends_in_upright_quays():
    from atlas.derivations.lisbon import quays

    def corners(x0, x1):
        return [[38.712 + y / 111_190, -9.14 + x / 86_700] for x, y in ((x0, -1200), (x1, -1200), (x1, -800), (x0, -800))]

    with place.visit(place.LISBON):
        water = shapely.box(-2000, -3000, 2000, -1000)
        walls, paved = quays.quays({"fills": [{"year": 1900, "area": corners(-500, 500)}, {"year": 1700, "area": corners(1000, 1500)}]}, water, flat(4.0))
        assert len(walls) == 1 and walls[0]["from"] == 1902 and len(paved) == 1
        points = np.array(walls[0]["points"])
        assert np.all(np.abs(points[:, 1] + 1000) < 1) and np.ptp(points[:, 0]) > 900
        assert np.all(points[:, 2] < 0) and np.all(points[:, 3] == 4.0), "from below the water up to the ground behind"
        assert paved[0][0].area > 900 * 15 and not paved[0][0].intersects(water.buffer(-1))


def test_houses_on_land_won_from_the_tagus_come_after_it():
    with place.visit(place.LISBON):
        sea = shapely.box(-2000, -3000, 2000, -1000)
        won = shapely.box(-2000, -1000, 2000, -900)
        shore = shores.Shores(sea, [(1867, won)])
        houses = lisbon_fabric.dry([block(0, -950, 1500, 1990), block(0, -800, 1500, 1990)], shore)
        assert [h.start for h in houses][1] == 1500 and 1867 < houses[0].start < 1890


def test_a_lesser_church_of_lisbon_faces_its_street():
    with place.visit(place.LISBON):
        nave = shapely.box(-6, 0, 6, 30)
        rows = [today.Outline("w1", {"building": "church"}, nave, nave.centroid)]
        streets = shapely.STRtree([shapely.LineString([(-50, 40), (50, 40)])])
        found, names, land = lisbon_churches.minor(rows, flat(), shapely.Polygon(), shapely.Polygon(), streets)
    assert names == {"w1"} and len(found) == len(land) == 1
    assert found[0]["shape"]["kind"] == "baroque" and found[0]["turn"] == pytest.approx(0, abs=1)


def test_a_city_with_silt_in_its_land_picture_draws_it():
    # write_land(silt=...) lowers the alpha of the land picture, and only a ground with `silt` reads it as silt.
    for city in place.CITIES:
        passes = any("silt=" in f.read_text() for f in (REPO / "pipeline/src/atlas/derivations" / city.id).rglob("*.py"))
        sets = re.search(r"^\s*silt:\s*1\b", (REPO / "web/src/city/grounds" / f"{city.id}.ts").read_text(), re.M) is not None
        assert passes == sets, city.id


def test_the_fuller_yamuna_of_agra_stops_at_the_walls_on_its_bank():
    with place.visit(place.AGRA):
        geography = {"river": {"wider": 30, "until": 1874, "banks": []}}
        water = shapely.box(-100, -2000, 100, 2000)
        fort = shapely.box(100, -50, 300, 50)
        waters = agra_river.waters(geography, water, water, fort)
        (until, old), (later, now) = waters.ages
        assert until == 1874 and later > until and now.equals(water)
        assert old.contains(shapely.Point(115, 500)) and not old.intersects(fort)


def test_heights_of_a_city_among_high_peaks_keep_its_river_and_its_peaks():
    """Machu Picchu's ground spans 1,260 to 5,100 metres, more than 16 bits of 2 cm hold, so it stores steps of 6 cm."""
    city = place.MACHU_PICCHU
    with place.visit(city), tempfile.TemporaryDirectory() as folder:
        grid = np.array([[1261.33, 2430.0], [4210.5, 5124.07]])
        ground.write_heights(Path(folder) / "ground.webp", grid)
        pixels = np.asarray(Image.open(Path(folder) / "ground.webp")).astype(int)
        code = pixels[..., 0] * 256 + pixels[..., 1]
        assert code * city.step + city.low == pytest.approx(grid, abs=city.step)


def test_a_peak_rises_to_its_height_and_leaves_the_ground_around_it():
    from atlas.derivations import machu_picchu

    with place.visit(place.MACHU_PICCHU):
        low = ground.Ground(np.full((ground.CELLS,) * 2, 2400.0), np.full((ground.INNER_CELLS,) * 2, 2400.0))
        spot = place.to_globe(100.0, 200.0)
        peak = {"at": [spot[1], spot[0]], "height": 2693, "slope": 1.2}
        raised = machu_picchu.peaked(low, [peak])
        assert raised.at([100.0], [200.0])[0] == pytest.approx(2693, abs=10)
        assert raised.at([100.0, 1000.0], [600.0, 200.0]) == pytest.approx([2400, 2400])
