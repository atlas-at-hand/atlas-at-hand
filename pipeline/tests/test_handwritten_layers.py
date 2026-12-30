"""The hand-written peoples before writing and trade routes, and the ways found between stops."""

import json

import numpy as np
import pytest
import yaml

from atlas import way
from atlas.derivations import early_peoples, trade_routes, viabundus
from atlas.derivations.road_use import STILL, Region, Use
from atlas.handwritten import NOW, Source, _year
from atlas.importers import viabundus as viabundus_source
from atlas.importers.itinere import Segment
from atlas.paths import SOURCES_DIR
from atlas.sources import load_source

GROUP = {
    "id": "reindeer-hunters", "name": "Reindeer hunters", "kind": "culture", "known_from": ["archaeology"], "note": "They hunt.", "sources": [],
    "ranges": [{"from": "17000 BCE", "shape": [[0, 44], [4, 44], [4, 48], [0, 48]]}, {"from": "15000 BCE", "shape": [[0, 44], [8, 44], [8, 50], [0, 50]]}],
    "until": "12000 BCE",
    "moves": [{"from": "13500 BCE", "until": "12500 BCE", "known_from": ["genetics"], "path": [[2, 47], [9, 51]]}],
}
ROUTES = {
    "places": {"west": {"name": "West", "at": [170.5, 10.5]}, "east": {"name": "East", "at": [-170.5, 10.5]}, "inland": {"name": "Inland", "at": [-168.5, 10.5]}},
    "routes": [{
        "id": "lane", "name": "Lane", "goods": ["salt"], "note": "Salt.", "sources": [],
        "legs": [
            {"way": "sea", "certainty": "conjectured", "stops": ["west", "east"], "periods": [["200 BCE", 300], [500, "now"]]},
            {"way": "track", "certainty": "hypothetical", "stops": ["east", "inland"], "periods": [[100, 300]]},
        ],
    }],
}


def test_years_before_year_one_need_their_era():
    assert [_year(v) for v in ("9500 BCE", 760, "now", "1 BCE")] == [-9499, 760, NOW, 0]
    with pytest.raises(ValueError, match="era"):
        _year(-500)
    with pytest.raises(ValueError):
        Source(title="A book", url="ftp://example.org")


def test_a_group_holds_each_area_until_the_next(tmp_path):
    path = tmp_path / "a.yaml"
    path.write_text(yaml.safe_dump([GROUP, {**GROUP, "id": "late", "until": "16000 BCE"}, {**GROUP, "colour": "red"}]))
    groups, faults = early_peoples.read(path)
    assert [g.id for g in groups] == ["reindeer-hunters"]
    assert groups[0].periods() == [(-16999, -14999), (-14999, -11999)]
    assert len(faults) == 2 and "must begin after" in faults[0] and "colour" in faults[1]


def test_peoples_come_out_as_the_map_reads_them(tmp_path, monkeypatch):
    content = tmp_path / "content"
    content.mkdir()
    (content / "a.yaml").write_text(yaml.safe_dump([GROUP]))
    monkeypatch.setattr(early_peoples, "CONTENT", content)
    [product] = early_peoples.peoples(load_source(SOURCES_DIR / "early-peoples.yaml"), None, tmp_path, "r")
    assert (product.layer, product.first_year, product.publishable) == ("peoples", -19999, True)
    [people] = json.loads((tmp_path / "web" / "r" / product.index).read_text())
    assert people["known_from"] == ["archaeology"]
    assert people["ranges"][1]["period"] == [-14999, -11999]
    assert people["moves"] == [{"period": [-13499, -12499], "path": [[2, 47], [9, 51]], "known_from": ["genetics"]}]


def test_the_same_id_twice_is_a_fault(tmp_path, monkeypatch):
    for name in "ab":
        (tmp_path / f"{name}.yaml").write_text(yaml.safe_dump([GROUP]))
    monkeypatch.setattr(early_peoples, "CONTENT", tmp_path)
    assert early_peoples.everyone()[1] == ["reindeer-hunters: used twice"]


