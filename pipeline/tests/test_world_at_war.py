import json

import pytest
from made_up_world import CHUNKS, FAR, NAME, NEAR, write_world

from atlas.catalogue import build_catalogue
from atlas.colour import hex_to_oklch, line_ink, mark_colour, oklch_to_hex
from atlas.derivations.world_at_war import size
from atlas.importers.world_at_war import join_topology, key_year


@pytest.mark.parametrize("key, year", [
    ("-7000-00-00", -2999), ("-9520-00-00", -479), ("-9999-03-15", 0), ("0001-01-01", 1), ("1648-10-24", 1648),
])
def test_date_keys_become_astronomical_years(key, year):
    assert key_year(key) == year


@pytest.mark.parametrize("key", ["1648", "1648-99-99", "-1648-10", "1648-13-01", "1648-12-32"])
def test_other_keys_are_refused(key):
    with pytest.raises(ValueError):
        key_year(key)


def test_the_far_file_fills_the_gaps_of_the_near_one():
    whole = join_topology(NEAR, FAR)
    assert len(whole["arcs"]) == 12
    island = whole["objects"]["atoms"][2]
    assert (island["properties"], island["arcs"]) == ({"id": "island"}, [[8], [9]])
    assert [r["properties"]["name"] for r in whole["objects"]["rivers"]] == ["Long", "Short"]
    # The inputs stay as they were.
    assert NEAR["objects"]["atoms"]["geometries"][2]["type"] is None and len(NEAR["objects"]["rivers"]["geometries"]) == 1


def test_colours_go_to_oklch_and_back():
    for colour in ("#000000", "#ffffff", "#e07060", "#6080e0", "#123456"):
        assert oklch_to_hex(*hex_to_oklch(colour)) == colour
    assert hex_to_oklch("#ffffff")[0] == pytest.approx(1, abs=1e-6)


def test_a_line_ink_is_dark_and_keeps_the_hue():
    for pastel in ("#f3cbd3", "#cfe0f0", "#dfe5c6"):
        lightness, _, hue = hex_to_oklch(line_ink(pastel))
        assert lightness == pytest.approx(0.42, abs=0.01)
        assert abs((hue - hex_to_oklch(pastel)[2] + 180) % 360 - 180) < 3


def test_the_files_hold_years_owners_and_periods(tmp_path, monkeypatch):
    out = tmp_path / "out"
    write_world(out, tmp_path / "work", monkeypatch)
    index = json.loads((out / NAME / "index.json").read_text())
    assert index["years"] == [-479, 14, 1648, 1900]
    assert index["changes"] == [{"start": 0, "path": f"{NAME}/changes/0.json"}, {"start": 2, "path": f"{NAME}/changes/2.json"}]
    assert index["polities"][1] == {"id": "blue", "name": "Blue", "colour": "#6080e0", "names": [[1700, "Old Blue"]]}
    assert index["water"] == [[[1850, None]], [[None, 1850]], [[None, 1800]]]
    assert index["treaty_lines"][0]["periods"] == [[1884, 1910]]
    assert json.loads((out / NAME / "changes/2.json").read_text()) == {
        "base": [0, 1, -1],
        "entries": [{"date": "24 October 1648", "note": "Blue settles the island.", "owners": [2, 1]},
                    {"date": "1 January 1900", "note": "Blue takes the west.", "owners": [0, 1]}],
    }
    regions = json.loads((out / NAME / "regions.json").read_text())
    # Every shape has the same nesting: polygons of rings, or lines.
    assert regions["atoms"][0]["arcs"] == [[[0, 1]]]
    assert regions["rivers"] == [{"arcs": [[7]], "n": "Long", "r": 0}, {"arcs": [[11]], "n": "Short", "r": 0, "w": 1}]
    assert regions["lakes"][0] == {"arcs": [[[6]]], "r": 0, "w": 0}

    # A marsh finds its period after those of the dated water.
    assert (regions["marshes"][0]["kind"], regions["marshes"][0]["w"]) == ("marsh", 2)

    small, large = json.loads((out / index["peoples"]).read_text())
    assert (small["name"], small["sources"], small["moves"]) == ("Small people", ["A book"], [])
    assert small["ranges"][0]["period"] == [500, 1500] and large["ranges"][0]["period"] == [-479, 1500]
    assert small["ranges"][0]["size"] < large["ranges"][0]["size"]
    assert large["moves"] == [{"period": [1000, 1100], "path": [[-150, 0], [-110, 0]]}]
    assert large["colour"] == mark_colour("#f3cbd3")

    sets = build_catalogue(out).vectors
    assert {s.layer for s in sets} == {"states", "inland_water", "peoples"}
    assert all(s.first_year == -479 and s.publishable for s in sets)


def test_size_is_the_reach_from_the_middle():
    # The middle of this square lies on the equator, and its corners about 14.1 degrees away.
    assert size([[[170, -10], [190, -10], [190, 10], [170, 10]]]) == pytest.approx(0.2462, abs=1e-3)


def test_a_border_file_that_misses_changes_is_refused(tmp_path, monkeypatch):
    monkeypatch.setitem(CHUNKS["1600"], "entries", CHUNKS["1600"]["entries"][:1])
    with pytest.raises(ValueError, match="does not reach"):
        write_world(tmp_path / "out", tmp_path / "work", monkeypatch)
