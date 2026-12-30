"""Shores and river arms through time."""

import json

import numpy as np
import pytest
import shapely
import yaml
from pydantic import ValidationError

from atlas import grids
from atlas.derivations import shore_maps, shores
from atlas.derivations.modern_roads import write_lines
from atlas.derivations.road_files import NEAR, cut_again, unpacked
from atlas.gebco_stream import half_minute_path
from atlas.handwritten import NOW
from atlas.paths import SOURCES_DIR, data_dir
from atlas.sources import load_source, publication_blockers

BOX = (30.0, 30.0, 32.0, 32.0)
REGION = {
    "id": "made-up", "name": "Made up", "box": BOX, "note": "A delta.", "method": "Drawn.", "uncertainty": "Large.", "sources": [{"title": "A book"}],
    "attribution": "Us", "openstreetmap": ["openstreetmap-egypt-2026"],
    "reconstruction_until": "8000 BCE",
    "coasts": [{"year": "6000 BCE", "line": [[30, 31], [32, 31]]}, {"year": 1000, "line": [[30, 31.5], [32, 31.5]]},
               {"year": 1900, "today": True, "moved": [[30.5, 0], [31, 10], [31.5, 0]]}, {"year": 2000, "today": True}],
    "waters": [{"name": "Lagoon", "shapes": [{"year": 1000, "area": "none"}, {"year": 1500, "area": [[30.8, 30.8], [31.2, 30.8], [31.2, 31.2], [30.8, 31.2]]}, {"year": 1501, "area": "none"}]},
               {"name": "Lake", "shapes": [{"year": 1868, "area": "none"}, {"year": 1869, "today": True, "area": [[31.4, 30.2], [31.8, 30.2], [31.8, 30.6], [31.4, 30.6]]}]}],
    "rivers": [{"name": "Old arm", "lines": [[[31, 30.1], [31, 31.9]]], "periods": [["6000 BCE", 900]]}, {"name": "New arm", "openstreetmap": ["Arm"], "periods": [[500, "now"]]}],
}


BOX_RING = [[30.2, 30.2], [31.8, 30.2], [31.8, 31.8], [30.2, 31.8]]


def region(**changes) -> shores.Region:
    return shores.Region.model_validate({**REGION, **changes})


@pytest.fixture
def data(tmp_path):
    path = tmp_path / "derived" / "shores" / "made-up.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"sea": shapely.to_wkt(shapely.box(30, 31.5, 32, 32)), "lakes": shapely.to_wkt(shapely.box(31.5, 30.3, 31.7, 30.5)),
                                "rivers": {"Arm": "MULTILINESTRING ((30.5 30.1, 30.5 31.9))"}}))
    return tmp_path


def land(made: shores.Shores, year: int, lon: float, lat: float) -> float:
    return float(made.land(year)[int((BOX[3] - lat) * shores.PARTS), int((lon - BOX[0]) * shores.PARTS)])


def test_content_is_sound():
    found = shores.regions()
    assert {"nile-delta", "rhine-delta"} <= {region.id for region in found}
    for region in found:
        blocked = [source for source in region.openstreetmap if publication_blockers(load_source(SOURCES_DIR / f"{source}.yaml"))]
        assert not blocked and all((SOURCES_DIR / f"{source}.lock.json").exists() for source in region.openstreetmap)
    # Where two regions overlap, the map could show only one of them. They may share an edge.
    boxes = [shapely.box(*region.box) for region in found]
    assert not any(a.intersection(b).area > 0 for i, a in enumerate(boxes) for b in boxes[:i])


@pytest.mark.parametrize("changes", [
    {"coasts": [{"year": 1000, "today": True}, {"year": 900, "today": True}]},
    {"coasts": [{"year": 1000}]},
    {"rivers": [{"name": "Arm", "periods": [[1, 2]]}]},
    {"reconstruction_until": 1},
    {"sea": []},
    {"openstreetmap": []},
])
def test_faults_are_found(changes):
    with pytest.raises(ValidationError):
        region(**changes)


