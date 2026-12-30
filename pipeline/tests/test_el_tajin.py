"""El Tajín: 365 niches, homes beyond the streams and above the floods, plazas at their heights, and today's roads."""

import json
import os

import numpy as np
import pytest
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.el_tajin import fabric, modern, relief
from atlas.importers.osm import Feature
from atlas.paths import REPO

# Every landmark as the release has it, which web/src/city/city.test.ts builds. ATLAS_WRITE_GL_CASE=1 writes it again after a
# change of the landmarks.
SHAPES = REPO / "shared/city-shapes/el_tajin.json"


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.EL_TAJIN):
        yield


def surface(shape) -> ground.Ground:
    """A ground whose heights are `shape(x, y)`, in small grids."""
    return ground.Ground(*(np.asarray(shape(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


LEVELS = [["100 BCE", 0.1], [900, 1.0], [1100, 1.0], [1200, 0.0]]


def test_homes_stand_on_the_hill_and_not_on_the_low_ground():
    hill = {"name": "Hill", "at": spot(500, 0), "reach": 300, "above": 120, "homes": 90, "levels": LEVELS}
    stream = shapely.box(560, -400, 580, 400)
    houses, lived = fabric.hills([hill], surface(lambda x, y: 100 + np.clip(x, 0, 1000) * 0.05), stream)
    middles = np.array([row[:2] for row in lived])
    assert 50 < len(lived) <= 90
    assert middles[:, 0].min() > 385
    assert not any(stream.dwithin(shapely.Point(at), 10) for at in middles)
    near, _ = cKDTree(middles).query(middles, k=2)
    assert near[:, 1].min() > 20
    alive = lambda year: sum(b.start <= year < b.end for b in houses)  # noqa: E731
    assert 0 < alive(-99) < alive(500) < alive(1050) and alive(1260) == 0
    assert 1 <= alive(1050) / len(lived) <= 3


def test_no_home_stands_on_a_steep_slope():
    hill = {"name": "Hill", "at": spot(0, 0), "reach": 250, "above": 0, "homes": 90, "levels": LEVELS}
    _, lived = fabric.hills([hill], surface(lambda x, y: 100 + np.where(x > 0, x * 0.8, 0)), shapely.Polygon())
    assert lived and max(x for x, *_ in lived) < 40


def test_hamlets_keep_away_from_the_homes_of_the_city():
    ring = {"name": "Around", "at": spot(0, 0), "from": 0, "until": 9000, "groups": 3, "levels": LEVELS}
    _, farms = fabric.rural({"rural": [ring]}, surface(lambda x, y: np.full_like(x, 100.0)), shapely.Polygon(), [(0.0, 0.0, 0, 9)])
    assert len(farms) > 300
    assert min(np.hypot(x, y) for x, y, *_ in farms) > 60


def test_the_plazas_have_their_heights():
    levels = [{"area": [spot(-50, -50), spot(50, -50), spot(50, 50), spot(-50, 50)], "height": 121.5}]
    out = relief.levelled(surface(lambda x, y: np.full_like(x, 130.0)), levels)
    assert out.at(np.array([0.0, 400.0]), np.array([0.0, 0.0])) == pytest.approx([121.5, 130], abs=0.1)


def test_a_main_road_is_a_way_of_earth_before_it_is_paved():
    line = shapely.LineString([spot(-2000, 0)[::-1], spot(2000, 0)[::-1]])
    features = [Feature("w1", {"highway": "primary"}, line), Feature("w2", {"highway": "path"}, line)]
    middles, starts = cKDTree(np.random.default_rng(1).uniform(-3000, 3000, (200, 2))), np.full(200, 1985)
    roads = modern.roads(features, place.content("geography"), middles, starts, shapely.Polygon())
    assert {(r["surface"], r["from"]) for r in roads} == {("earth", modern.MOTOR), ("asphalt", 1980)}
    assert len(modern.paths(features, (0.0, 0.0))) == 1 and not modern.paths(features, (9000.0, 0.0))


def test_the_roofs_of_the_towns_look_to_the_sky():
    """A ring that runs the wrong way round gets no sloping roof."""
    houses = fabric.towns(place.content("geography"), shapely.Polygon())
    assert {b.kind for b in houses} == {"kayabuki", "courtyard", "jutaku"}
    assert all(b.shape.exterior.is_ccw and b.rise > 0 for b in houses)
    assert 50 < sum(b.start <= 1300 < b.end for b in houses) < sum(b.start <= 1940 < b.end for b in houses)


def entries() -> dict[str, dict]:
    return {e["id"]: e for e in place.content("landmarks")}


def test_the_city_has_its_ball_courts_and_the_pyramid_six_steps_and_a_temple():
    marks = entries()
    courts = [e for e in marks.values() if e["shape"].get("form") == "court" and any(p[2] == "whole" for p in e["phases"])]
    # Of the 20 that are known, these are the ones whose places could be found.
    assert len(courts) == 14
    pyramid = marks["pyramid-of-the-niches"]
    assert pyramid["phases"][-1][2] == "ruin" and pyramid["shape"]["tiers"] == 6 and "temple" in pyramid["shape"]


def test_the_great_buildings_do_not_stand_in_each_other():
    """But for what stands on the platform of Building 5, the stalls on their plaza and what the great fret holds."""
    own = {i: landmarks.footprint(e["shape"], "floor", *place.spot(e["at"]), e["turn"], None) for i, e in entries().items() if e["shape"]["kind"] == "tajin" and e["shape"]["form"] in ("pyramid", "court") and "lift" not in e["shape"]}
    alive = {i: (place.year(e["phases"][0][0]), place.year(e["phases"][-1][1])) for i, e in entries().items()}
    names = sorted(own)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if alive[a][0] < alive[b][1] and alive[b][0] < alive[a][1]:
                assert own[a].intersection(own[b]).area < 0.12 * min(own[a].area, own[b].area), (a, b)


def test_each_building_has_one_look_a_year_and_all_say_what_is_estimated():
    for entry in entries().values():
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b <= c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]
        if entry["evidence"] == "inferred":
            assert "estimate" in entry["text"] or "guess" in entry["text"], entry["id"]


class Flat:
    """Level ground, 130 metres above the sea."""

    def at(self, x, _):
        return np.full(np.shape(np.atleast_1d(x)), 130.0)


def test_the_shared_case_has_every_landmark_as_the_release_does():
    """The recipes pass through here unread, and only the web app builds them. So it needs the same ones to test."""
    listed = place.content("landmarks")
    corners = [place.to_globe(x, y) for x, y in ((0, 0), (44, 0), (44, 26), (0, 26))]
    blocks = [Feature(e["osm"], {}, shapely.Polygon(corners)) for e in listed if "osm" in e]
    marks, *_ = landmarks.landmarks(listed, blocks, Flat())
    made = [{key: m[key] for key in ("id", "at", "turn", "top", "shape", "phases", "outline") if key in m} for m in marks]
    if os.environ.get("ATLAS_WRITE_GL_CASE"):
        SHAPES.write_text("[\n" + ",\n".join(json.dumps(m, separators=(",", ":")) for m in made) + "\n]\n")
    assert json.loads(SHAPES.read_text()) == json.loads(json.dumps(made))
