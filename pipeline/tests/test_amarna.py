"""Amarna: a city that stands for fifteen years, the walls around its temples, the river near it, and the cliffs that smoothing must not wear down."""

import json
import os

import numpy as np
import pytest
import shapely

from atlas.derivations import amarna
from atlas.derivations.amarna import fabric, river, trees
from atlas.derivations.city import ground, landmarks, place
from atlas.importers.osm import Feature
from atlas.paths import REPO

# Every landmark as the release has it, which web/src/city/city.test.ts builds. ATLAS_WRITE_GL_CASE=1 writes it again after a
# change of the landmarks.
SHAPES = REPO / "shared/city-shapes/amarna.json"


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.AMARNA):
        yield


def footprint(entry: dict, shape: dict | None = None) -> shapely.geometry.base.BaseGeometry:
    x, y = place.spot(entry["at"])
    shape = shape or entry["shape"]
    return landmarks.footprint(landmarks.placed(shape, x, y, None, entry["id"]), "whole", x, y, entry["turn"], None)


def lines() -> tuple[shapely.geometry.base.BaseGeometry, list[Feature]]:
    """A straight Nile roughly where today's is, and lines for the western arm and the canal."""
    nile = place.line([[27.55, 30.848], [27.60, 30.856], [27.63, 30.863], [27.64, 30.879], [27.65, 30.891], [27.68, 30.897], [27.69, 30.8893], [27.72, 30.872], [27.80, 30.862]]).buffer(190)
    canal = [[27.55, 30.812], [27.6075, 30.8377], [27.6424, 30.8581], [27.6920, 30.8715], [27.7081, 30.8638]]
    north = [[27.7081, 30.8638], [27.7371, 30.8480], [27.80, 30.842]]
    arm = [[27.56, 30.811], [27.65, 30.790], [27.80, 30.785]]
    named = {"w58008019": arm, "w29702922": north, "w1079887758": canal}
    return nile, [Feature(name, {}, shapely.LineString([(lon, lat) for lat, lon in points])) for name, points in named.items()]


def waters() -> river.Waters:
    nile, features = lines()
    whole = shapely.union_all([nile, river._strip(features, {**river.ARM, **river.CANAL})])
    return river.waters(place.content("geography"), nile, whole, river.arm(features))


def test_the_old_river_runs_nearer_to_the_city_and_never_through_it():
    found, front = waters(), shapely.Point(place.spot([27.6400, 30.8925]))
    away = [found.before(year).distance(front) for year in (-1340, 1000)] + [found.today.distance(front)]
    assert away == sorted(away)
    assert 0 < away[0] < 900
    quarters = shapely.union_all([place.area(q["area"]) for q in place.content("geography")["city"]])
    assert found.before(-1340).intersection(quarters).area < 0.01 * quarters.area


def test_the_canal_is_dug_in_1873_and_the_western_arm_is_always_there():
    found = waters()
    canal, arm = (shapely.Point(place.spot(at)) for at in ([27.6750, 30.8669], [27.65, 30.790]))
    assert not found.before(1800).contains(canal)
    assert found.today.contains(canal)
    assert all(water.contains(arm) for water in (found.before(-1340), found.before(1000), found.today))


def test_no_landmark_stands_in_the_water_of_its_age():
    found = waters()
    for e in place.content("landmarks"):
        spot = shapely.Point(place.spot(e["at"]))
        for start, *_ in e["phases"]:
            if place.year(start) < 1800 and not e["id"].startswith("maru-aten"):
                assert not found.before(place.year(start)).contains(spot), (e["id"], start)


def test_the_temples_stand_inside_their_walls():
    geography, entries = place.content("geography"), {e["id"]: e for e in place.content("landmarks")}
    squares = {s["name"]: place.area(s["area"]) for s in geography["squares"]}
    great, small = squares["Enclosure of the Great Aten Temple"], squares["Enclosure of the Small Aten Temple"]
    assert 0.8 < great.area / (800 * 300) < 1.1
    assert 0.9 < small.area / (191 * 111) < 1.1
    for name in ("great-temple", "great-temple-tables-south", "great-temple-tables-north", "great-temple-sanctuary", "great-temple-stela", "butchers-yard"):
        assert great.buffer(1).contains(footprint(entries[name])), name
    for name in ("small-temple", "small-temple-tables"):
        assert small.buffer(1).contains(footprint(entries[name])), name


def test_landmarks_of_the_same_years_do_not_stand_in_each_other():
    # Gates stand in the walls of palaces, statues in their courts, and the bridge joins two of them.
    joined = ("palace-colossi", "royal-bridge", "north-palace", "monastery", "kom-el-nana", "stela-", "tomb-", "small-temple-gate", "kings-", "maru-aten")
    marks = [e for e in place.content("landmarks") if e["evidence"] != "standing" and not e["id"].startswith(joined)]
    for i, a in enumerate(marks):
        for b in marks[i + 1 :]:
            years = [(place.year(e["phases"][0][0]), place.year(e["phases"][0][1])) for e in (a, b)]
            if years[0][0] < years[1][1] and years[1][0] < years[0][1]:
                both = footprint(a).intersection(footprint(b)).area
                assert both < 0.06 * min(footprint(a).area, footprint(b).area), (a["id"], b["id"])