def test_the_coast_moves_evenly_between_its_years(data):
    made = shores.Shores(region(), data)
    # Half a degree in 7000 years, so 31.25 N is where the shore lies halfway.
    assert land(made, -5999, 31, 31.25) < -20_000 and land(made, 1000, 31, 31.25) > 20_000
    assert abs(land(made, -2499, 31, 31.25)) < 700
    assert land(made, 1900, 31, 31.55) > 0 > land(made, 2000, 31, 31.55)


def turned(shape, side: str):
    """A shape of the made-up region with its northern sea turned to another side."""
    def turn(points: np.ndarray) -> np.ndarray:
        x, y = points[:, 0] - 31, points[:, 1] - 31
        return np.column_stack({"south": (x, -y), "west": (-y, x), "east": (y, x)}[side]) + 31
    return shapely.make_valid(shapely.transform(shape, turn))


@pytest.mark.parametrize("side", ["south", "west", "east"])
def test_the_sea_may_lie_on_any_side(data, side):
    path = data / "derived" / "shores" / "made-up.json"
    raw = json.loads(path.read_text())
    path.write_text(json.dumps({**raw, **{key: shapely.to_wkt(turned(shapely.from_wkt(raw[key]), side)) for key in ("sea", "lakes")}}))
    places = {"south": lambda at, out: [at, 31 - out], "west": lambda at, out: [31 - out, at], "east": lambda at, out: [31 + out, at]}[side]
    coasts = [{"year": "6000 BCE", "line": [places(at, 0) for at in (30, 32)]}, *REGION["coasts"][2:]]
    made = shores.Shores(region(sea=[side], coasts=coasts, waters=[]), data)
    assert land(made, -5999, *places(31, 0.1)) < 0 < land(made, -5999, *places(31, -0.1))
    assert land(made, 1900, *places(31, 0.55)) > 0 > land(made, 2000, *places(31, 0.55))
    model = np.ones(made.grid.shape)
    # The last sea of the reconstruction lies on that side, and a lake of its own on the other.
    rim = {"south": np.s_[-60:, :], "west": np.s_[:, :60], "east": np.s_[:, -60:]}[side]
    model[rim] = -1
    made.from_model({(-19999, -7999): model})
    assert land(made, -7999, *places(31, 0.9)) < 0 < land(made, -7999, *places(31, 0.5))


def test_lakes_come_and_go(data):
    made = shores.Shores(region(), data)
    assert land(made, 999, 31, 31) > 0 and land(made, 1250, 31, 31) < 0 and land(made, 1500, 31, 31) < -5_000 and land(made, 1501, 31, 31) > 0
    assert land(made, 1868, 31.6, 30.4) > 0 > land(made, 1869, 31.6, 30.4)


def test_a_beach_stays_before_a_lagoon(data):
    lagoon = [{"name": "Lagoon", "shapes": [{"year": 1000, "area": [[30.5, 31.2], [31.5, 31.2], [31.5, 31.7], [30.5, 31.7]]}]}]
    made = shores.Shores(region(waters=lagoon), data)
    column = made.land(1000)[:, shores.PARTS]
    lat = made.grid.lat
    assert column[np.abs(lat - 31.4).argmin()] < 0 and column[np.abs(lat - 31.497).argmin()] > 0 and column[np.abs(lat - 31.55).argmin()] < 0


def test_a_bay_is_open_and_islands_are_dry(data):
    bay = [{"name": "Bay", "open": True, "shapes": [{"year": 1000, "area": [[30.5, 31.2], [31.5, 31.2], [31.5, 31.7], [30.5, 31.7]]}]}]
    coasts = [{"year": 1000, "line": [[30, 31.5], [32, 31.5]], "islands": [[[30.9, 31.7], [31.1, 31.7], [31.1, 31.9], [30.9, 31.9]]]}]
    made = shores.Shores(region(waters=bay, coasts=coasts), data)
    assert all(land(made, 1000, 31, lat) < 0 for lat in (31.4, 31.497, 31.55)) and land(made, 1000, 31, 31.8) > 0