def test_a_route_needs_its_places_and_uses_them_all(tmp_path):
    path = tmp_path / "a.yaml"
    path.write_text(yaml.safe_dump({**ROUTES, "places": {k: v for k, v in ROUTES["places"].items() if k != "inland"}}))
    assert trade_routes.read(path) == ([], ["a.yaml: lane: no place inland"])
    path.write_text(yaml.safe_dump({**ROUTES, "places": {**ROUTES["places"], "idle": {"name": "Idle", "at": [0, 0]}}}))
    assert trade_routes.read(path)[1] == ["a.yaml: no route uses idle"]


def test_a_way_over_a_sea_that_is_gone_runs_straight():
    leg = {"way": "sea", "straight": True, "periods": [[1, 2]], "certainty": "hypothetical", "stops": [[46.5, 30.8], [47.5, 30.8]]}
    line = trade_routes.course(trade_routes.Leg.model_validate(leg), {})
    assert line[0] == (46.5, 30.8) and line[-1] == (47.5, 30.8) and {y for _, y in line} == {30.8}
    with pytest.raises(ValueError, match="only a way by sea"):
        trade_routes.Leg.model_validate({**leg, "way": "river"})


def test_routes_over_180_degrees_come_out_in_one_piece(tmp_path, monkeypatch):
    content = tmp_path / "content"
    content.mkdir()
    (content / "a.yaml").write_text(yaml.safe_dump(ROUTES))
    monkeypatch.setattr(trade_routes, "CONTENT", content)
    monkeypatch.setattr(way, "water", lambda: None)
    for name in ("rivers", "_ground", "_riverbeds"):
        monkeypatch.setattr(trade_routes, name, lambda: None)

    def straight(leg, places):
        (a, b), (c, d) = trade_routes.stops(leg, places)
        return [(a, b), (c + 360 if c < a else c, d)]

    monkeypatch.setattr(trade_routes, "course", straight)
    land, sea = trade_routes.routes(load_source(SOURCES_DIR / "trade-routes.yaml"), None, tmp_path, "r")
    root = tmp_path / "web" / "r"
    [route] = json.loads((root / "trade-routes" / "routes.json").read_text())
    # The track east of 180 degrees is counted from the other side, and still the box is small.
    assert route["box"] == [170.5, 10.5, 191.5, 10.5]
    assert route["years"] == [-199, NOW]
    assert route["periods"] == [[-199, 300], [500, NOW]]
    assert (sea.first_year, sea.last_year, land.last_year) == (-199, None, 300)
    index = json.loads((root / sea.index).read_text())
    [far] = json.loads((root / index["far"]).read_text())
    assert [row[:3] + row[4:] for row in far] == [[2, -199, 300, 0], [2, 500, NOW, 0]]
    # Pieces of a degree at most: 19 degrees need 20 points.
    assert len(far[0][3]) == 40
    near = json.loads((root / land.index.replace("index", "near")).read_text())
    assert near[0][4:] == [0, None, "track"]


def test_a_way_goes_around_what_it_cannot_cross(monkeypatch):
    # A sea with a wall of land from the north almost to the south.
    grid = np.full((180 * way.PARTS, 360 * way.PARTS), -1000, np.int16)
    col = lambda lon: int((lon + 180) * way.PARTS)
    row = lambda lat: int((90 - lat) * way.PARTS)
    grid[row(20):row(2), col(4.5):col(5.5)] = 500
    monkeypatch.setattr(way, "heights", lambda: grid)
    monkeypatch.setattr(way, "water", way.water.__wrapped__)
    line = way.between((2, 8), (8, 8), "sea")
    assert np.allclose(line[0], (2, 8), atol=0.2) and np.allclose(line[-1], (8, 8), atol=0.2)
    assert min(lat for lon, lat in line if 4 < lon < 6) < 2.2


def test_lanes_turn_gently_on_open_water_and_still_touch_their_ports(monkeypatch):
    wet = np.ones((180 * way.PARTS, 360 * way.PARTS), bool)
    monkeypatch.setattr(way, "water", lambda: wet)
    corner = [(0.0, 0.0), (20.0, 0.0), (20.0, 20.0)]
    line = way.rounded(corner, [])
    assert (line[0], line[-1]) == ((0.0, 0.0), (20.0, 20.0)) and (20.0, 0.0) not in line
    turns = np.degrees(np.diff(np.unwrap(np.arctan2(*np.diff(np.array(line), axis=0).T[::-1]))))
    assert np.abs(turns).max() < 40
    assert way.rounded(corner, [(20.0, 0.0)]) == corner
    # A cape in the corner.
    wet[:, :] = False
    assert way.rounded(corner, []) == corner


