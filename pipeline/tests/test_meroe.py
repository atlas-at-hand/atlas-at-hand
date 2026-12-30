"""Meroë: the Nile in its older beds, the pyramids side by side on their ridge, the walled court of the kings, and houses of each age."""

import json
import os

import numpy as np
import pytest
import shapely

from atlas.derivations import meroe
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.meroe import fabric, river
from atlas.importers.osm import Feature
from atlas.paths import REPO

# Every landmark as the release has it, which web/src/city/city.test.ts builds. ATLAS_WRITE_GL_CASE=1 writes it again after a
# change of the landmarks.
SHAPES = REPO / "shared/city-shapes/meroe.json"


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MEROE):
        yield


def entry(name: str) -> dict:
    return next(e for e in place.content("landmarks") if e["id"] == name)


def footprint(name: str) -> shapely.geometry.base.BaseGeometry:
    e = entry(name)
    x, y = place.spot(e["at"])
    return landmarks.footprint(landmarks.placed(e["shape"], x, y, None, name), "whole", x, y, e["turn"], None)


def nile() -> tuple[shapely.Polygon, shapely.Polygon]:
    """A river roughly where today's is, and it with a pond."""
    today = shapely.LineString([(-1400, 13_000), (-1700, 3000), (-2900, 1000), (-3750, 0), (-4450, -1000), (-5600, -2500), (-7000, -5000), (-9000, -13_000)]).buffer(290)
    return today, shapely.union_all([today, shapely.Point(3000, 3000).buffer(60)])


def test_the_river_leaves_the_city_in_two_steps():
    waters = river.waters(place.content("geography"), *nile())
    city = footprint("royal-baths")
    away = [waters.before(year).distance(city) for year in (-200, 1900, 1970)] + [waters.today.distance(city)]
    assert 200 < away[0] < 600
    assert away[0] == away[1] < away[2] < away[3]


def test_the_reservoir_and_todays_ponds_hold_water_in_their_own_years():
    waters = river.waters(place.content("geography"), *nile())
    basin, pond = shapely.Point(-680, -1015), shapely.Point(3000, 3000)
    assert [waters.before(year).contains(basin) for year in (-500, 0, 1000)] == [False, True, False]
    assert not waters.before(1900).contains(pond) and waters.today.contains(pond)


def test_no_landmark_stands_in_the_water_of_its_age():
    waters = river.waters(place.content("geography"), *nile())
    for e in place.content("landmarks"):
        spot = shapely.Point(place.spot(e["at"]))
        for start, end, *_ in e["phases"]:
            for year in {max(place.year(start), place.here().first), min(place.year(end), 1950)}:
                if year > waters.ages[-1][0]:
                    continue
                assert not waters.before(year).contains(spot), (e["id"], year)


def test_no_pyramid_stands_in_another():
    kings = [e for e in place.content("landmarks") if e["shape"]["kind"] == "kushite"]
    assert len(kings) > 60
    cores = [place.rectangle(*place.spot(e["at"]), e["shape"]["side"], e["shape"]["side"], e["turn"]) for e in kings]
    for i, a in enumerate(cores):
        for j in range(i + 1, len(cores)):
            assert a.intersection(cores[j]).area < 0.12 * min(a.area, cores[j].area), (kings[i]["id"], kings[j]["id"])


def test_the_chapels_look_to_the_east():
    for e in place.content("landmarks"):
        if e["shape"]["kind"] == "kushite":
            assert 60 <= e["turn"] <= 135, e["id"]


def test_the_kings_live_inside_their_wall_and_amun_outside_it():
    wall = next(w for w in place.content("geography")["walls"] if w["name"] == "Wall of the Royal City")
    inside = shapely.Polygon(place.line(wall["points"]).coords)
    assert 0.8 < inside.area / (330 * 195) < 1.1
    assert all(inside.contains(footprint(name)) for name in ("palace-294", "palace-295", "royal-baths", "temple-292"))
    assert not any(inside.intersects(footprint(name).buffer(-3)) for name in ("amun-pylon", "amun-court", "amun-halls", "palace-750", "isis-temple"))


def test_the_temple_of_amun_is_as_long_as_its_ruin():
    parts = shapely.union_all([footprint(name) for name in ("amun-pylon", "amun-court", "amun-halls", "amun-sanctuary")])
    x, y = np.array(parts.convex_hull.exterior.coords).T
    along = x * np.sin(np.radians(114.5)) + y * np.cos(np.radians(114.5))
    assert 110 < np.ptp(along) < 135


def test_the_first_houses_are_round_and_the_last_ones_leave_stumps():
    rng = np.random.default_rng(1)
    assert fabric.house("round", shapely.box(0, 0, 8, 8), -900, -850, rng).kind == "hut"
    houses = [Building(shapely.box(i * 12, 0, i * 12 + 10, 10), "mudbrick", 4, 250, 330 + i, seed=i) for i in range(60)]
    heaps = fabric.heaps(houses)
    assert 20 < len(heaps) < 55
    assert all(h.height < 2 and h.end < 1200 for h in heaps)
    assert fabric.heaps([Building(shapely.box(0, 0, 8, 8), "mudbrick", 4, 0, 40, seed=3)]) == []


def test_the_ridge_of_the_pyramids_stays_a_hill():
    """The search for bare ground takes a ridge as narrow as a row of houses away, so it is put back."""
    hills = shapely.box(-100, -100, 100, 100)
    raw = ground.Ground(np.full((260, 260), 390.0), np.full((256, 256), 390.0))
    low = ground.Ground(np.full((260, 260), 360.0), np.full((256, 256), 360.0))
    made = meroe.with_hills(raw, low, hills)
    assert abs(float(made.at(0, 0)[0]) - 390) < 0.5
    assert abs(float(made.at(2000, 2000)[0]) - 360) < 0.01


class Flat:
    """Level ground, 355 metres above the sea."""

    def at(self, x, _):
        return np.full(np.shape(np.atleast_1d(x)), 355.0)


def test_the_shared_case_has_every_landmark_as_the_release_does():
    """The recipes pass through here unread, and only the web app builds them. So it needs the same ones to test."""
    entries = place.content("landmarks")
    corners = [place.to_globe(x, y) for x, y in ((0, 0), (44, 0), (44, 26), (0, 26))]
    blocks = [Feature(e["osm"], {}, shapely.Polygon(corners)) for e in entries if "osm" in e]
    marks, *_ = landmarks.landmarks(entries, blocks, Flat())
    made = [{key: m[key] for key in ("id", "at", "turn", "top", "shape", "phases", "outline") if key in m} for m in marks]
    if os.environ.get("ATLAS_WRITE_GL_CASE"):
        SHAPES.write_text("[\n" + ",\n".join(json.dumps(m, separators=(",", ":")) for m in made) + "\n]\n")
    assert json.loads(SHAPES.read_text()) == json.loads(json.dumps(made))