def test_a_bay_drawn_by_hand_may_have_islands(data):
    ring, island = [[30.8, 30.8], [31.2, 30.8], [31.2, 31.2], [30.8, 31.2]], [[30.95, 30.95], [31.05, 30.95], [31.05, 31.05], [30.95, 31.05]]
    made = shores.Shores(region(waters=[{"name": "Bay", "open": True, "traced": True, "shapes": [{"year": 1000, "area": ring, "islands": [island]}]}]), data)
    assert land(made, 1000, 31, 31) > 0 > land(made, 1000, 31.1, 31.1)
    for wrong in ({"area": "none"}, {"area": ring, "today": True}):
        with pytest.raises(ValidationError):
            region(waters=[{"name": "Bay", "shapes": [{"year": 1000, "islands": [island], **wrong}]}])


def test_todays_water_cuts_into_the_ground_of_creeks(data):
    # A lake of 20 km and a ditch of 500 metres.
    path = data / "derived" / "shores" / "made-up.json"
    kept = json.loads(path.read_text())
    path.write_text(json.dumps({**kept, "lakes": shapely.to_wkt(shapely.union_all([shapely.box(31.5, 30.3, 31.7, 30.5), shapely.box(31.0, 30.2, 31.005, 30.8)]))}))
    creeks = [[[30.8, 30.1], [31.9, 30.1], [31.9, 30.9], [30.8, 30.9]]]
    coasts = [{"year": 1000, "line": [[30, 31.5], [32, 31.5]]}, {"year": 1500, "line": [[30, 31.5], [32, 31.5]], "creeks": creeks}, {"year": 2000, "today": True, "creeks": creeks}]
    made = shores.Shores(region(coasts=coasts, waters=[]), data)
    assert land(made, 1000, 31.6, 30.4) > 0 and land(made, 1500, 31.6, 30.4) < 0 and land(made, 2000, 31.6, 30.4) < 0
    assert land(made, 1500, 31.002, 30.5) > 0 and land(made, 1500, 31, 31.7) < 0


def test_a_traced_outline_has_no_made_up_bends(data):
    ring = [*([round(30.5 + i / 10, 1), 30.5] for i in range(11)), [31.5, 30.9], [30.5, 30.9]]
    drawn, traced = (shores.Shores(region(waters=[{"name": "Lagoon", "traced": traced, "shapes": [{"year": 1000, "area": ring}]}]), data) for traced in (False, True))
    along = [[abs(land(made, 1000, lon, 30.5)) for lon in np.arange(30.8, 31.2, 0.02)] for made in (drawn, traced)]
    # The shore lies on the line that the map gives, to within a cell.
    assert max(along[1]) < 500 < max(along[0])


def test_the_ice_age_sea_is_the_reconstructions_own(data):
    made = shores.Shores(region(), data)
    # Its last sea before these shores begin lies north of 31.75 N.
    model = np.where(made.grid.lat[:, None] > 31.75, -5.0, 5.0) * np.ones(made.grid.shape)
    made.from_model({(-19999, -7999): model})
    assert land(made, -7999, 31, 31.7) > 0 > land(made, -7999, 31, 31.8)
    early, late = made.counts(-8000), made.counts(-7999)
    sea, inland = (int(0.25 * shores.PARTS), shores.PARTS), (int(1.5 * shores.PARTS), shores.PARTS)
    assert early[sea] == 0 and early[inland] == 1 and late[sea] == 1
    assert late[0].max() < 0.02 and late[:, -1].max() < 0.02


INLAND = {
    "sea": [], "openstreetmap": [], "coasts": [], "reconstruction_until": None, "cells": 100, "waters": [], "rivers": [],
    "levels": [{"name": "Salt sea", "area": [[30.2, 30.2], [31.8, 30.2], [31.8, 31.8], [30.2, 31.8]], "steps": 3,
                "levels": [["12000 BCE", "none"], ["9000 BCE", 40], ["3000 BCE", 34], [1000, 40]]}],
}


@pytest.fixture
def bowl(monkeypatch):
    """Ground that rises by 100 metres a degree from 0 m in the middle of the box, on cells of a tenth of a degree."""
    lat, lon = 90 - (np.arange(1800) + 0.5) / 10, (np.arange(3600) + 0.5) / 10 - 180
    monkeypatch.setattr(shores, "_ground", lambda: np.hypot(lat[:, None] - 31, lon[None] - 31) * 100)
    shores._heights.cache_clear()
    yield
    shores._heights.cache_clear()