def test_the_city_is_built_and_left_within_twenty_years():
    entry = {"name": "Quarter", "area": [[27.6400, 30.8930], [27.6400, 30.8960], [27.6380, 30.8960], [27.6380, 30.8930]],
             "grown": [-1344, -1337], "left": [-1333, -1329], "built": 0.9, "estates": 0.4}
    dug = {"name": "Quarter", "from": 1912, "to": "now", "area": [[27.6400, 30.8930], [27.6400, 30.8945], [27.6380, 30.8945], [27.6380, 30.8930]]}
    made = fabric.city({"city": [entry], "excavated": [dug]}, shapely.Polygon())
    assert len(made.houses) > 150 and made.trees
    assert all(-1344 <= b.start < b.end <= -1329 for b in made.houses)
    assert all(b.shape.is_valid and b.shape.exterior.is_ccw for b in [*made.houses, *made.ruins])
    # Rich and poor stand side by side: walls around yards, and houses of a hundred square metres.
    assert sum(bool(b.shape.interiors) for b in made.houses) > 5
    small = [b.shape.area for b in made.houses if not b.shape.interiors and 60 < b.shape.area < 200]
    assert 90 < np.mean(small) < 150
    feet = [b for b in made.ruins if b.start == 1912]
    assert feet and all(b.end == place.NOW and b.height < 1 and b.shape.interiors for b in feet)
    assert all(b.start >= -1333 for b in made.ruins)
    again = fabric.city({"city": [entry], "excavated": [dug]}, shapely.Polygon())
    assert [b.shape.wkb for b in again.houses] == [b.shape.wkb for b in made.houses]


def test_the_cliffs_keep_their_edge_and_the_valley_is_smooth():
    grids = []
    for half, cells, middle in ((place.HALF, 520, (0.0, 0.0)), (place.INNER, 256, place.here().fine)):
        x, _ = ground.centres(half, cells, middle)
        grids.append(np.where(x > 3000, 150.0, 45.0) + np.where((x < 0) & (np.arange(cells) % 2 == 0), 4.0, 0.0))
    raw = ground.Ground(*grids, place.here().fine)
    soft = ground.Ground(*(np.full(g.shape, 46.0) for g in grids), raw.fine)
    made = amarna.cliffs(raw, soft, shapely.box(-place.HALF, -place.HALF, 1000, place.HALF))
    assert abs(float(made.at(3400, 5000)[0]) - 150) < 0.5
    assert abs(float(made.at(2400, 5000)[0]) - 45) < 0.5
    assert abs(float(made.at(-3000, 5000)[0]) - 46) < 0.1


def test_graves_get_the_slope_they_lie_on():
    n = 64
    x, _ = ground.centres(place.HALF, n)
    slope = ground.Ground(x / 100, ground.centres(place.INNER, n)[0] / 100, (0.0, 0.0))
    mark = {"at": [1000.0, 0.0, 10.0], "turn": 90.0, "shape": {"form": "graves", "width": 80, "depth": 200}}
    amarna.sloping([mark, {"at": [0.0, 0.0, 0.0], "turn": 0.0, "shape": {"kind": "obelisk"}}], slope)
    relief = np.array(mark["shape"]["relief"])
    # Its front faces east, where this ground rises by a metre in a hundred.
    assert relief.shape == (11, 5)
    assert relief[0] == pytest.approx(-1, abs=0.06) and relief[-1] == pytest.approx(1, abs=0.06)


def test_gardens_of_a_few_years_have_trees():
    before = [g for g in place.content("geography")["gardens"] if g["name"] == "Trees before the King's House"]
    x, y = place.spot(before[0]["area"][0])
    planted = trees.gardens(before, [], [(x + 500, y, -1340, -1331)])
    assert len(planted) > 5
    assert (planted[:, 4] >= -1343).all() and (planted[:, 5] == -1331).all()


def test_the_walls_of_the_ruins_come_from_the_map():
    inside, outside = (Feature(name, {"barrier": "wall"}, shapely.LineString([(lon, lat), (lon + 0.0002, lat)]))
                       for name, lat, lon in (("w1", 27.6465, 30.8965), ("w2", 27.7300, 30.8400)))
    found = amarna.ruined([inside, outside], place.content("geography"))
    assert [len(e["lines"]) for e in found] == [1, 0]
    assert found[0]["from"] == 1932


class Flat:
    """Level ground, 47 metres above the sea."""

    def at(self, x, _):
        return np.full(np.shape(np.atleast_1d(x)), 47.0)


def test_the_shared_case_has_every_landmark_as_the_release_does():
    """The recipes pass through here unread, and only the web app builds them. So it needs the same ones to test."""
    marks, *_ = landmarks.landmarks(place.content("landmarks"), [], Flat())
    made = [{key: m[key] for key in ("id", "at", "turn", "top", "shape", "phases", "outline") if key in m} for m in marks]
    if os.environ.get("ATLAS_WRITE_GL_CASE"):
        SHAPES.parent.mkdir(exist_ok=True)
        SHAPES.write_text("[\n" + ",\n".join(json.dumps(m, separators=(",", ":")) for m in made) + "\n]\n")
    assert json.loads(SHAPES.read_text()) == json.loads(json.dumps(made))
