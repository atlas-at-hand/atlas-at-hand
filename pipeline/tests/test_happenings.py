"""Battles, events and voyages: their dates, their checks, and the files the map reads."""

import json

import pytest
import yaml

from atlas.derivations import happenings
from atlas.paths import SOURCES_DIR
from atlas.sources import load_source

EVENT = {
    "id": "a-meeting", "name": "A meeting", "kind": "event", "summary": "Two people meet.", "city": "rome",
    "start": "-44-03-14T20:00", "end": "-44-03-15T12:00", "view": {"center": [12.48, 41.89], "size_km": [2, 1]},
    "sides": [{"id": "one", "name": "One", "ink": "red"}],
    "units": [{"id": "guests", "side": "one", "name": "Guests", "type": "crowd", "track": [{"t": "-44-03-15T10:00", "at": [12.48, 41.89]}]}],
    "people": [{"id": "host", "name": "Host", "side": "one", "track": [{"t": "-44-03-14T20:00", "at": [12.48, 41.89]}, {"t": "-44-03-15T10:00", "with": "guests"}]}],
    "moments": [
        {"t": "-44-03-14T21:00", "title": "Evening", "view": {"center": [12.48, 41.89], "height": 500, "tilt": 50}, "body": ["They wait."]},
        {"t": "-44-03-15T10:30", "title": "Morning", "view": {"center": [12.48, 41.89], "size_km": [2, 1]}, "body": ["They meet."]},
    ],
    "sources": [],
}

WALL = {"id": "wall", "side": "one", "name": "A wall", "kind": "wall", "from": "-44-03-15T09:00", "points": [[12.48, 41.89], [12.49, 41.89]], "basis": "Its course is a guess."}
DITCH = {"id": "ditch", "side": "one", "name": "A ditch", "kind": "trench", "ground": ["Ditch"], "basis": "Dug out in 1990", "estimate": False}
GROUND = {"features": [
    {"kind": "ditch", "name": "Ditch", "from": "-44-03-15T08:00", "until": "-44-03-15T11:00"},
    {"kind": "earthwork", "name": "Ditch", "from": "-44-03-15T09:00"},
    {"kind": "hill", "name": "Moat"},
]}


def made(tmp_path, monkeypatch, **changes):
    monkeypatch.setattr(happenings, "CONTENT", tmp_path)
    monkeypatch.setattr(happenings, "GROUNDS", tmp_path / "grounds")
    (tmp_path / "grounds").mkdir(exist_ok=True)
    (tmp_path / "grounds" / "a-meeting.yaml").write_text(yaml.safe_dump(GROUND))
    (tmp_path / "a-meeting.yaml").write_text(yaml.safe_dump({**EVENT, **changes}))
    return happenings.everything()


def test_days_follow_the_calendar_of_their_time():
    # Battle of Hastings, the last Julian day and the first Gregorian one, and the Ides of March.
    for date, number in (((1066, 10, 14), 2110701), ((1582, 10, 4), 2299160), ((1582, 10, 15), 2299161), ((-43, 3, 15), 1705426), ((2000, 1, 1), 2451545)):
        assert happenings.day_number(*date) == number
        assert happenings.date_of(number) == date
    for wrong in ("0000-01-01", "2023-02-29", "15 March 44 BCE"):
        with pytest.raises(ValueError):
            happenings._minute(wrong)