def test_land_below_the_sea_is_land(monkeypatch):
    grid = np.full((180 * way.PARTS, 360 * way.PARTS), 100, np.int16)

    def fill(west, south, east, north, height):
        grid[int((90 - north) * way.PARTS):int((90 - south) * way.PARTS), int((west + 180) * way.PARTS):int((east + 180) * way.PARTS)] = height

    fill(-180, -10, -20, 40, -3000)
    fill(170, 0, 180, 10, -3000)
    fill(45, 38, 54, 50, -20)
    fill(49, 39, 52, 44, -500)
    fill(35, 31, 36, 32, -300)
    monkeypatch.setattr(way, "heights", lambda: grid)
    water = way.water.__wrapped__()
    at = lambda lon, lat: bool(water[int((90 - lat) * way.PARTS), int((lon + 180) * way.PARTS)])
    # The ocean on both sides of 180 degrees, the Caspian, its dry lowland, and Jericho.
    assert [at(-30, 0), at(175, 5), at(50, 41), at(47, 48), at(35.5, 31.5)] == [True, True, True, False, False]


REGION = Region(name="Here", countries=(276,), given_up=(500, 900), replaced=(1750, 1900), note="", sources=())


def test_viabundus_roads_outlast_the_source_until_modern_roads_come():
    def years(start=None, end=None, today=1.0, kind=2.5):
        segment = Segment(1, "", "Main Road", "Conjectured", start, end, None, None, ((10, 50), (11, 51)))
        road = viabundus.dated(segment, 1130, Use(today, kind, 1.0, 276), REGION)
        return road.first, road.last, road.replaced
    first, last, replaced = years()
    assert (first, last) == (1130, STILL) and abs(replaced - 1825) <= 12
    first, last, replaced = years(today=0.1)
    assert first == 1130 and abs(last - 1780) <= 12 and replaced == 0
    assert years(1400, 1500) == (1400, 1500, 0)
    assert years(start=1400)[0] == 1400


def test_medieval_roads_begin_with_the_places_they_join():
    def way(number, *line, start=None):
        return Segment(number, "", "Main Road", "Certain", start, None, None, None, line)
    a, b, c, d = (10.0, 50.0), (10.3, 50.0), (10.6, 50.0), (10.9, 50.0)
    settlements = [(*a, 903), (*b, 1012), (*c, 1163), (*d, 1231)]
    years = viabundus.begun([way(1, a, b), way(2, b, c), way(3, c, d, start=1301)], settlements).tolist()
    assert years == [1012, 1163, 1301]
    # A year that ends in 00 stands for its century, so that not all of them begin at once.
    assert viabundus.within(np.array([1200, 1250, 1275, 1231])).tolist() == [100, 50, 25, 0]


def test_reads_when_a_settlement_is_first_mentioned(tmp_path):
    path = tmp_path / "nodes.csv"
    path.write_text("\ufeffid,longitude,latitude,Settlement_From,Town_From\n1,10,50,1012,1250\n2,11,51,,1300\n3,12,52,,\n")
    assert viabundus_source.read_settlements(path) == [(10, 50, 1012), (11, 51, 1300)]


def test_reads_roads_of_viabundus_without_its_water(tmp_path):
    def edge(number, kind, **more):
        return {"properties": {"id": number, "type": kind, "zoomlevel": 1, "certainty": 3, "fromyear": None, "toyear": 1600, **more},
                "geometry": {"type": "LineString", "coordinates": [[10, 50], [11, 51]]}}
    path = tmp_path / "edges.json"
    path.write_text(json.dumps({"features": [edge(1, "land"), edge(2, "river"), edge(3, "land", zoomlevel=3, certainty=1)]}))
    first, second = viabundus_source.read_segments(path)
    assert (first.type, first.certainty, first.start, first.end) == ("Main Road", "Hypothetical", None, 1600)
    assert (second.id, second.type, second.certainty) == (3, "Secondary Road", "Certain")
    assert viabundus_source.read_land_roads(path) == [[(10, 50), (11, 51)]] * 2