def test_an_inland_sea_follows_its_level(tmp_path, bowl):
    made = shores.Shores(region(**INLAND), tmp_path)
    assert made.grid.shape == (200, 200)
    level = lambda year, east: float(made.land(year)[100, 100 + east])  # noqa: E731
    # Dry before it begins. Then 0.4 degrees to each side at 40 m, and 0.34 at 34 m.
    assert level(-11999, 0) > 0
    assert level(-8999, 37) < 0 < level(-8999, 43)
    assert level(-2999, 31) < 0 < level(-2999, 37)
    # Every 3 metres on the way has a shore of its own.
    assert region(**INLAND).years == [-19999, -11999, -8999, -5999, -2999, -999, 1000]
    # Far from the box's edges the file knows the ground.
    assert made.counts(1000)[100, 100] == 1


def test_levels_without_steps_are_drawn_as_written():
    lake, = region(**INLAND).levels
    assert lake.model_copy(update={"steps": None}).drawn == lake.levels


@pytest.mark.parametrize("changes", [
    {"coasts": [{"year": 1000, "line": [[30, 31], [32, 31]]}]},
    {"reconstruction_until": "8000 BCE"},
    {"levels": [{"name": "Lake", "area": BOX_RING, "levels": [[1990, "today"]]}]},
    {"cells": 300},
    {"cut_rivers": True, "natural_earth": {"rivers": ["Jordan"]}},
])
def test_faults_of_inland_seas_are_found(changes):
    region(**INLAND)
    with pytest.raises(ValidationError):
        region(**{**INLAND, **changes})


def test_only_the_named_rivers_and_lakes_make_way():
    water = {"scale": [0.01, 0.01], "translate": [0, 0],
             "arcs": [[[3100, 3100], [0, 50]], [[3050, 3050], [500, 0]], [[3020, 3020], [20, 0], [0, 20]], [[3040, 3040], [-20, -20]], [[3150, 3150], [10, 10], [-10, 0]]],
             "rivers": [{"n": "Syr  Darya", "arcs": [[1]]}, {"n": "Chu", "arcs": [[0]]}],
             "lakes": [{"n": "sea", "arcs": [[[2, 3]]], "w": 4}, {"n": "pond", "arcs": [[[4]]]}]}
    inland = region(**INLAND, natural_earth={"rivers": ["Syr Darya"], "lakes": [[30.1, 30.1], [31, 30.1], [31, 31], [30.1, 31]]})
    assert [shape["n"] for shape in shores.named(water, inland)] == ["Syr  Darya", "sea"]


def test_frames_that_say_nothing_new_are_left_out():
    row = np.linspace(-5, 5, 400)[None].repeat(50, 0)
    frames = {0: row, 10: row + 1, 20: row + 2, 30: row - 2}
    assert shores.needed(frames, set()) == [0, 20, 30]
    assert shores.needed(frames, {10}) == [0, 10, 20, 30]
    # A lake that dries at once and stays dry: its last dry year may go only if the first one still comes out dry.
    dried = {year: np.full((10, 10), metres) for year, metres in ((1991, -6000), (1994, 30_000), (2000, 30_000), (2003, 4000), (2008, 2000))}
    assert shores.needed(dried, set()) == [1991, 2000, 2008]


def test_the_sea_lies_to_the_right_of_its_coastline():
    coast = [shapely.linestrings([(lon, 31.5) for lon in (33, 31.6, 30.7, 29)])]
    south = shores.sea(coast, BOX)
    assert south.contains(shapely.Point(31, 31.9)) and not south.contains(shapely.Point(31, 31))
    assert shores.sea([shapely.reverse(coast[0])], BOX).contains(shapely.Point(31, 31))
    assert shores.sea([], BOX).is_empty
    bent = [shapely.linestrings([(33, 31.5), (31, 31.5003), (29, 31.5)])]
    assert shores.sea(bent, BOX, narrow=0).bounds[1] == pytest.approx(31.5) and not shores.sea(bent, BOX, narrow=0, simpler=0).contains(shapely.Point(31, 31.5002))


