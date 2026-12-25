"""The ways of a happening's people along the streets of its city."""

import json
import math

import pytest
import shapely
from test_happenings import EVENT, made

from atlas.derivations import happening_ways, happenings
from atlas.derivations.happening_ways import Streets

line = lambda *points: shapely.LineString(points)
# A street east, one north from its end, and one back west, whose ends stop at the edge of the next.
SQUARE = [(line((0, 0), (200, 0)), 1.0), (line((203, 6), (203, 100)), 1.0), (line((198, 104), (0, 104)), 1.0)]


def length(a, way, b):
    points = [a, *way, b]
    return sum(math.dist(p, q) for p, q in zip(points, points[1:]))


def test_people_go_around_the_block_and_not_through_it():
    net = Streets(SQUARE)
    a, b = (50, -8), (50, 112)
    way = net.way(a, b)
    assert 400 < length(a, way, b) < 440
    streets = shapely.union_all([s for s, _ in SQUARE]).buffer(7)
    assert streets.covers(line(*way))
    # The same way back.
    assert length(b, net.way(b, a), a) == pytest.approx(length(a, way, b), abs=1)


def test_an_alley_shortens_the_way_and_a_guessed_street_only_a_long_one():
    a, b = (50, 0), (50, 104)
    assert length(a, Streets(SQUARE, [line((50, 0), (50, 104))]).way(a, b), b) == pytest.approx(104, abs=1)
    # 104 metres against 410, so the guess is taken at twice its length, and not where the real way is 160 long.
    guess = (line((50, 0), (50, 104)), 2.0)
    assert length(a, Streets([*SQUARE, guess]).way(a, b), b) == pytest.approx(104, abs=1)
    c, d = (175, 0), (175, 104)
    near = Streets([*SQUARE, (line((175, 0), (175, 104)), 2.0)])
    assert length(c, near.way(c, d), d) > 150


def test_a_few_steps_and_a_single_street_need_no_corners():
    net = Streets(SQUARE)
    assert net.way((50, 0), (50, 10)) == []
    way = net.way((20, -5), (150, -5))
    assert length((20, -5), way, (150, -5)) == pytest.approx(140, abs=1)


def test_a_street_without_a_way_out_is_not_used():
    lonely = (line((40, 50), (60, 50)), 1.0)
    way = Streets([*SQUARE, lonely]).way((50, 45), (150, 0))
    assert all(abs(y - 50) > 5 for _, y in way)


def test_a_story_in_the_streets_needs_the_way_of_each_stretch(tmp_path, monkeypatch):
    a, b, c = [12.48, 41.89], [12.481, 41.89], [12.485, 41.89]
    host = {**EVENT["people"][0], "track": [{"t": "-44-03-14T20:00", "at": a}, {"t": "-44-03-14T20:05", "at": b}, {"t": "-44-03-15T08:00", "at": c}],
            "events": [{"t": "-44-03-14T20:05", "kind": "leaves"}]}
    found, faults = made(tmp_path, monkeypatch, streets=True, people=[host])
    # Not the stretch in which the host is off the map.
    assert len(faults) == 1 and "host has no way for 12.48,41.89>12.481,41.89" in faults[0]
    (tmp_path / "ways").mkdir()
    (tmp_path / "ways" / "a-meeting.json").write_text(json.dumps({"12.48,41.89>12.481,41.89": [[12.4805, 41.8901]]}))
    [one], faults = happenings.everything()
    assert faults == []
    track = happenings.written(one)["people"][0]["track"]
    assert track[0]["way"] == [[12.4805, 41.8901]] and "way" not in track[1]


def test_a_time_is_the_one_that_was_told_or_the_map_says_why(tmp_path, monkeypatch):
    def host(**fields):
        return [{**EVENT["people"][0], "track": [{"t": "-44-03-14T20:05", "at": [12.48, 41.89], "note": "Dinner.", **fields}], "events": []}]

    found, faults = made(tmp_path, monkeypatch, people=host(told=["about eight", "20:00"]))
    assert found == [] and "does not stand at the time told (about eight)" in faults[0]
    [one], faults = made(tmp_path, monkeypatch, people=host(told=["about eight", "20:00"], moved="He had no watch"))
    point = happenings.written(one)["people"][0]["track"][0]
    assert faults == [] and (point["told"], point["moved"]) == ("about eight", "He had no watch") and happenings.written(one)["reported"]
    # Between the first and the last time that the words can mean, there is nothing to explain.
    [one], faults = made(tmp_path, monkeypatch, people=host(told=["between eight and ten past", "20:00", "20:10"]))
    assert faults == []
    for fields, fault in [({"told": ["eight", "20:00", "20:10"], "moved": "Why"}, "nothing to explain"), ({"moved": "Why"}, "which is missing"),
                          ({"route": "told"}, "a route is one along `streets`")]:
        found, faults = made(tmp_path, monkeypatch, people=host(**fields))
        assert found == [] and fault in faults[0]


def test_nobody_in_the_streets_of_a_story_is_faster_than_a_runner():
    for one in happenings.everything()[0]:
        known = happenings.ways(one)
        for a, b, told in happenings.stretches(one) if one.streets else []:
            metres = lambda p, q: math.hypot((p[0] - q[0]) * math.cos(math.radians(p[1])), p[1] - q[1]) * 111_195
            points = [a, *known[happenings.ways_of(a, b)], b]
            long = sum(metres(p, q) for p, q in zip(points, points[1:]))
            for who, minutes, when in told:
                assert long / minutes < 1.2 * happening_ways.RUN, (one.id, who, when)
