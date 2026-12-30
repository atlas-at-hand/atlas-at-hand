"""Abydos: rows of graves around the kings, a town whose heaps lie in the desert, a canal that is a guess, and a pit that opens in 1913."""

import json
import os

import numpy as np
import pytest
import shapely

from atlas.derivations import abydos
from atlas.derivations.abydos import fabric, river
from atlas.derivations.amarna.fabric import PLAIN
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.shores import Waters
from atlas.paths import REPO

# Every landmark as the release has it, which web/src/city/city.test.ts builds. ATLAS_WRITE_GL_CASE=1 writes it again after a
# change of the landmarks.
SHAPES = REPO / "shared/city-shapes/abydos.json"
NILE = [[26.05, 32.070], [26.15, 32.045], [26.21, 32.012], [26.25, 32.008], [26.33, 31.975]]


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.ABYDOS):
        yield


def entries() -> dict[str, dict]:
    return {e["id"]: e for e in place.content("landmarks")}


def footprint(entry: dict) -> shapely.geometry.base.BaseGeometry:
    x, y = place.spot(entry["at"])
    return landmarks.footprint(landmarks.placed(entry["shape"], x, y, None, entry["id"]), "whole", x, y, entry["turn"], None)


def waters() -> Waters:
    nile = place.line(NILE).buffer(220)
    return river.waters(place.content("geography"), nile, nile)


def test_the_canal_reaches_the_temple_while_it_is_in_use():
    found, harbour = waters(), shapely.Point(place.spot([26.1871, 31.9210]))
    assert not found.before(-1300).buffer(60).contains(harbour)
    assert all(found.before(year).buffer(60).contains(harbour) for year in (-1200, -19, 600))
    assert not found.today.buffer(60).contains(harbour)


def test_no_landmark_stands_in_the_water_of_its_age():
    found = waters()
    for e in place.content("landmarks"):
        spot = shapely.Point(place.spot(e["at"]))
        begun = [place.year(start) + 1 for start, *_ in e["phases"]]
        assert not any(found.before(year).contains(spot) for year in begun if year < 1900), e["id"]


def test_the_temples_stand_inside_their_walls():
    squares = {s["name"]: place.area(s["area"]) for s in place.content("geography")["squares"]}
    marks = entries()
    for name in ("seti-pylon", "seti-first-court", "seti-second-court", "seti-temple", "seti-annex", "seti-palace", "seti-magazines"):
        assert squares["Ground of Seti's temple"].buffer(2).contains(footprint(marks[name])), name
    for name in ("ramesses-pylon", "ramesses-court", "ramesses-temple", "ramesses-magazines"):
        assert squares["Ground of the temple of Ramesses II"].buffer(2).contains(footprint(marks[name])), name
    for name in ("temple-osiris", "osiris-pylon"):
        assert squares["Ground of the temple of Osiris"].buffer(2).contains(footprint(marks[name])), name


def test_landmarks_of_the_same_years_do_not_stand_in_each_other():
    # Rooms of one building touch, chapels lie under the Portal Temple, and marks for graves are scattered between larger tombs.
    joined = ("seti-", "ramesses-", "portal-", "osiris-pylon", "amasis-shrine", "cemetery-u", "senusret-temple", "deir-", "enclosure-", "osireion")
    marks = [e for e in place.content("landmarks") if not e["id"].startswith(joined)]
    for i, a in enumerate(marks):
        for b in marks[i + 1 :]:
            years = [(place.year(e["phases"][0][0]), place.year(e["phases"][0][1])) for e in (a, b)]
            if years[0][0] < years[1][1] and years[1][0] < years[0][1]:
                both = footprint(a).intersection(footprint(b)).area
                assert both < 0.06 * min(footprint(a).area, footprint(b).area), (a["id"], b["id"])


def test_the_kings_follow_each_other():
    order = ("tomb-uj", "tomb-iry-hor", "tomb-ka", "tomb-narmer", "tomb-aha", "tomb-djer", "tomb-djet", "tomb-merneith", "tomb-den", "tomb-anedjib",
             "tomb-semerkhet", "tomb-qaa", "tomb-peribsen", "tomb-khasekhemwy")
    marks = entries()
    begun = [place.year(marks[name]["phases"][0][0]) for name in order]
    assert begun == sorted(begun) and len(set(begun)) == len(begun)
    # People of the court are buried beside the kings of the First Dynasty only.
    graves = {name: marks[name]["shape"].get("graves", 0) for name in order}
    # Those of Semerkhet and Qa'a are built against the kings' chambers under one mound and do not show.
    assert [name for name, count in graves.items() if count] == ["tomb-aha", "tomb-djer", "tomb-djet", "tomb-merneith", "tomb-den", "tomb-anedjib"]
    assert graves["tomb-djer"] == max(graves.values()) == 318


def test_the_names_of_the_towns_are_those_that_leave_heaps():
    assert set(fabric.HEAPS) <= {t["name"] for t in place.content("geography")["towns"]}


def test_the_heaps_of_wah_sut_lie_bare_in_the_desert():
    geography = place.content("geography")
    town = [t for t in geography["towns"] if t["name"].startswith("Wah-Sut")]
    made = fabric.towns({**geography, "towns": town}, waters(), shapely.Polygon())
    houses = [b for b in made if b.start < -1700]
    assert len(houses) > 20
    assert all(b.kind != "ruin" for b in made)
    assert any(b.kind == PLAIN and b.start > -1750 for b in made)


def test_the_pit_of_the_osireion_is_cut_into_the_finer_ground_only():
    flat = ground.Ground(np.full((520, 520), 73.0), np.full((1024, 1024), 73.0), place.here().fine)
    entry = entries()["osireion"]
    made = abydos.dug_out(flat, entry, 73.0)
    x, y = place.spot(entry["at"])
    assert float(made.at(x, y)[0]) < 73 - entry["shape"]["sunk"]
    assert float(made.at(x + 60, y + 60)[0]) == pytest.approx(73, abs=0.2)
    assert (made.all == 73).all()


class Flat:
    """Level ground, 72 metres above the sea."""

    def at(self, x, _):
        return np.full(np.shape(np.atleast_1d(x)), 72.0)


def test_the_shared_case_has_every_landmark_as_the_release_does():
    """The recipes pass through here unread, and only the web app builds them. So it needs the same ones to test."""
    marks, *_ = landmarks.landmarks(place.content("landmarks"), [], Flat())
    made = [{key: m[key] for key in ("id", "at", "turn", "top", "shape", "phases", "outline") if key in m} for m in marks]
    if os.environ.get("ATLAS_WRITE_GL_CASE"):
        SHAPES.parent.mkdir(exist_ok=True)
        SHAPES.write_text("[\n" + ",\n".join(json.dumps(m, separators=(",", ":")) for m in made) + "\n]\n")
    assert json.loads(SHAPES.read_text()) == json.loads(json.dumps(made))