def test_only_undated_rivers_wholly_inside_are_replaced():
    water = {"scale": [1, 1], "translate": [0, 0], "arcs": [[[31, 31], [0, 1]], [[31, 31], [0, 5]], [[31, 30], [1, 1]]],
             "rivers": [{"arcs": [[0]], "n": "in"}, {"arcs": [[1]], "n": "out"}, {"arcs": [[2]], "n": "dated", "w": 3}], "lakes": [{"arcs": [[[0, ~0]]], "n": "lake"}],
             "marshes": [{"kind": kind, "n": f"{kind} {y}", "w": 9, "rings": [[[31, y], [31.5, y], [31, y + 0.5]]]} for kind in ("delta", "marsh") for y in (31, 40)]}
    assert [shape["n"] for shape in shores.replaced(water, [BOX])] == ["in", "lake", "delta 31"]


def test_rivers_that_go_on_outside_end_at_the_box():
    water = {"scale": [0.01, 0.01], "translate": [0, 0], "arcs": [[[3100, 3100], [0, 50]], [[3100, 3150], [0, 100]], [[3100, 3250], [0, 100]], [[4000, 4000], [1, 1]]],
             "rivers": [{"arcs": [[0], [1], [2]], "n": "through", "r": 3}, {"arcs": [[3]], "n": "away"}, {"arcs": [[1]], "n": "dated", "w": 3}], "lakes": []}
    assert shores.cut_rivers(water, []) == [] and len(water["rivers"]) == 3
    assert [river["n"] for river in shores.cut_rivers(water, [BOX])] == ["through"]
    cut = water["rivers"][3]
    assert (cut["n"], cut["r"], cut["cut"]) == ("through", 3, True)
    points = np.concatenate([np.cumsum(np.array(water["arcs"][a]), axis=0) for part in cut["arcs"] for a in part])
    # The arc across the edge is cut at 32 N, and the one that lies outside stays as it is.
    assert points[:, 1].min() == 3200 and [2] in cut["arcs"] and len(water["arcs"]) == 5


def test_a_dated_river_inside_a_box_is_hidden_only_with_the_others_there():
    def water() -> dict:
        arcs = [[[3050, 3050], [10, 0]], [[3050, 3050], [500, 0]]]
        return {"scale": [0.01, 0.01], "translate": [0, 0], "arcs": arcs, "lakes": [], "marshes": [],
                "rivers": [{"n": "canal", "arcs": [[0]], "w": 1}, {"n": "drowned later", "arcs": [[1]], "w": 2}]}
    assert shores.replaced(water(), [BOX]) == []
    assert [river["n"] for river in shores.cut_rivers(water(), [BOX])] == ["canal"]


def test_a_river_may_have_only_a_part_of_its_course(data, monkeypatch):
    lines = [np.array([(30.5, 30.1), (30.5, 31.0)]), np.array([(30.5, 31.0), (30.5, 31.9)])]
    lower, = shores.within(lines, [(30, 30.5), (31, 30.5), (31, 32), (30, 32)])
    assert sorted(lower[[0, -1], 1]) == [30.5, 31.9]
    assert shores.within(lines, [(31, 30), (32, 30), (32, 31)]) == []
    monkeypatch.setattr(shores, "regions", lambda: [region(rivers=[
        {"name": "Lower arm", "openstreetmap": ["Arm"], "area": [(30, 31), (31, 31), (31, 32), (30, 32)], "periods": [("600 BCE", "now")]}])])
    monkeypatch.setattr(shores, "data_dir", lambda: data)
    shores.arm.cache_clear()
    assert sorted(shores.arm("Lower arm"), key=lambda point: point[1])[0] == (30.5, 31.0)
    shores.arm.cache_clear()


def test_todays_water_is_read_again_only_after_a_change(data, monkeypatch):
    monkeypatch.setattr(shores, "regions", lambda: [region()])
    path = data / "derived" / "shores" / "made-up.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "from": shores._wanted(region())}))
    kept = path.read_bytes()
    shores.today(None, None, data, "r")
    assert path.read_bytes() == kept
    assert shores._wanted(region()) != shores._wanted(region(box=(30, 30, 32, 31.9)))


