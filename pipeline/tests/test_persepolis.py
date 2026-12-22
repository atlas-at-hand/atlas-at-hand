"""Persepolis: the slope before the terrace, the halls on it, the tombs in the cliff, and today's houses by the growth of Marvdasht."""

import numpy as np
import pytest
import shapely

from atlas.derivations import persepolis
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.persepolis import modern
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.PERSEPOLIS):
        yield


def entry(name: str) -> dict:
    return next(e for e in place.content("landmarks") if e["id"] == name)


def test_the_terrace_has_the_published_size_and_carries_the_halls_inside_its_walls():
    terrace = place.area(entry("terrace")["shape"]["trace"])
    # About 450 by 300 metres, and 125,000 square metres.
    assert terrace.area == pytest.approx(125_000, rel=0.08)
    for name in ("gate-of-all-nations", "apadana", "tachara", "hadish", "tripylon", "hundred-columns", "treasury", "queens-quarters", "hall-of-32-columns", "palace-artaxerxes-i"):
        e = entry(name)
        x, y = place.spot(e["at"])
        shape = landmarks.footprint(landmarks.placed(e["shape"], x, y, None, name), "whole", x, y, e["turn"], None)
        assert shape.difference(terrace).area < 0.04 * shape.area, name


def test_the_halls_do_not_stand_in_each_other():
    shapes = {}
    for e in place.content("landmarks"):
        if e["shape"]["kind"] == "apadana" and "level" in e:
            x, y = place.spot(e["at"])
            shapes[e["id"]] = landmarks.footprint(landmarks.placed(e["shape"], x, y, None, e["id"]), "whole", x, y, e["turn"], None)
    names = sorted(shapes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert shapes[a].intersection(shapes[b]).area < 0.06 * min(shapes[a].area, shapes[b].area), (a, b)


def test_before_the_terrace_the_ground_slopes_from_the_plain_to_the_hill():
    n = 400
    half = 1000.0
    x, y = ground.centres(half, n)
    outline = shapely.box(-150, -200, 150, 200)
    # A plain in the west, a hill in the east, and the walls of the terrace between them, blurred by the satellite.
    slope = np.where(x > 150, 12 + (x - 150) * 0.2, 0.0)
    away = shapely.distance(outline, shapely.points(x.ravel(), y.ravel())).reshape(x.shape)
    grid = np.maximum(slope, np.clip(12 - away * 0.4, 0, 12))
    out = persepolis.before_terrace(grid, half, outline, 12.0)
    inside = away == 0
    assert out[inside].max() <= 12.0 - persepolis.UNDER + 1e-6
    assert out[inside & (x < -100)].max() < 6
    assert np.array_equal(out[away > 200], grid[away > 200])


def test_ground_before_a_cliff_is_cut_down_to_its_level_and_no_ground_is_raised():
    x, y = ground.centres(500.0, 200)
    grid = np.where(y > 0, 60.0, 20.0)
    grid[(x > 200) & (y < 0)] = 5.0
    out = persepolis.cleared_ground(grid, 500.0, [(shapely.box(-100, -60, 100, 40), 10.0)])
    inside = (np.abs(x) < 95) & (y > -55) & (y < 35)
    assert out[inside].max() == pytest.approx(10.0)
    assert (out <= grid).all()
    assert out[(x < -200)].min() == 20.0


def test_the_tombs_lie_in_the_cliff_from_left_to_right():
    cliff = place.line(entry("rostam-cliff")["shape"]["path"])
    tombs = [shapely.Point(place.spot(entry(name)["at"])) for name in ("tomb-darius-ii", "tomb-artaxerxes-i", "tomb-darius-i", "tomb-xerxes")]
    assert all(cliff.distance(t) < 2 for t in tombs)
    along = [cliff.project(t) for t in tombs]
    assert along == sorted(along)
    # That of Xerxes is about a hundred metres from that of Darius.
    assert 75 < along[3] - along[2] < 105


def test_fewer_columns_of_the_apadana_stand_in_each_age_until_the_last_is_put_up_again():
    phases = entry("apadana")["phases"]
    left = [(p[3] if len(p) > 3 else entry("apadana")["shape"])["standing"] for p in phases if p[2] in ("ruin", "floor")]
    assert left[:-1] == sorted(left[:-1], reverse=True)
    assert (left[-2], left[-1]) == (13, 14)


def test_stream_beds_in_the_hills_are_left_out_but_not_the_rivers():
    line = shapely.LineString([(52.9, 29.95), (52.91, 29.95)])
    assert persepolis.ravine(Feature("w1", {"waterway": "stream", "intermittent": "yes"}, line))
    assert not persepolis.ravine(Feature("w2", {"waterway": "river", "intermittent": "yes"}, line))


def test_a_house_on_a_slanting_lot_keeps_the_corners_of_the_lot():
    lot = shapely.affinity.rotate(shapely.box(0, 0, 12, 20), 40)
    house = modern.along_street(lot)
    assert len(house.exterior.coords) == 5
    assert house.area == pytest.approx(0.62 * lot.area, rel=0.15)
    assert house.centroid.y > lot.centroid.y
