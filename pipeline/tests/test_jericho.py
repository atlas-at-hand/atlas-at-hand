"""What Jericho has that other cities do not: ground far below the sea, a mound that grows by ages with houses on each, and an oasis whose size follows
the years."""

import re

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.jericho import fabric, oasis, relief, seated, waters
from atlas.paths import REPO

TELL = (-370.0, 1000.0)


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.JERICHO):
        yield


@pytest.fixture(name="geography")
def _geography() -> dict:
    return place.content("geography")


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return np.broadcast_to(height(x, y), x.shape).astype(float)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 1024))


def _high(at: ground.Ground, x: float, y: float) -> float:
    return float(at.at(np.array([x]), np.array([y]))[0])


def test_the_mound_grows_from_the_plain_and_never_leaves_its_outline(geography):
    ages = relief.Ages(_ground(lambda x, y: np.full_like(x, -230.0)), geography)
    heights = [_high(ages.of(year), *TELL) for year in (-9999, -7999, -6499, -2599, -1649, 1900)]
    assert -230 < heights[0] < -227
    # Rain has worn it down since the last town.
    assert heights[:-1] == sorted(heights[:-1]) and heights[-1] < heights[-2]
    assert 12 < heights[-1] + 230 < 19
    assert all(_high(age, -200, 700) == pytest.approx(-230, abs=0.01) for *_, age in ages.spans())


def test_the_diggers_trench_is_in_todays_ground_only(geography):
    ages = relief.Ages(_ground(lambda x, y: np.full_like(x, -230.0)), geography)
    tower = place.spot(next(e for e in place.content("landmarks") if e["id"] == "tower")["at"])
    assert _high(ages.of(1900), *tower) - _high(ages.now, *tower) > 5


def test_every_age_is_stored_as_a_piece_of_the_finer_ground(geography, tmp_path):
    ages = relief.Ages(_ground(lambda x, y: np.full_like(x, -230.0)), geography)
    (tmp_path / "jericho").mkdir()
    pieces = ages.write(tmp_path / "jericho")
    assert [p["until"] for p in pieces] == ages.years
    assert all((tmp_path / p["patch"]["path"]).exists() and min(p["patch"]["at"]) >= 0 for p in pieces)


def test_a_house_on_the_mound_ends_when_the_ground_rises_over_it(geography):
    ages = relief.Ages(_ground(lambda x, y: np.full_like(x, -230.0)), geography)
    on, off = (Building(shapely.box(x, y, x + 6, y + 6), "mudbrick", 3, -2000, -1700, seed=1) for x, y in (TELL, (500, 0)))
    until = min(y for y in ages.years if y > -2000)
    kept = {b.ground is not None: b for b in fabric.on_ages([on, off], ages)}
    assert kept[True].end == until and kept[False].end == -1700


def test_what_stands_on_the_mound_stands_on_the_ground_of_its_age(geography):
    ages = relief.Ages(_ground(lambda x, y: np.full_like(x, -230.0)), geography)
    entries = {e["id"]: e for e in place.content("landmarks")}
    marks, _ = seated(ages, [entries["tower"], entries["palace-mb"]], [])
    low, high = (next(m for m in marks if m["id"] == name)["at"][2] for name in ("tower", "palace-mb"))
    assert low < -226 and high > low + 4


def test_the_map_dries_the_ground_that_the_springs_did_not_water(geography):
    """The web's `withered` repeats the shares of the oasis."""
    text = (REPO / "web/src/city/grounds/jericho.ts").read_text()
    listed = re.search(r"withered: between\(\[(.*?)\], year\)", text)
    withered = [(int(year), float(share)) for year, share in re.findall(r"\[(-?\d+), ([\d.]+)\]", listed[1])]
    levels = [(2026 if y == "now" else place.year(y), round(1 - share, 2)) for y, share in geography["oasis"]["levels"]]
    assert withered == levels


def test_water_reaches_what_lies_below_a_spring_and_not_the_hill_beside_it(geography):
    near = oasis.nearness(geography, _ground(lambda x, y: np.where(np.hypot(x + 900, y - 900) < 400, -100.0, -230.0 - x / 100)))
    below, far, hill = (float(oasis.at(near, np.array([x]), np.array([y]))[0]) for x, y in ((0, 900), (3500, 900), (-900, 900)))
    assert below > far > 0.1 and hill < 0.05


def test_a_tree_stands_only_while_its_ground_is_watered(geography):
    watered = oasis.shares(geography)
    assert oasis.spans(watered, 0.0) == []
    near, far = oasis.spans(watered, 0.95), oasis.spans(watered, 0.3)
    assert len(near) >= len(far) and near[-1][1] == place.NOW
    assert any(start < -20 < end for start, end in far)


def test_the_dead_sea_has_fallen(geography):
    lake = waters.waters(geography, [], [], _ground(lambda x, y: -380 - np.clip(-9500 - y, 0, None) / 40))
    areas = [lake.before(year).area for year in (1900, 1950, 1975, 1995)]
    assert areas == sorted(areas, reverse=True) and areas[0] > areas[-1] > 0


def test_the_towns_on_the_mound_lie_inside_the_first_walls(geography):
    """No house of the town of the tower stands outside the wall that Kenyon found."""
    wall = next(w for w in geography["walls"] if w["name"] == "Neolithic wall")
    town = next(t for t in geography["towns"] if t["name"] == "The town of the tower")
    ring, houses = place.area(wall["points"]).buffer(12), place.area(town["area"])
    assert ring.intersection(houses).area > 0.93 * houses.area
    assert 2e4 < houses.area < 5e4


def test_palaces_stand_inside_the_walls_of_their_time(geography):
    entries = {e["id"]: e for e in place.content("landmarks")}
    for palace, wall in (("palace-g", "Inner wall of the Early Bronze Age"), ("palace-mb", "Wall on the crest of the rampart")):
        ring = place.area(next(w for w in geography["walls"] if w["name"] == wall)["points"])
        entry = entries[palace]
        assert ring.contains(landmarks.footprint(entry["shape"], "whole", *place.spot(entry["at"]), entry["turn"], None).buffer(-1.5)), palace