def test_wide_rivers_are_read_only_where_a_region_asks(monkeypatch):
    monkeypatch.setattr(shores, "load_lock", lambda *_: type("Lock", (), {"files": []}))
    assert shores._wanted(region(wide_rivers=True))["wide_rivers"] is True
    # The kept files of the other regions stay good.
    assert "wide_rivers" not in shores._wanted(region())


def test_files(data):
    root = data / "web" / "r"
    (root / "world-at-war").mkdir(parents=True)
    (root / "world-at-war" / "regions.json").write_text("{}")
    made = shores.Shores(region(), data)
    years = [-19999, -5999, 1000, 2000]
    rows = shores.rivers(made, years, root / "world-at-war" / "regions.json", {(-19999, -7999): np.ones(made.grid.shape)})
    old = [row for row in rows if row[0] == "Old arm"]
    assert (old[0][1], old[-1][2]) == (-5999, 900) and all(line[:, 1].max() < 31.6 for row in old for line in row[3])
    assert [row[2] for row in rows if row[0] == "New arm"][-1] == NOW
    shores.write_rivers(rows, root / "rivers", "rivers")
    index = json.loads((root / "rivers" / "index.json").read_text())
    assert index["first_year"] == -5999 and (root / index["boxes"][0]["path"]).exists()
    assert {row[4] for row in json.loads((root / "rivers" / "near.json").read_text())} == {"Old arm", "New arm"}
    image = grids.encode(made.land(1000), np.rint(made.counts(1000) * 255).astype(np.uint8))
    assert image[:4] == b"RIFF"


def test_an_arm_goes_on_across_a_gap_in_its_name():
    north, south, away = np.array([[30, 31.0], [30, 31.5]]), np.array([[30, 30.98], [30, 30.0]]), np.array([[31, 31.0], [31, 31.4]])
    assert shores.joined([north, away, south])[[0, -1]].tolist() == [[30, 31.5], [30, 30]]


def test_a_trade_route_may_follow_an_arm(data, monkeypatch):
    monkeypatch.setattr(shores, "regions", lambda: [region()])
    monkeypatch.setattr(shores, "data_dir", lambda: data)
    shores.arm.cache_clear()
    assert shores.arm("Old arm")[-1] == (31, 31.9) and shores.arm("New arm")[0] == (30.5, 30.1)
    with pytest.raises(ValueError, match="no river"):
        shores.arm("No arm")
    shores.arm.cache_clear()


def box(west: float, south: float, east: float, north: float) -> list[tuple[float, float]]:
    return [(west, south), (east, south), (east, north), (west, north)]


@pytest.fixture
def maps(monkeypatch):
    """Two maps of the made-up region with the sea in the north. The later one has a gulf, and a dry lake with its bed."""
    old = [shapely.box(30, 31.5, 32, 32), shapely.box(30.95, 30.95, 31.05, 31.05)]
    monkeypatch.setitem(shore_maps.MAPS, "old", lambda grid, today: shore_maps.broad(grid.mask(old), grid))
    monkeypatch.setitem(shore_maps.MAPS, "new", lambda grid, today: grid.mask([old[0], shapely.box(30.2, 31, 30.6, 31.6)]))
    monkeypatch.setitem(shore_maps.BEDS, "new", lambda grid, today: grid.mask([shapely.box(30.8, 30.8, 31.2, 31.2)]))
    return [{"year": 1000, "map": "old"}, {"year": 1900, "map": "new"}]


def test_a_place_changes_at_once_between_two_maps(data, maps):
    flood = {"name": "Gulf", "year": 1500, "area": box(30.1, 30.9, 30.7, 31.5)}
    made = shores.Shores(region(coasts=maps, waters=[], changes=[flood]), data)
    assert land(made, 1499, 30.4, 31.2) > 0 > land(made, 1500, 30.4, 31.2)
    slow = shores.Shores(region(coasts=maps, waters=[]), data)
    assert land(slow, 1500, 30.4, 31.05) > 0 > land(slow, 1900, 30.4, 31.05)


