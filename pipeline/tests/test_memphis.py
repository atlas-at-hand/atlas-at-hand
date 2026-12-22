"""Memphis: the Nile in its older beds, the arm along the pyramids, the causeways from temple to temple, and houses of each age."""

import json
import os

import numpy as np
import pytest
import shapely

from atlas.derivations import memphis
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.memphis import fabric, river
from atlas.importers.osm import Feature
from atlas.paths import REPO

# Every landmark as the release has it, which web/src/city/city.test.ts builds. ATLAS_WRITE_GL_CASE=1 writes it again after a
# change of the landmarks.
SHAPES = REPO / "shared/city-shapes/memphis.json"


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MEMPHIS):
        yield


def entry(name: str) -> dict:
    return next(e for e in place.content("landmarks") if e["id"] == name)


def footprint(name: str) -> shapely.geometry.base.BaseGeometry:
    e = entry(name)
    x, y = place.spot(e["at"])
    return landmarks.footprint(landmarks.placed(e["shape"], x, y, None, name), "whole", x, y, e["turn"], None)


def nile() -> tuple[shapely.Polygon, shapely.Polygon]:
    """A straight river roughly where today's is, and it with the lake of Dahshur."""
    today = place.line([[29.700, 31.292], [29.80, 31.290], [29.86, 31.2855], [29.90, 31.285], [29.95, 31.268]]).buffer(300)
    lakes = [shapely.Point(place.spot(at)).buffer(200) for e in place.content("geography")["river"]["dug"] for at in e["at"]]
    return today, shapely.union_all([today, *lakes])


def test_the_river_leaves_the_walls_of_memphis_for_the_east():
    waters = river.waters(place.content("geography"), *nile())
    wall = shapely.Point(place.spot([29.8580, 31.2648]))
    away = [waters.before(year).distance(wall) for year in (-1250, 640, 1200)] + [waters.today.distance(wall)]
    assert away[0] < 150 and away[1] < 150
    assert away[0] < away[2] < away[3]
    assert away[3] > 1200


def test_the_western_arm_shrinks_and_is_gone_before_the_persians():
    waters = river.waters(place.content("geography"), *nile())
    across = place.line([[29.8350, 31.2200], [29.8350, 31.2400]])
    wide = [waters.before(year).intersection(across).length for year in (-2500, -1700, -1200, -500)]
    assert 220 < wide[0] < 380
    assert wide == sorted(wide, reverse=True)
    assert wide[-1] == 0


def test_the_valley_temples_lie_at_the_water_of_their_kings():
    waters = river.waters(place.content("geography"), *nile())
    for name, year in (("sahure-valley", -2470), ("nyuserre-sun-gate", -2420), ("unas-valley", -2345), ("pepi-2-valley", -2240), ("bent-valley", -2590)):
        assert 0 < waters.before(year).distance(footprint(name)) < 160, name


def test_no_landmark_stands_in_the_water_of_its_age():
    waters = river.waters(place.content("geography"), *nile())
    for e in place.content("landmarks"):
        if "at" not in e:
            continue
        spot = shapely.Point(place.spot(e["at"]))
        for start, *_ in e["phases"]:
            if place.year(start) < 1800:
                assert not waters.before(place.year(start)).contains(spot), (e["id"], start)


def test_a_causeway_joins_the_two_temples_of_its_king():
    ways = {w["name"]: place.line(w["points"]) for w in place.content("geography")["walls"] if w["name"].startswith("Causeway of")}
    for king, upper, lower in (("Unas", "unas-temple", "unas-valley"), ("Sahure", "sahure-temple", "sahure-valley"), ("Pepi II", "pepi-2-temple", "pepi-2-valley")):
        way = ways[f"Causeway of {king}"]
        assert way.distance(footprint(upper)) < 25, king
        assert way.distance(footprint(lower)) < 25, king


def test_djoser_stands_inside_his_wall_and_no_pyramid_in_another():
    wall = next(w for w in place.content("geography")["walls"] if w["name"] == "Wall of Djoser")
    inside = shapely.Polygon(place.line(wall["points"]).coords)
    assert 0.9 < inside.area / (545 * 278) < 1.1
    assert all(inside.contains(footprint(name)) for name in ("djoser", "djoser-temple", "sed-court", "house-south", "house-north", "south-tomb"))
    kings = [e["id"] for e in place.content("landmarks") if e["name"].startswith("Pyramid of")]
    assert len(kings) > 15
    for i, a in enumerate(kings):
        for b in kings[i + 1 :]:
            assert footprint(a).intersection(footprint(b)).area < 1, (a, b)


def test_the_plain_ends_at_the_desert():
    n = 260
    x, _ = ground.centres(place.HALF, n)
    grid = np.where(x < 0, 50.0, 21.0)
    land = memphis.plain(ground.Ground(grid, grid), place.content("geography")["plain"])
    assert land.contains(shapely.Point(3000, 0))
    assert not land.contains(shapely.Point(-3000, 0))


def test_houses_of_memphis_become_heaps_until_the_farmers_dig_them_up():
    houses = [Building(shapely.box(i * 12, 0, i * 12 + 10, 10), "mudbrick", 7, 500, 640 + i, seed=i) for i in range(60)]
    heaps = fabric.heaps("Memphis", houses)
    assert 15 < len(heaps) < 60
    assert all(h.kind == "ruin" and h.start >= 640 and h.end <= fabric.CLEARED + 9 for h in heaps)
    assert fabric.heaps("Men-nefer, the town of the pyramid of Pepi I", houses) == []


class Flat:
    """Level ground, 20 metres above the sea."""

    def at(self, x, _):
        return np.full(np.shape(np.atleast_1d(x)), 20.0)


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


def test_the_ground_under_the_pyramids_is_that_beside_them():
    """The fine ground lies off the middle, and relief must look for the river and the mounds where it lies."""
    east, north = place.here().fine
    wide, fine = (ground.centres(half, cells, middle) for half, cells, middle in
                  ((place.HALF, 260, (0.0, 0.0)), (place.INNER, 256, (east, north))))
    mound = place.rectangle(east + 500, north - 700, 200, 200, 0)
    raw = ground.Ground(*(np.where(shapely.contains_xy(mound, x, y), 90.0, 40.0) for x, y in (wide, fine)), (east, north))
    made = relief(raw, raw, shapely.Polygon(), mound.buffer(20))
    assert made.fine == raw.fine
    assert np.abs(made.inner - 40).max() < 0.01
    assert abs(float(made.at(east + 500, north - 700)[0]) - 40) < 0.01
