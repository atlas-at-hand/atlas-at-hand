"""Shores and river arms through time."""

import json

import numpy as np
import pytest
import shapely
from pydantic import ValidationError

from atlas import grids
from atlas.derivations import shores
from atlas.handwritten import NOW
from atlas.paths import SOURCES_DIR
from atlas.sources import load_source

BOX = (30.0, 30.0, 32.0, 32.0)
REGION = {
    "id": "made-up", "name": "Made up", "box": BOX, "note": "A delta.", "method": "Drawn.", "uncertainty": "Large.", "sources": [{"title": "A book"}],
    "reconstruction_until": "8000 BCE",
    "coasts": [{"year": "6000 BCE", "line": [[30, 31], [32, 31]]}, {"year": 1000, "line": [[30, 31.5], [32, 31.5]]},
               {"year": 1900, "today": True, "moved": [[30.5, 0], [31, 10], [31.5, 0]]}, {"year": 2000, "today": True}],
    "waters": [{"name": "Lagoon", "shapes": [{"year": 1000, "area": "none"}, {"year": 1500, "area": [[30.8, 30.8], [31.2, 30.8], [31.2, 31.2], [30.8, 31.2]]}, {"year": 1501, "area": "none"}]},
               {"name": "Lake", "shapes": [{"year": 1868, "area": "none"}, {"year": 1869, "today": True, "area": [[31.4, 30.2], [31.8, 30.2], [31.8, 30.6], [31.4, 30.6]]}]}],
    "rivers": [{"name": "Old arm", "lines": [[[31, 30.1], [31, 31.9]]], "periods": [["6000 BCE", 900]]}, {"name": "New arm", "openstreetmap": ["Arm"], "periods": [[500, "now"]]}],
}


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
    assert [found.id for found in shores.regions()] == ["nile-delta"]


@pytest.mark.parametrize("changes", [
    {"coasts": [{"year": 1000, "today": True}, {"year": 900, "today": True}]},
    {"coasts": [{"year": 1000}]},
    {"rivers": [{"name": "Arm", "periods": [[1, 2]]}]},
    {"reconstruction_until": 1},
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


def test_frames_that_say_nothing_new_are_left_out():
    row = np.linspace(-5, 5, 400)[None].repeat(50, 0)
    frames = {0: row, 10: row + 1, 20: row + 2, 30: row - 2}
    assert shores.needed(frames, set()) == [0, 20, 30]
    assert shores.needed(frames, {10}) == [0, 10, 20, 30]


def test_the_sea_lies_to_the_right_of_its_coastline():
    coast = [shapely.linestrings([(lon, 31.5) for lon in (33, 31.6, 30.7, 29)])]
    south = shores.sea(coast, BOX)
    assert south.contains(shapely.Point(31, 31.9)) and not south.contains(shapely.Point(31, 31))
    assert shores.sea([shapely.reverse(coast[0])], BOX).contains(shapely.Point(31, 31))


def test_only_undated_rivers_wholly_inside_are_replaced():
    water = {"scale": [1, 1], "translate": [0, 0], "arcs": [[[31, 31], [0, 1]], [[31, 31], [0, 5]], [[31, 30], [1, 1]]],
             "rivers": [{"arcs": [[0]], "n": "in"}, {"arcs": [[1]], "n": "out"}, {"arcs": [[2]], "n": "dated", "w": 3}], "lakes": [{"arcs": [[[0, ~0]]], "n": "lake"}],
             "marshes": [{"kind": kind, "n": f"{kind} {y}", "w": 9, "rings": [[[31, y], [31.5, y], [31, y + 0.5]]]} for kind in ("delta", "marsh") for y in (31, 40)]}
    assert [shape["n"] for shape in shores.replaced(water, [BOX])] == ["in", "lake", "delta 31"]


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


def test_a_trade_route_may_follow_an_arm(data, monkeypatch):
    monkeypatch.setattr(shores, "regions", lambda: [region()])
    monkeypatch.setattr(shores, "data_dir", lambda: data)
    shores.arm.cache_clear()
    assert shores.arm("Old arm")[-1] == (31, 31.9) and shores.arm("New arm")[0] == (30.5, 30.1)
    with pytest.raises(ValueError, match="no river"):
        shores.arm("No arm")
    shores.arm.cache_clear()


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


def test_the_source_can_be_published():
    assert load_source(SOURCES_DIR / "shores.yaml").id == shores.SOURCE_ID