@pytest.mark.parametrize("changes, fault", [
    ({"city": "atlantis"}, "no city atlantis"),
    ({"war": "caesars-civil-war", "step": 999}, "no step 999"),
    ({"war": "caesars-civil-war"}, "come together"),
    ({"sides": [{"id": "two", "name": "Two"}]}, "no side one"),
    ({"units": []}, "no unit guests"),
    ({"moments": EVENT["moments"][::-1]}, "order of time"),
    ({"end": "-44-03-15T10:00"}, "outside the start and the end"),
    ({"view": {"center": [12.48, 41.89]}}, "either size_km or height"),
    ({"people": [{**EVENT["people"][0], "commander": "nobody"}]}, "no commander nobody"),
    ({"id": "another"}, "named after it"),
    ({"days": False}, "no hours"),
    ({"city": None, "frozen": True}, "frozen is a city"),
    ({"units": [{**EVENT["units"][0], "track": [{"t": "-44-03-15T10:00", "at": [12.48, 41.89], "route": "told"}]}]}, "a route is told only"),
    ({"lines": [{**WALL, "side": "two"}]}, "no side two"),
    ({"lines": [{**WALL, "id": "guests"}]}, "guests is used twice"),
    ({"lines": [{**WALL, "ground": ["Rampart"]}]}, "either `points` or `ground`"),
    ({"lines": [{**DITCH, "ground": ["Moat"]}]}, "no line 'Moat'"),
    ({"lines": [{**WALL, "until": "-44-03-14T20:00"}]}, "begin before it ends"),
    ({"units": [{**EVENT["units"][0], "type": "infantry", "figures": 200}]}, "only a crowd"),
    ({"units": [{**EVENT["units"][0], "figures": 5000}]}, "less than or equal to 600"),
    ({"snow": [{"center": [12.48, 41.89], "radius_km": 0, "basis": "A guess"}]}, "greater than 0"),
])
def test_faults_are_named(tmp_path, monkeypatch, changes, fault):
    _, faults = made(tmp_path, monkeypatch, **changes)
    assert len(faults) == 1 and fault in faults[0]


def test_a_story_may_say_that_its_days_and_ways_are_not_known(tmp_path, monkeypatch):
    track = [{"t": "-44-03-15T10:00", "at": [12.48, 41.89], "route": "told"}, {"t": "-44-03-15T11:00", "at": [12.49, 41.89]}]
    found, faults = made(tmp_path, monkeypatch, clock=False, days=False, hypothetical=True, units=[{**EVENT["units"][0], "track": track}])
    assert not faults
    story = happenings.written(found[0])
    assert (story["days"], story["hypothetical"]) == (False, True)
    assert [point.get("sure") for point in story["units"][0]["track"]] == [True, None]
    plain = happenings.written(made(tmp_path, monkeypatch)[0][0])
    assert "days" not in plain and "hypothetical" not in plain


def test_walls_trenches_and_snow_have_their_times(tmp_path, monkeypatch):
    snow = {"center": [12.48, 41.89], "radius_km": 30, "until": "-44-03-15T00:00", "basis": "It snowed."}
    found, faults = made(tmp_path, monkeypatch, lines=[WALL, DITCH], snow=[snow])
    assert not faults
    story = happenings.written(found[0])
    wall, ditch = story["lines"]
    assert wall == {"id": "wall", "side": "one", "name": "A wall", "kind": "wall", "at": [(12.48, 41.89), (12.49, 41.89)], "basis": "Its course is a guess", "from": 33 * 60}
    # The ditch stands from its first part on, and its second part is never taken away.
    assert (ditch["ground"], ditch["from"], ditch.get("until"), ditch["measured"]) == (["Ditch"], 32 * 60, None, True)
    assert story["snow"] == [{"at": (12.48, 41.89), "radius": 30, "basis": "It snowed", "until": 24 * 60}]
    plain = happenings.written(made(tmp_path, monkeypatch)[0][0])
    assert "lines" not in plain and "snow" not in plain


def test_a_story_may_have_a_frozen_city_and_no_ways(tmp_path, monkeypatch):
    found, faults = made(tmp_path, monkeypatch, frozen=True, ways=False)
    story, plain = happenings.written(found[0]), happenings.written(made(tmp_path, monkeypatch)[0][0])
    assert not faults and (story["frozen"], story["ways"]) == (True, False)
    assert "frozen" not in plain and "ways" not in plain