def test_a_lake_grows_until_it_is_drained(data, maps):
    lake = {"name": "Lake", "year": 1600, "drained": True, "area": box(30.75, 30.75, 31.25, 31.25)}
    edge = (31.15, 31)
    made = shores.Shores(region(coasts=maps, waters=[], changes=[lake]), data)
    assert land(made, 1000, *edge) > 0 and land(made, 1200, *edge) > 0 > land(made, 1599, *edge)
    assert land(made, 1599, 31, 31) < 0 < land(made, 1600, 31, 31)
    early = shores.Shores(region(coasts=maps, waters=[], changes=[{**lake, "full": 1100}]), data)
    assert land(early, 1100, *edge) < 0


def test_a_dam_is_land_across_the_water(data, maps):
    dam = {"name": "Dam", "year": 1700, "line": [[30, 31.75], [32, 31.75]]}
    made = shores.Shores(region(coasts=maps, waters=[], dams=[dam]), data)
    assert land(made, 1699, 31, 31.75) < 0 < land(made, 1700, 31, 31.75)
    assert land(made, 1700, 31, 31.9) < 0 and land(made, 1700, 31, 31.6) < 0


@pytest.mark.parametrize("changes", [
    {"changes": [{"name": "Early", "year": 900, "area": box(30, 30, 31, 31)}]},
    {"changes": [{"name": "No bed", "year": 1950, "drained": True, "area": box(30, 30, 31, 31)}]},
    {"changes": [{"name": "Full too late", "year": 1500, "full": 1600, "drained": True, "area": box(30, 30, 31, 31)}]},
    {"changes": [{"name": "Full too early", "year": 1500, "full": 900, "drained": True, "area": box(30, 30, 31, 31)}]},
    {"changes": [{"name": "Not a lake", "year": 1500, "full": 1200, "area": box(30, 30, 31, 31)}]},
    {"dams": [{"name": "Too early", "year": 1000, "line": [[30, 31], [31, 31]]}]},
])
def test_faults_of_changes_are_found(maps, changes):
    coasts = [*maps, {"year": 2000, "map": "today"}]
    region(coasts=coasts)
    with pytest.raises(ValidationError):
        region(coasts=coasts, **changes)


def test_the_files_count_only_on_the_ground_they_know(data):
    made = shores.Shores(region(known=box(30, 30, 31, 32)), data)
    counts = made.counts(1000)
    middle = counts.shape[0] // 2
    assert counts[middle, round(0.5 * shores.PARTS)] == 1 and counts[middle, round(1.5 * shores.PARTS)] == 0


def test_an_estimated_way_stays_out_of_the_water_of_its_time():
    grid = shores.Grid((30.0, 31.0, 31.0, 32.0))
    dry, wide, narrow = (np.ones(grid.shape, np.float32) for _ in range(3))
    wide[:, 100:150], narrow[:, 100:103] = -1, -1
    ground = object.__new__(shores.DryGround)
    ground.regions = [(shapely.box(*grid.box), grid, {(0, 500): wide, (500, 1000): narrow, (1000, NOW): dry})]
    way = shapely.LineString([(30.1, 31.5), (30.9, 31.5)])
    found = ground.cut(way, 200, 1500)
    # Two parts beside the wide water, then the whole way, over a narrow water that a ferry crosses too.
    assert [(a, b) for a, b, _ in found] == [(200, 499), (200, 499), (500, 1500)]
    assert found[0][2].bounds[2] == pytest.approx(30.4, abs=0.01) and found[1][2].bounds[0] == pytest.approx(30.6, abs=0.01)
    assert found[2][2] is way
    away = shapely.LineString([(10.0, 50.0), (10.1, 50.0)])
    assert ground.cut(away, 200, 1500) == [(200, 1500, away)]
    short = shapely.LineString([(30.8, 31.5), (30.81, 31.5)])
    assert ground.cut(short, 200, 400) == [(200, 400, short)]
    # Always on dry ground, but from before the time that the file knows.
    assert [(a, b) for a, b, _ in ground.cut(short, -100, 400)] == [(0, 400)]


