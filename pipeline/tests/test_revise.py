"""Corrections to landmarks in a city that cannot be derived here."""

from atlas.derivations.city import place
from atlas.derivations.city.landmarks import described
from atlas.derivations.city.revise import revised

HALL = {"id": "hall", "name": "Hall", "at": [41.89, 12.48], "turn": 10, "rank": 2, "evidence": "standing", "built": "1891", "text": "A hall.", "wiki": "Hall",
        "shape": {"kind": "block", "width": 40, "depth": 20, "height": 9, "style": "plaster"}, "phases": [[1891, 2008, "whole"], [2008, "now", "ruin"]]}


def released(entry):
    x, y = place.spot(entry["at"])
    return {"id": entry["id"], "name": entry["name"], "at": [round(x, 1), round(y, 1), 21.5], "lat": 41.89, "lon": 12.48, **described(entry, x, y, None)}


def test_years_and_words_change_and_the_place_and_everything_else_stay():
    with place.visit(place.CITIES[0]):
        marks = [released(HALL), released({**HALL, "id": "other"})]
        assert revised([HALL, {**HALL, "id": "other"}], marks) == (marks, [], [])
        out, changed, refused = revised([{**HALL, "phases": [[1891, "now", "whole"]], "text": "A hall, drawn whole."}, {**HALL, "id": "other"}], marks)
    assert (changed, refused) == (["hall"], [])
    assert out[1] == marks[1] and out[0]["at"] == marks[0]["at"]
    assert out[0]["phases"] == [{"from": 1891, "to": place.NOW, "look": "whole"}] and out[0]["text"] == "A hall, drawn whole."


def test_what_would_need_other_houses_around_it_is_refused():
    with place.visit(place.CITIES[0]):
        marks = [released(HALL)]
        wider = {**HALL, "shape": {**HALL["shape"], "width": 90}}
        assert revised([wider], marks)[1:] == ([], ["hall: takes more land"])
        assert revised([{**HALL, "at": [41.8905, 12.48]}], marks)[2] == ["hall: moved"]
        assert revised([HALL, {**HALL, "id": "new"}], marks)[2] == ["new: new"]
        assert revised([], marks)[2] == ["hall: gone from the content"]
