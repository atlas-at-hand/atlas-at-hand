"""The ground of the battles in content/battlefields, on made-up hills and shapes."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import shapely
from pydantic import ValidationError

from atlas.derivations import battlegrounds
from atlas.derivations.battlegrounds import Ground, Shape
from atlas.importers import osm

BOX = (10.0, 50.0, 10.1, 50.05)
MIDDLE = [10.05, 50.025]


def ground(**changes) -> Ground:
    return Ground.model_validate({
        "id": "made-up", "box": BOX, "cover": "ploughland", "cover_basis": "It is winter.", "openstreetmap": "openstreetmap-greece-2026",
        "features": [{"kind": "hill", "name": "The hill", "at": MIDDLE, "basis": "A map"}], "notes": ["Nobody was there."], "sources": [{"title": "A book"}], **changes})


def test_the_files_have_no_faults():
    assert battlegrounds.everything()[1] == []


def test_a_shape_says_once_where_it_lies_and_what_it_is():
    with pytest.raises(ValidationError, match="exactly one"):
        Shape(kind="road", basis="A map", line=[[10, 50], [10.1, 50]], osm=["A road"])
    with pytest.raises(ValidationError, match="cannot have that shape"):
        ground(features=[{"kind": "village", "basis": "A map", "line": [[10, 50], [10.1, 50]]}])
    with pytest.raises(ValidationError, match="no cover"):
        ground(cover="tarmac")
    with pytest.raises(ValidationError, match="basis"):
        ground(features=[{"kind": "hill", "at": MIDDLE}])


def test_what_is_younger_comes_only_by_its_number():
    line = shapely.LineString([[10, 50.02], [10.1, 50.02]])
    features = [osm.Feature("w1", {"highway": "motorway", "name": "Old road"}, line), osm.Feature("w2", {"waterway": "stream", "name": "Brook"}, line)]
    road = lambda osm: battlegrounds.placed(Shape(kind="road", basis="A map", osm=osm), BOX, features)
    with pytest.raises(ValueError, match="no line 'Old road'"):
        road(["Old road"])
    assert road(["w1"]).length == pytest.approx(0.1)
    assert battlegrounds.placed(Shape(kind="stream", basis="A map", osm=["Brook"]), BOX, features).length == pytest.approx(0.1)


def test_a_shore_can_be_moved():
    # The sea lies right of the coast's way: here in the south.
    features = [osm.Feature("w1", {"natural": "coastline"}, shapely.LineString([[9.9, 50.01], [10.2, 50.01]]).reverse())]
    square = lambda x, y: [[x, y], [x + 0.01, y], [x + 0.01, y + 0.005], [x, y + 0.005]]
    sea = lambda **moved: battlegrounds.placed(Shape(kind="water", sea=True, basis="A map", **moved), BOX, features)
    plain = sea()
    south = plain.contains(shapely.Point(10.05, 50.001))
    y = 50.03 if south else 50.001
    assert plain.area in (pytest.approx(0.001), pytest.approx(0.004))
    assert sea(plus=[square(10.05, y)]).area == pytest.approx(plain.area + 0.00005)
    assert sea(minus=[square(10.05, 50.001 if south else 50.03)]).area == pytest.approx(plain.area - 0.00005)


def test_a_gap_in_the_coast_can_be_filled_and_the_sea_can_freeze():
    # The extract has the coast to 10.05 only. The land lies on its left, in the north.
    features = [osm.Feature("w1", {"natural": "coastline"}, shapely.LineString([[9.9, 50.01], [10.05, 50.01]]))]
    whole = [osm.Feature("w1", {"natural": "coastline"}, shapely.LineString([[9.9, 50.01], [10.05, 50.01], [10.2, 50.01]]))]
    ice = lambda features, **more: battlegrounds.placed(Shape(kind="ice", sea=True, basis="A map", **more), BOX, features)
    # Its end lies some hundred metres off, and still joins.
    assert ice(features, coast=[[(10.051, 50.011), (10.2, 50.01)]]).area == pytest.approx(ice(whole).area)
    with pytest.raises(ValidationError, match="coastline of the sea"):
        Shape(kind="water", polygon=[(10, 50), (10.1, 50), (10.1, 50.1)], coast=[[(10, 50), (10.1, 50)]], basis="A map")
    with pytest.raises(ValidationError, match="frozen"):
        Shape(kind="marsh", sea=True, basis="A map")


def test_an_area_is_an_area_even_where_an_outline_doubles_back():
    houses = Shape(kind="building", basis="A plan", polygon=[(20.1, 40.1), (20.2, 40.1), (20.2, 40.2), (20.1, 40.2)], plus=[[(20.4, 40.4), (20.5, 40.4), (20.5, 40.5), (20.5, 40.4)]])
    assert "polygons" in battlegrounds._coordinates(battlegrounds.placed(houses, (20, 40, 21, 41), []), 0)


def test_contours_go_round_a_hill():
    x, y = np.meshgrid(np.linspace(-1, 1, 81), np.linspace(-1, 1, 81))
    lines = battlegrounds.contours(100 * (1 - np.hypot(x, y)), (0.0, 0.0, 1.0, 1.0), [50.0, 20.0, 500.0])
    assert set(lines) == {50.0, 20.0}
    ring = lines[50.0]
    assert ring.geom_type == "LineString" and ring.is_closed
    # Half the way from the top to the side of the box, which is half a unit wide.
    assert shapely.Polygon(ring).area == pytest.approx(np.pi * 0.25**2, rel=0.03)


def test_the_shade_falls_away_from_the_light_and_not_on_water():
    slope = np.repeat(np.arange(40.0)[:, None] * -5, 40, axis=1)
    water = np.zeros((40, 40), bool)
    water[:, 30:] = True
    south, north = battlegrounds.shaded(slope, 30, water), battlegrounds.shaded(-slope, 30, water)
    assert south[20, 10, 0] == 0 and north[20, 10, 0] == 255 and south[20, 10, 3] > 0
    assert (south[:, 30:, 3] == 0).all()


def test_a_younger_heap_is_taken_out_and_the_slope_runs_on():
    slope = np.tile(np.linspace(100, 120, 60), (60, 1))
    heaped = slope.copy()
    heaped[25:35, 25:35] += 50
    ring = [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6)]
    level = battlegrounds.level(heaped, (0, 0, 1, 1), [ring])
    assert np.abs(level - slope).max() < 2
    assert heaped.max() > 150, "the heights read are left as they were"
    assert (battlegrounds.level(slope, (0, 0, 1, 1), []) == slope).all()


def test_a_ground_can_be_flat():
    # No tile of heights is read here: there is none for this box.
    lines, picture = battlegrounds.relief(ground(relief=False), shapely.Polygon(), Path("/nowhere"))
    assert lines["contours"] == [] and picture[:4] == b"RIFF"
    assert not any("heights" in note for note in battlegrounds.about(ground(relief=False)))
    assert any("heights" in note for note in battlegrounds.about(ground()))


def test_a_ground_comes_out_as_the_map_reads_it(monkeypatch, tmp_path):
    hills = np.tile(np.sin(np.linspace(0, 9, 240)) * 40 + 200, (185, 1))
    monkeypatch.setattr(battlegrounds, "heights", lambda box, data: hills)
    monkeypatch.setattr(battlegrounds, "today", lambda one, data: [])
    one = ground(features=[
        {"kind": "water", "name": "The lake", "polygon": [[10.0, 50.0], [10.05, 50.0], [10.05, 50.05], [10.0, 50.05]], "minus": [[[10.01, 50.01], [10.02, 50.01], [10.02, 50.02]]], "basis": "A map", "estimate": True},
        {"kind": "village", "name": "Upper", "at": [10.07, 50.02], "across_m": [600, 200], "basis": "A map"},
        {"kind": "block", "settlement": "Upper", "at": [10.08, 50.02], "across_m": [60, 40], "basis": "A map"},
        {"kind": "earthwork", "line": [[10.06, 50.03], [10.07, 50.03]], "from": "-216-08-02T10:00", "basis": "A book"},
    ])
    out, picture = battlegrounds.make(one, battlegrounds.happenings._minute("-216-08-02T06:00"), tmp_path)
    json.dumps(out)
    lake, village, block, works = out["features"]
    assert len(lake["rings"]) == 2 and len(village["rings"]) == 1 and works["from"] == 600 and block["settlement"] == "Upper"
    assert out["ground"] == "ploughland" and out["interval"] == 5 and picture[:4] == b"RIFF"
    # No contour runs through the lake, which is the western half, but over its island.
    xs = [x for c in out["contours"] for line in c["lines"] for x in line[::2]]
    assert out["contours"] and min(xs) > -3000
    assert "Estimated: The lake." in out["about"] and out["about"][0] == "Nobody was there."


def test_a_source_of_several_files_is_read_whole_and_only_once(tmp_path, monkeypatch):
    lock = SimpleNamespace(files=[SimpleNamespace(sha256="aa"), SimpleNamespace(sha256="bb")])
    reads = []

    def read(path, box):
        reads.append(path.name)
        return [osm.Feature(f"w{len(reads)}", {"waterway": "river"}, shapely.LineString([(0, 0), (1, 1)]))]

    monkeypatch.setattr(battlegrounds, "load_lock", lambda folder, source: lock)
    monkeypatch.setattr(battlegrounds, "raw_path", lambda data, sha256: tmp_path / sha256)
    monkeypatch.setattr(battlegrounds.osm, "read", read)
    one = SimpleNamespace(id="made-up", openstreetmap="two-states", box=(0.0, 0.0, 1.0, 1.0))
    assert [f.id for f in battlegrounds.today(one, tmp_path)] == ["w1", "w2"]
    assert [f.id for f in battlegrounds.today(one, tmp_path)] == ["w1", "w2"]
    assert reads == ["aa", "bb"]


def test_a_source_of_several_files_is_read_whole_and_each_feature_once(monkeypatch, tmp_path):
    road = lambda id: osm.Feature(id, {"highway": "track"}, shapely.LineString([(10.01, 50.01), (10.02, 50.02)]))
    states = {"a" * 64: [road("w1"), road("w2")], "b" * 64: [road("w2"), road("w3")]}
    files = [SimpleNamespace(sha256=sha) for sha in states]
    monkeypatch.setattr(battlegrounds, "load_lock", lambda folder, source: SimpleNamespace(files=files))
    monkeypatch.setattr(battlegrounds, "raw_path", lambda data, sha: sha)
    monkeypatch.setattr(osm, "read", lambda path, box: states[path])
    one = ground()
    assert [f.id for f in battlegrounds.today(one, tmp_path)] == ["w1", "w2", "w3"]
    # The second time it comes from what was kept.
    states.clear()
    assert [f.id for f in battlegrounds.today(one, tmp_path)] == ["w1", "w2", "w3"]