def test_old_ways_of_a_release_are_cut_again(tmp_path):
    grid = shores.Grid((30.0, 31.0, 31.0, 32.0))
    wide = np.ones(grid.shape, np.float32)
    wide[:, 100:150] = -1
    ground = object.__new__(shores.DryGround)
    ground.regions = [(shapely.box(*grid.box), grid, {(0, 500): wide, (500, NOW): np.ones(grid.shape, np.float32)})]
    way, away = shapely.LineString([(30.1, 31.5), (30.9, 31.5)]), shapely.LineString([(10.0, 50.0), (10.5, 50.2)])
    folder = tmp_path / "old-ways"
    write_lines({(30, 30): [(4, 200, 1500, way, ["way"])], (10, 50): [(4, 200, 1500, away, ["way"])]}, folder)
    other = (folder / "near" / "10_50.json").read_text()
    areas = [area for area, _, _ in ground.regions]
    assert cut_again(folder, areas, lambda row, line: ground.cut(line, row[1], row[2])) == 1
    near, far = json.loads((folder / "near" / "30_30.json").read_text()), json.loads((folder / "far.json").read_text())
    assert [row[1:3] for row in near] == [[200, 499], [200, 499], [500, 1500]] and {row[4] for row in near} == {"way"}
    assert unpacked(near[2][3], NEAR).tolist() == [[30.1, 31.5], [30.9, 31.5]]
    assert [len(box) for box in far] == [1, 3] and (folder / "near" / "10_50.json").read_text() == other
    # A second time there is nothing left to cut.
    assert cut_again(folder, areas, lambda row, line: ground.cut(line, row[1], row[2])) == 0


def test_a_road_waits_until_its_ground_is_dry():
    grid = shores.Grid((30.0, 31.0, 31.0, 32.0))
    before, after = np.ones(grid.shape, np.float32), np.ones(grid.shape, np.float32)
    before[:, 100:200], after[:, 180:] = -5_000, -5_000
    ground = object.__new__(shores.DryGround)
    ground.regions = [(shapely.box(*grid.box), grid, {(0, 1942): before, (1942, NOW): after})]
    polder, old, bridge, away = (np.array([(lon, 31.5), (lon + 0.05, 31.5)]) for lon in (30.5, 30.1, 30.8, 10.0))
    assert ground.since([polder, old, bridge, away]).tolist() == [1942, 0, shores.FIRST_YEAR, shores.FIRST_YEAR]


def test_mega_chad_has_the_published_area():
    """Leblanc et al. (2006) found about 340,000 km² below the shore at 325 m."""
    if not half_minute_path(data_dir(), "surface").exists():
        pytest.skip("the terrain is not there")
    made = shores.Shores(shores.read(shores.CONTENT / "lake-chad.yaml"), data_dir())
    cell = np.cos(np.radians(made.grid.lat))[:, None] * (shores.KM / made.grid.parts) ** 2

    def area(year):
        return float(((made.land(year) < 0) * cell).sum())

    assert area(-6000) == pytest.approx(340_000, rel=0.05)
    assert area(1963) == pytest.approx(23_500, rel=0.05)
    assert area(2015) == pytest.approx(1_900, rel=0.25)


def test_the_lake_around_mexico_city_changes_with_the_citys_own():
    lake = yaml.safe_load((shores.CONTENT.parent / "mexico_city" / "geography.yaml").read_text())["lake"]
    texcoco = next(water for water in shores.read(shores.CONTENT / "basin-of-mexico.yaml").waters if water.name == "Lake Texcoco")
    years = {shape.year for shape in texcoco.shapes}
    # A shape for the year before each change and one for the year itself, so that both step at once.
    for change in (*lake["retreat"], *lake["dried"], *({"year": year} for flood in lake["floods"] for year in (flood["from"], flood["until"]))):
        assert {change["year"] - 1, change["year"]} <= years


def test_the_source_can_be_published():
    assert load_source(SOURCES_DIR / "shores.yaml").id == shores.SOURCE_ID


def test_a_river_with_side_arms_stays_whole_inside_its_area():
    main, side = np.array([[-1.0, 0.5], [2.0, 0.5]]), np.array([[0.5, 0.5], [0.5, 2.0]])
    found = shores.within([main, side, main + [0, 5]], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # The side arm begins on the main one and does not part it.
    assert sorted(line.tolist() for line in found) == [[[0, 0.5], [1, 0.5]], [[0.5, 0.5], [0.5, 1]]]