@pytest.mark.parametrize("event, right", [
    ({"kind": "leaves", "text": "That afternoon she has to say whose body it is."}, False),
    ({"kind": "leaves", "text": "She goes home."}, True),
    ({"kind": "leaves"}, True),
    ({"kind": "killed"}, False),
    ({"kind": "wounded", "text": "Hit in the leg. He dies on 9 April."}, False),
    ({"kind": "wounded", "text": "Hit in the leg (from a letter of 9 April). Brought in on the night of 14/15 March."}, True),
])
def test_nobody_is_told_of_what_is_still_to_come(tmp_path, monkeypatch, event, right):
    host = {**EVENT["people"][0], "later": "He lives to be old.", "events": [{"t": "-44-03-15T11:00", **event}]}
    found, faults = made(tmp_path, monkeypatch, people=[host])
    assert (faults == []) is right
    if right:
        assert happenings.written(found[0])["people"][0]["later"] == "He lives to be old."


def test_a_happening_comes_out_as_the_map_reads_it(tmp_path, monkeypatch):
    assert made(tmp_path, monkeypatch)[1] == []
    data = tmp_path / "data"
    stale = data / "web" / "r" / "happenings" / "old.json"
    stale.parent.mkdir(parents=True)
    stale.write_text("{}")
    [product] = happenings.happenings(load_source(SOURCES_DIR / "happenings.yaml"), None, data, "r")
    assert (product.layer, product.first_year, product.last_year, product.publishable) == ("happenings", -43, -43, True)
    folder = data / "web" / "r" / "happenings"
    assert sorted(p.name for p in folder.iterdir()) == ["a-meeting.json", "index.json"]
    [entry] = json.loads((folder / "index.json").read_text())
    assert entry["years"] == [-43, -43] and entry["city"] == "rome" and entry["moments"] == 2 and entry["checked"] is False
    one = json.loads((folder / "a-meeting.json").read_text())
    assert (one["day"], one["from"], one["until"]) == (1705425, 20 * 60, 36 * 60)
    assert one["moments"][0]["view"] == {"at": [12.48, 41.89], "height": 500, "tilt": 50, "heading": 0}
    assert one["people"][0]["track"][1] == {"m": 34 * 60, "with": "guests"}
    assert one["units"][0]["looks"] == "crowd"


@pytest.mark.parametrize("kind, looks", [("ship", "ship"), ("aircraft", "air"), ("train", "rail")])
def test_a_journey_has_ships_planes_and_trains(tmp_path, monkeypatch, kind, looks):
    found, faults = made(tmp_path, monkeypatch, units=[{**EVENT["units"][0], "type": kind}])
    assert not faults
    assert happenings.written(found[0])["units"][0]["looks"] == looks


def test_one_happening_written_twice_is_named(tmp_path, monkeypatch):
    [one] = made(tmp_path, monkeypatch)[0]
    assert "are they one?" in happenings.likely_doubles([one, one.model_copy(update={"id": "again"})])[0]


def test_the_files_have_no_faults():
    assert happenings.everything()[1] == []


def test_a_unit_keeps_its_state_and_a_view_carries_on(tmp_path, monkeypatch):
    track = [{"t": "-44-03-15T10:00", "at": [179.999, 0], "state": "routed"}, {"t": "-44-03-15T10:20", "at": [180.001, 0]}, {"t": "-44-03-15T10:40", "at": [180.002, 0], "state": "formed"}]
    second = {key: value for key, value in EVENT["moments"][1].items() if key != "view"}
    first = {**EVENT["moments"][0], "city_year": -50}
    [one], faults = made(tmp_path, monkeypatch, units=[{**EVENT["units"][0], "track": track, "commander": "host"}], moments=[first, second])
    assert faults == []
    out = happenings.written(one)
    assert [point.get("state", "formed") for point in out["units"][0]["track"]] == ["routed", "routed", "formed"]
    assert out["units"][0]["track"][1]["at"][0] == pytest.approx(-179.999)
    assert out["moments"][1]["view"] == out["moments"][0]["view"] and out["moments"][1]["cityYear"] == -50
