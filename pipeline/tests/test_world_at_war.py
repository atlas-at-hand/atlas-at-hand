import json
import math

import pytest
from made_up_world import CHUNKS, FAR, NAME, NEAR, WAR_FILES, WARS, write_world

from atlas.catalogue import build_catalogue
from atlas.colour import hex_to_oklch, line_ink, mark_colour, muted_fill, oklch_to_hex
from atlas.derivations.world_at_war import size
from atlas.importers.world_at_war import join_topology, key_date, key_year


@pytest.mark.parametrize("key, year", [
    ("-7000-00-00", -2999), ("-9520-00-00", -479), ("-9999-03-15", 0), ("0001-01-01", 1), ("1648-10-24", 1648),
])
def test_date_keys_become_astronomical_years(key, year):
    assert key_year(key) == year


@pytest.mark.parametrize("key", ["1648", "1648-99-99", "-1648-10", "1648-13-01", "1648-12-32"])
def test_other_keys_are_refused(key):
    with pytest.raises(ValueError):
        key_year(key)


@pytest.mark.parametrize("key, year", [("1647-99-99", 1647), ("1679-09-99", 1679), ("-7650-99-99", -2349), ("-9999-03-15", 0), ("0099-99-99", 99)])
def test_the_end_of_a_period_lies_in_its_year(key, year):
    assert math.floor(key_date(key)) == year


def test_dates_as_numbers_sort_as_the_keys_do():
    keys = ["-9520-00-00", "-9520-08-00", "-9520-10-24", "-9520-99-99", "-9521-00-00", "0001-01-01", "1648-10-24", "1648-10-99", "1648-99-99", "1649-00-00"]
    dates = [key_date(key) for key in keys]
    assert dates == sorted(dates) and len(set(dates)) == len(keys)
    assert dates[0] == -479 and dates[6:9] == [1648.1024, 1648.1099, 1648.9999]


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


def test_the_files_hold_years_owners_and_periods(tmp_path):
    out = tmp_path / "out"
    write_world(out, tmp_path / "work")
    index = json.loads((out / NAME / "index.json").read_text())
    assert index["years"] == [-479, 14, 1648, 1900]
    assert index["changes"] == [{"start": 0, "path": f"{NAME}/changes/0.json"}, {"start": 2, "path": f"{NAME}/changes/2.json"}]
    assert index["polities"][1] == {"id": "blue", "name": "Blue", "colour": "#6080e0", "muted": muted_fill("#6080e0"), "names": [[1700, "Old Blue"]]}
    assert index["water"] == [[[1850, None]], [[None, 1850]], [[None, 1800]]]
    assert index["treaty_lines"][0]["periods"] == [[1884.1115, 1910.0514]]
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

    names = json.loads((out / index["names"]).read_text())
    assert names["labels"] == [
        {"text": "Middle Sea", "at": [0, -10], "kind": "sea", "zoom": 0.1, "period": [None, None]},
        {"text": "High Pass", "at": [60, 30], "kind": "minor", "zoom": 3, "period": [1000, 1800], "small": True, "symbol": "pass"},
        {"text": "Midway", "at": [10, 30], "kind": "region", "zoom": 0.1, "period": [1648, 1649], "anchor": "end"},
    ]
    assert names["capitals"][2] == {"name": "Crimson", "at": [-5, 30], "polity": 1, "role": "Summer seat"}
    assert names["changes"][1:] == [{"date": 14.0819, "added": [3], "removed": []}, {"date": 1500, "added": [1, 2], "removed": [0]}]

    # Red lost the east in 14 and the west in 1900. It was largest at the start. Blue was called Old Blue until 1700.
    times = json.loads((out / index["states"]).read_text())
    assert [entry[:4] for entry in times] == [
        [0, "Red", [[-479, 1899]], -479], [1, "Old Blue", [[14, 1699]], 1648], [1, "Blue", [[1700, None]], 1900]]
    lon, lat, width, height = times[0][4]
    assert (lon, lat) == (5, 22.5) and height == pytest.approx(35 * 111.2, rel=0.01) and width == pytest.approx(90 * 111.2 * 0.924, rel=0.01)

    sets = build_catalogue(out).vectors
    assert {s.layer for s in sets} == {"states", "inland_water", "peoples", "wars", "names"}
    assert all(s.first_year == -479 and s.publishable for s in sets)


