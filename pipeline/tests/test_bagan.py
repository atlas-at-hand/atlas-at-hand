"""Bagan: which outlines count as monuments, what is built on them, the years they get, and the city of wood."""

import numpy as np
import pytest
import shapely

from atlas.derivations import bagan
from atlas.derivations.bagan import houses, monuments
from atlas.derivations.city import place, quarters, today
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.BAGAN):
        yield


def feature(name: str, x: float, y: float, side: float, **tags) -> Feature:
    lon, lat = place.to_globe(*np.array(shapely.box(x, y, x + side, y + side).exterior.coords).T)
    return Feature(name, {"building": "yes", **tags}, shapely.Polygon(np.column_stack([lon, lat])))


@pytest.fixture(scope="module")
def geography():
    with place.visit(place.BAGAN):
        return bagan.content()


def test_an_outline_without_a_tag_counts_only_away_from_houses(geography):
    ruin = feature("w1", 300, 300, 8, historic="ruins")
    lone, crowded = feature("w2", 600, 300, 8), feature("w3", 900, -600, 8)
    far = feature("w4", 9000, 9000, 8)
    homes = [shapely.Point(900 + i * 9, -590) for i in range(5)]
    assert [f.id for f in monuments.found([ruin, lone, crowded, far], homes, geography)] == ["w1", "w2"]


def test_monuments_are_built_by_the_kings_and_later_in_the_east(geography):
    rng = np.random.default_rng(1)
    river, east = shapely.Point(-1200, -1200), shapely.Point(3300, 0)
    first, last = (np.array([monuments.built(at, geography, rng) for _ in range(600)]) for at in (river, east))
    old = first < 1700
    assert 0.9 < old.mean() < 0.98 and first[old].min() >= 1040 and first[old].max() <= 1297
    assert np.median(first[old]) + 60 < np.median(last[last < 1700])


def test_a_year_on_the_map_counts_and_a_century_does_not(geography):
    dated, not_dated = feature("w1", 300, 300, 12, historic="ruins", date_start="1102"), feature("w2", 500, 300, 12, historic="ruins", date_start="12th Century")
    nothing = shapely.Polygon()
    for one, exact in ((dated, True), (not_dated, False)):
        out, _ = monuments.lesser([one], [], nothing, nothing, {**geography, "monuments": {**geography["monuments"], "lost": 0}})
        assert (min(b.start for b in out) == 1102) == exact


def test_a_monument_stands_white_and_then_in_bare_brick_without_gaps():
    for seed in range(40):
        rng = np.random.default_rng(seed)
        out = monuments._made(shapely.box(0, 0, 14, 14), 1190, rng)
        body = sorted((b.start, b.end, b.kind) for b in out if b.shape.area > 150)
        ground = [b for b in body if b[0] == 1190]
        assert ground and all(kind == "pagan_white" for *_, kind in ground)
        assert max(end for _, end, _ in body) == place.NOW and all(a < b for a, b, _ in body)
        # A point that is there has a rise, and no two of its ages lie over each other.
        points = sorted({(b.start, b.end) for b in out if b.rise})
        assert all(a[1] <= b[0] for a, b in zip(points, points[1:]))


def test_shapes_decide_what_a_monument_is():
    rng = np.random.default_rng(3)
    long = monuments._made(shapely.box(0, 0, 30, 12), 1200, rng)
    assert not any(b.rise for b in long)
    circle = shapely.Point(0, 0).buffer(6)
    round_ = monuments._made(circle, 1200, rng)
    # A round one is a pagoda without square terraces.
    assert any(b.rise for b in round_) and all(b.shape.area <= circle.area * 1.01 for b in round_)


def test_the_lost_monuments_keep_off_the_known_ones_and_end_before_1900(geography):
    known = [shapely.box(x, y, x + 8, y + 8) for x in range(0, 400, 80) for y in range(0, 400, 80)]
    rules = {**geography, "monuments": {**geography["monuments"], "lost": 60}}
    lost = monuments._lost(known, shapely.box(-50, 100, 500, 110), rules, np.random.default_rng(5))
    assert lost and all(b.end <= 1900 for b in lost)
    ground = shapely.union_all(known + [shapely.box(-50, 100, 500, 110)])
    assert not any(b.shape.intersects(ground) for b in lost)


def test_the_royal_city_is_of_teak_and_bamboo():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 36, 36)
    assert {houses.house("teak", lot, 1100, 1150, rng).kind for _ in range(60)} == {"itaya", "kayabuki"}
    assert {houses.house("bamboo", lot, 1100, 1150, rng).kind for _ in range(60)} == {"kayabuki"}
    with pytest.raises(ValueError, match="no house of style"):
        houses.house("palace", lot, 1100, 1150, rng)


def test_new_bagan_is_not_older_than_the_move():
    new, old = shapely.box(-600, -3700, -590, -3690), shapely.box(3700, 3500, 3710, 3510)
    years = [[houses.dated(today.Outline(f"a-{i}.0.0", {"building": "yes"}, shape, shape.centroid), 1000, 4).start for i in range(80)] for shape in (new, old)]
    assert min(years[0]) >= houses.MOVED > min(years[1])


def test_old_bagan_empties_in_1990(geography):
    (village,) = quarters.quarters([t for t in geography["towns"] if t["name"] == "Village of Old Bagan"])
    ends = {end for i in range(200) for start, end in village.spans(0.05, np.random.default_rng(i)) if start < 1990 <= end}
    assert ends <= {1990, 1991}


def test_paths_run_where_roads_were_built_later():
    road = {"points": [[0, 0], [10, 0]], "width": 12, "surface": "asphalt", "from": 1960, "to": 2026}
    earth, tar = bagan.paths([road])
    assert (earth["from"], earth["to"], earth["surface"]) == (bagan.PATHS_FROM, 1960, "earth") and tar["from"] == 1960
    assert len(bagan.paths([{**road, "from": 1990}])) == 1


def test_a_point_is_a_monument_unless_an_outline_stands_there(geography):
    nothing = shapely.Polygon()
    rules = {**geography, "monuments": {**geography["monuments"], "lost": 0}}
    dots = [("n1", 306.0, 306.0), ("n2", 420.0, 306.0), ("n3", 9000.0, 9000.0)]
    _, grounds = monuments.lesser([feature("w1", 300, 300, 12, historic="ruins")], dots, nothing, nothing, rules)
    assert len(grounds) == 2 and grounds[1].contains(shapely.Point(420, 306))


def test_new_bagan_has_houses_in_the_year_of_the_move_and_none_before():
    lots = [place.rectangle(-600 + i * 14, -3500, 10, 9, 0) for i in range(80)]
    years = [houses.dated(today.Outline(f"w{i}", {}, lot, lot.centroid), 1975, 2000).start for i, lot in enumerate(lots)]
    assert min(years) == houses.MOVED and 20 < years.count(houses.MOVED) < 55
