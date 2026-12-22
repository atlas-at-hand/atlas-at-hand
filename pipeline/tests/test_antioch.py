"""What Antioch has that other cities do not: an island whose river arm silts up, a grid and a later town on the same ground, and a city that an earthquake
takes down in our own time."""

import numpy as np
import pytest
import shapely

from atlas.derivations.antioch import fabric, modern, river
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.ANTIOCH):
        yield


def _waters():
    return river.waters(place.content("geography"), [], shapely.Polygon())


def test_the_eastern_arm_silts_up_and_the_lake_is_drained():
    waters = _waters()
    arm, lake = shapely.Point(1790, 2560), shapely.Point(11000, 12000)
    assert [waters.before(year).contains(arm) for year in (-300, 540, 700, 1100)] == [True, True, True, False]
    assert waters.before(-300).intersection(arm.buffer(60)).area > 1.4 * waters.before(700).intersection(arm.buffer(60)).area
    assert waters.before(1950).contains(lake) and not waters.today.contains(lake)


def test_the_walls_of_the_island_stand_on_land_and_its_bridges_reach_over_the_arm():
    geography = place.content("geography")
    water = _waters().before(300)
    wall = next(place.line(w["points"]) for w in geography["walls"] if w["name"] == "Wall of the island")
    assert wall.intersection(water).length < 0.02 * wall.length
    for bridge in geography["bridges"]:
        if "island" in bridge["name"] and bridge["name"] != "Western bridge of the island":
            x, y = place.spot(bridge["at"])
            a = np.radians(bridge["bearing"])
            half = bridge["length"] / 2
            ends = [shapely.Point(x + s * half * np.sin(a), y + s * half * np.cos(a)) for s in (-1, 1)]
            assert water.contains(shapely.Point(x, y)), bridge["name"]
            assert not any(water.contains(end) for end in ends), bridge["name"]


def test_justinians_wall_leaves_out_the_island_and_the_quarter_beside_it():
    geography = place.content("geography")
    points = [p for w in geography["walls"] if w["name"].startswith("Wall of Justinian") for p in w["points"]]
    ring = shapely.MultiPoint([place.spot(p) for p in points]).convex_hull
    towns = {t["name"]: place.area(t["area"]) for t in geography["towns"]}
    assert not ring.contains(towns["Island"].centroid) and ring.contains(towns["Epiphaneia"].centroid)


def test_houses_leave_heaps_after_an_earthquake_until_the_next_house():
    lot = shapely.box(0, 0, 14, 14)
    fell = Building(lot, "domus", 6, 30, 116, seed=7)
    rebuilt = Building(lot, "domus", 6, 119, 400, seed=8)
    spared = Building(shapely.box(50, 0, 64, 14), "domus", 6, 30, 180, seed=9)
    heaps = fabric.heaps([fell, rebuilt, spared])
    assert [h.start for h in heaps] == [116] and 116 < heaps[0].end <= 119


def test_the_quake_takes_its_share_of_each_quarter():
    square = [place.to_globe(x, y) for x, y in ((0, 0), (1000, 0), (1000, 1000), (0, 1000))]
    geography = {"quake": [{"name": "Old town", "gone": 0.8, "area": [[lat, lon] for lon, lat in square]}], "elsewhere_gone": 0.2}
    row = lambda x0: [Building(shapely.box(x0 + 20 * (i % 40), 20 * (i // 40), x0 + 20 * (i % 40) + 12, 20 * (i // 40) + 12), "flats", 8, 1980, place.NOW, seed=i + 1) for i in range(1600)]  # noqa: E731
    inside, outside = row(50), row(3000)
    new = Building(shapely.box(5, 5, 17, 17), "flats", 8, 2025, place.NOW, seed=1)
    houses, fallen = modern.after_the_quake([*inside, *outside, new], geography)
    gone = lambda part: np.mean([h.end < place.NOW for h in part])  # noqa: E731
    assert len(houses) == 3201 and houses[-1].end == place.NOW
    assert gone(houses[:1600]) == pytest.approx(0.8 * 0.9, abs=0.05) and gone(houses[1600:3200]) == pytest.approx(0.2 * 0.9, abs=0.05)
    assert all(h.start == 2023 and h.height < 4 for h in fallen)
    assert {h.end for h in houses[:3200] if h.end < place.NOW} <= {2023, 2024, 2025}


def test_the_dwellings_of_a_container_town_stand_in_rows_inside_it():
    camp = shapely.box(0, 0, 120, 80)
    rows = modern._rows(camp, (7.0, 3.0), (4.0, 5.0), None, lambda shape, rng: Building(shape, "whitewashed", 2.7, 2023, place.NOW, seed=3))
    assert len(rows) > 60
    assert all(camp.contains(b.shape) and b.shape.area == pytest.approx(21) for b in rows)
    assert not shapely.STRtree([b.shape for b in rows]).query([b.shape.buffer(1) for b in rows], predicate="overlaps").size


def test_buildings_that_fell_in_2023_are_ruins_and_the_cave_church_is_whole():
    entries = {e["id"]: e for e in place.content("landmarks")}
    for name in ("ulu-cami", "orthodox-church", "assembly", "ronesans"):
        assert [p[2] for p in entries[name]["phases"] if p[0] == 2023] == ["ruin"], name
    assert entries["st-peter-cave"]["phases"][-1][1:] == ["now", "whole"]


def test_every_name_on_the_ground_is_of_a_kind_that_the_map_knows():
    # AREAS in web/src/city/names.ts. With another kind the page stops.
    assert {q["kind"] for q in place.content("geography")["quarters"]} <= {"hill", "quarter", "water"}
