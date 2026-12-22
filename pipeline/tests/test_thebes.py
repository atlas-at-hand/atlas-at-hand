"""Thebes: the Nile in its older beds, the temples along their axes, the walls with open gates, and houses of each age."""

import json
import os

import numpy as np
import pytest
import shapely

from atlas.derivations import thebes
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.thebes import fabric, river
from atlas.importers.osm import Feature
from atlas.paths import REPO

# Every landmark as the release has it, which web/src/city/city.test.ts builds. ATLAS_WRITE_GL_CASE=1 writes it again after a
# change of the landmarks.
SHAPES = REPO / "shared/city-shapes/thebes.json"


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.THEBES):
        yield


def entry(name: str) -> dict:
    return next(e for e in place.content("landmarks") if e["id"] == name)


def footprint(name: str) -> shapely.geometry.base.BaseGeometry:
    e = entry(name)
    x, y = place.spot(e["at"])
    return landmarks.footprint(landmarks.placed(e["shape"], x, y, None, name), "whole", x, y, e["turn"], None)


def nile() -> tuple[shapely.Polygon, shapely.Polygon]:
    """A straight river roughly where today's is, and it with the two sacred lakes."""
    today = place.line([[25.60, 32.565], [25.70, 32.635], [25.72, 32.648], [25.835, 32.72]]).buffer(250)
    lakes = [shapely.Point(place.spot(at)).buffer(40) for e in place.content("geography")["river"]["dug"] for at in e["at"]]
    return today, shapely.union_all([today, *lakes])


def test_the_river_covers_karnak_first_and_then_moves_away_from_the_temple():
    waters = river.waters(place.content("geography"), *nile())
    temple, quay = (shapely.Point(place.spot(entry(name)["at"])) for name in ("mk-temple", "quay"))
    assert waters.before(-2599).contains(temple)
    assert not waters.before(-2400).contains(temple)
    # The bank passes the place of the later landing place while the temple is small, and lies at it from Seti I on.
    assert waters.before(-1900).distance(quay) < 5
    assert 10 < waters.before(-1290).distance(quay) < 80
    assert waters.today.distance(quay) > 100


def test_the_harbour_of_amenhotep_iii_and_the_sacred_lakes_come_and_go_with_their_years():
    waters = river.waters(place.content("geography"), *nile())
    harbour = shapely.Point(place.spot([25.7070, 32.5965]))
    lake = shapely.Point(place.spot([25.71685, 32.65874]))
    assert [waters.before(year).contains(harbour) for year in (-1400, -1360, -1000)] == [False, True, False]
    assert [waters.before(year).contains(lake) for year in (-1500, -1400, 1900)] == [False, True, True]


def test_no_landmark_stands_in_the_water_of_its_age():
    waters = river.waters(place.content("geography"), *nile())
    for e in place.content("landmarks"):
        if "at" not in e:
            continue
        spot = shapely.Point(place.spot(e["at"]))
        for start, *_ in e["phases"]:
            if place.year(start) < 1900:
                assert not waters.before(place.year(start)).contains(spot), (e["id"], start)


def test_the_parts_of_karnak_stand_in_a_row_and_not_in_each_other():
    row = ["pylon-1", "shoshenq-court", "pylon-2", "hypostyle-hall", "pylon-3", "pylon-4", "wadjet-hall", "pylon-5", "pylon-6", "mk-temple", "akhmenu"]
    first, last = (np.array(place.spot(entry(name)["at"])) for name in (row[0], row[-1]))
    axis = (last - first) / np.hypot(*(last - first))
    along = [float((np.array(place.spot(entry(name)["at"])) - first) @ axis) for name in row]
    assert along == sorted(along)
    # The temple is some 330 metres long from the first pylon to the festival hall.
    assert 280 < along[-1] < 360
    for a, b in zip(row, row[1:], strict=False):
        both = footprint(a).intersection(footprint(b)).area
        assert both < 0.25 * min(footprint(a).area, footprint(b).area), (a, b)


def test_the_gates_in_the_walls_are_open():
    walls = [place.line(w["points"]).buffer(w["width"] / 2) for w in place.content("geography")["walls"] if place.year(w["from"]) <= -300 < place.year(w["to"])]
    whole = shapely.union_all(walls)
    for name in ("east-gate", "bab-el-amara", "bab-el-abd", "high-gate"):
        assert not whole.contains(shapely.Point(place.spot(entry(name)["at"]))), name


def test_the_plain_holds_the_mounds_of_villages_but_not_the_desert():
    n = 260
    x, y = ground.centres(place.HALF, n)
    grid = np.where(x < -5000, 120.0, 75.0)
    grid[(np.abs(x - 3000) < 250) & (np.abs(y) < 250)] = 84.0
    land = thebes.plain(ground.Ground(grid, grid), 80)
    assert land.contains(shapely.Point(3000, 0))
    assert not land.contains(shapely.Point(-9000, 0))
    assert land.area == pytest.approx(18_000 * 26_000, rel=0.03)


def test_houses_of_jeme_become_heaps_until_the_excavators_come():
    houses = [Building(shapely.box(i * 12, 0, i * 12 + 10, 10), "mudbrick", 7, 700, 800 + i, seed=i) for i in range(40)]
    heaps = fabric.heaps("Jeme", houses)
    assert 25 < len(heaps) <= 40
    assert all(h.kind == "ruin" and h.start >= 800 and h.end <= fabric.CLEARED + 9 for h in heaps)
    assert fabric.heaps("Sheikh Abd el-Qurna", houses) == []


def test_the_tomb_builders_leave_the_feet_of_their_walls_once_for_each_lot():
    spot = np.array(place.spot([25.72797, 32.60134]))
    lot = shapely.affinity.translate(shapely.box(-3, -7, 3, 7), *spot)
    houses = [Building(lot, "mudbrick", 3.4, start, start + 100, seed=5) for start in (-1500, -1350, -1200)]
    feet = fabric.feet("Deir el-Medina", houses, place.content("geography")["excavated"])
    assert len(feet) == 1
    assert (feet[0].start, feet[0].end) == (1922, place.NOW)


class Flat:
    """Level ground, 75 metres above the sea."""

    def at(self, x, _):
        return np.full(np.shape(np.atleast_1d(x)), 75.0)


def test_the_shared_case_has_every_landmark_as_the_release_does():
    """The recipes pass through here unread, and only the web app builds them. So it needs the same ones to test."""
    entries = place.content("landmarks")
    # OpenStreetMap's outlines are not in the repository, so a plain block stands for each.
    corners = [place.to_globe(x, y) for x, y in ((0, 0), (44, 0), (44, 26), (0, 26))]
    blocks = [Feature(e["osm"], {}, shapely.Polygon(corners)) for e in entries if "osm" in e]
    marks, *_ = landmarks.landmarks(entries, blocks, Flat())
    made = [{key: m[key] for key in ("id", "at", "turn", "top", "shape", "phases", "outline") if key in m} for m in marks]
    if os.environ.get("ATLAS_WRITE_GL_CASE"):
        SHAPES.parent.mkdir(exist_ok=True)
        SHAPES.write_text("[\n" + ",\n".join(json.dumps(m, separators=(",", ":")) for m in made) + "\n]\n")
    assert json.loads(SHAPES.read_text()) == json.loads(json.dumps(made))