def test_the_wars_have_years_and_the_border_change_of_each_step(tmp_path):
    out = tmp_path / "out"
    write_world(out, tmp_path / "work")
    index = json.loads((out / NAME / "index.json").read_text())
    assert json.loads((out / index["wars"]).read_text()) == [
        {"id": "island-war", "name": "Island War", "start": 1648, "end": 1648, "steps": 3,
         "countries": ["no", "se"], "commanders": ["general-rust"]},
        {"id": "old-feud", "name": "Old feud", "start": -479, "end": None, "steps": 0, "countries": ["se", "va"], "circa": "s"},
    ]
    war = json.loads((out / NAME / "wars/island-war.json").read_text())
    march, june, outcome = war["steps"]
    # Two changes came before March 1648, and the third on 24 October.
    assert [s["change"] for s in war["steps"]] == [1, 1, 2]
    assert (march["name_date"], march["border_date"]) == (1648, 1648.03)
    assert march["link"] == {"text": "The old feud", "war": "old-feud", "step": 0}
    assert march["arrows"][1] == {"side": "b", "phase": 2, "line": [[40, 30], [25, 30]]}
    assert march["areas"][0] == {"style": "occupied", "side": "r", "atoms": [1]}
    assert june["battle"] == {"name": "The landing", "url": "https://example.org/landing"}
    assert outcome["outcome"]["before"] == 1647.9999 and "outcome" not in june


def test_the_stories_of_countries_and_commanders_have_their_steps(tmp_path, monkeypatch):
    out = tmp_path / "out"
    write_world(out, tmp_path / "work")
    index = json.loads((out / NAME / "index.json").read_text())
    assert index["countries"] == {"se": [20, 22, 4000, 3000], "no": [110, -20, 900, 900], "va": None}
    assert index["country_regions"] == {"se": "europe", "no": "europe", "va": "europe"}
    assert index["commanders"] == [{"id": "general-rust", "name": "General Rust", "born": 1600, "died": 1660, "circa": "s"}]
    assert json.loads((out / index["steps"]).read_text()) == [
        [["Red marches", "March 1648", 1648.03, None, ["general-rust"]], ["Blue sails", "June 1648", 1648.06, ["no"], None],
         ["The island is Blue", "24 October 1648", 1648.1024, None, ["general-rust"]]],
        [],
    ]
    (trip,) = json.loads((out / NAME / "commanders/general-rust.json").read_text())["trips"]
    assert (trip["name_date"], trip["change"]) == (1648.07, 1)
    assert [leg["by"] for leg in trip["journey"]] == ["land", "sea"]
    # A list and a catalogue that differ would shift every step after the gap.
    monkeypatch.setitem(WARS[0], "n", 2)
    with pytest.raises(ValueError, match="3 steps in the catalogue, 2 in the list"):
        write_world(tmp_path / "again", tmp_path / "work2")


@pytest.mark.parametrize("address", ["javascript:alert(1)", "#/war/Other War", "//example.org"])
def test_a_link_that_is_no_web_address_is_refused(address, tmp_path, monkeypatch):
    monkeypatch.setitem(WAR_FILES["island-war"]["steps"][0], "link", {"href": address, "text": "Read more"})
    with pytest.raises(ValueError, match="not a web address"):
        write_world(tmp_path / "out", tmp_path / "work")


def test_size_is_the_reach_from_the_middle():
    # The middle of this square lies on the equator, and its corners about 14.1 degrees away.
    assert size([[[170, -10], [190, -10], [190, 10], [170, 10]]]) == pytest.approx(0.2462, abs=1e-3)


def test_a_border_file_that_misses_changes_is_refused(tmp_path, monkeypatch):
    monkeypatch.setitem(CHUNKS["1600"], "entries", CHUNKS["1600"]["entries"][:1])
    with pytest.raises(ValueError, match="does not reach"):
        write_world(tmp_path / "out", tmp_path / "work")
