"""What Nineveh and Mosul have that other cities do not: a river that left the walls of one city for those of the other, a stream that
runs in every age, and a war of our own time, whose ruins are heaps until houses are built again."""

import numpy as np
import pytest
import shapely

from atlas.derivations import nineveh
from atlas.derivations.babylon.river import course
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import Outline
from atlas.derivations.nineveh import fabric, modern, river
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.NINEVEH):
        yield


def _globe(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def _geography() -> dict:
    """A river that ran along x = 0 until 300 and runs a kilometre further west since, and a stream from the north-east into both."""
    return {"river": {
        "old": {"until": 300, "leaves": _globe(-400, 4000), "joins": _globe(0, -4000), "points": [[*_globe(-1000, 4000), 150], [*_globe(0, 2500), 150], [*_globe(0, -4200), 150]]},
        "ponds_from": 1975,
        "streams": [{"name": "Upper", "from": "first", "to": "now", "width": 23, "osm": ["w1"], "until": _globe(200, 0)},
                    {"name": "Mouth", "from": "first", "to": 300, "width": 23, "points": [_globe(200, 0), _globe(0, 0)]},
                    {"name": "Lower", "from": 300, "to": "now", "width": 23, "points": [_globe(200, 0), _globe(-1000, 0)]}],
        "canals": [{"name": "Moat", "from": -695, "to": -450, "width": 40, "points": [_globe(3000, -1500), _globe(3000, 1500)]}]}}


def _waters():
    today = shapely.union_all([shapely.box(-1075, -4000, -925, 13000), shapely.box(-1075, -4100, 75, -3950), shapely.box(-75, -13000, 75, -3950)])
    line = shapely.LineString([_globe(6200, 3000)[::-1], _globe(200, 0)[::-1], _globe(-900, -550)[::-1]])
    features = [Feature("w1", {"waterway": "river"}, line)]
    now = [shape for shape, _, end in river.streams(features, _geography()) if end >= place.NOW]
    return river.waters(features, _geography(), today, shapely.union_all([today, *now]))


def test_the_tigris_leaves_the_walls_and_the_khosr_runs_in_every_age():
    waters = _waters()
    old, new = shapely.Point(0, 1000), shapely.Point(-1000, 1000)
    assert waters.before(-690).contains(old) and not waters.before(-690).contains(new)
    assert waters.before(400).contains(new) and not waters.before(400).contains(old)
    stream, lower = shapely.Point(3200, 1500), shapely.Point(-500, 0)
    assert all(shape.contains(stream) for _, shape in waters.ages) and waters.today.contains(stream)
    # The upper piece stops where the old river ran, and a new one takes its water on.
    assert not waters.before(-690).contains(lower) and waters.before(400).contains(lower)
    moat = shapely.Point(3000, 1000)
    assert waters.before(-600).contains(moat) and not waters.before(-800).contains(moat) and not waters.before(-300).contains(moat)


def test_a_sack_leaves_heaps_and_a_slow_end_does_not():
    lot = lambda k: shapely.box(k * 30, 0, k * 30 + 14, 14)  # noqa: E731
    burnt, war, slow = Building(lot(0), "mudbrick", 4, -680, -611, seed=7), Building(lot(1), "mudbrick", 6, 1800, 2017, seed=8), Building(lot(2), "mudbrick", 4, 200, 420, seed=9)
    again = Building(lot(1), "mudbrick", 6, 2021, place.NOW, seed=10)
    found = {(h.start, h.seed): h for h in fabric.heaps([burnt, war, slow, again])}
    assert set(found) == {(-611, 7), (2017, 8)}
    assert found[2017, 8].end <= 2021 and found[-611, 7].kind == "ruin" and not any(h.paved for h in found.values())
    # A ruin of 2017 that no new house took may still lie there.
    many = fabric.heaps([Building(lot(k), "mudbrick", 6, 1800, 2017, seed=k + 1) for k in range(80)])
    assert any(h.end == place.NOW for h in many) and any(h.end <= 2026 for h in many)


def test_bridges_are_broken_in_the_war():
    lines = [{"kind": "bridge", "name": "Old", "from": 1934, "to": place.NOW}, {"kind": "bridge", "name": "Moat", "from": -690, "to": -611}, {"kind": "wall", "name": "Old", "from": 0, "to": 1}]
    out = nineveh.broken(lines, {"names": ["Old"], "from": 2016, "to": 2018})
    assert [(b["from"], b["to"]) for b in out] == [(1934, 2016), (2018, place.NOW), (-690, -611), (0, 1)]


def test_a_share_of_the_old_town_is_built_again(monkeypatch):
    area = [_globe(-100, -100), _globe(-100, 100), _globe(100, 100), _globe(100, -100)]
    houses = [Building(shapely.box(x, y, x + 8, y + 8), "dusty", 6, 1900, place.NOW, seed=i + 1) for i, (x, y) in enumerate((x, y) for x in range(-90, 80, 12) for y in range(-90, 80, 12))]
    outside = Building(shapely.box(500, 0, 508, 8), "dusty", 6, 1900, place.NOW, seed=1)
    # A whole block that a program drew as one building, inside the old town and outside it.
    block, school = Building(shapely.box(-60, -60, 0, 0), "hall", 12, 1900, place.NOW, seed=1), Building(shapely.box(600, 0, 660, 60), "hall", 12, 1970, place.NOW, seed=1)
    every = [*houses, outside, block, school]
    monkeypatch.setattr(modern.baghdad, "buildings", lambda *_: every)
    rows = [Outline("w1", {"building": "yes"}, b.shape, b.shape.centroid) for b in every]
    modern.buildings(rows, None, {"later": [{"areas": [area]}], "destroyed": [{"area": area, "share": 0.6}]})
    assert (block.kind, block.height, school.kind, school.height) == ("dusty", modern.JOINED, "hall", 12)
    new = [b for b in houses if b.start >= modern.REBUILT[0]]
    assert 0.45 * len(houses) < len(new) < 0.75 * len(houses) and all(b.start < modern.REBUILT[1] for b in new)
    assert outside.start == 1900


def test_the_content_keeps_nineveh_dry_and_mosul_beside_the_new_river():
    geography, entries = place.content("geography"), place.content("landmarks")
    old = geography["river"]["old"]
    bed = course(old["points"])
    ancient = [e for e in entries if "at" in e and place.year(e["phases"][0][0]) < old["until"]]
    assert not [e["id"] for e in ancient if bed.contains(shapely.Point(place.spot(e["at"])))]
    # The walls close around the palaces and the arsenal, and not around Mosul.
    walls = [w for w in geography["walls"] if w["from"] == -697] or [w for w in geography["walls"] if place.year(w["from"]) in range(-705, -690)]
    ring = shapely.MultiPoint(np.concatenate([[place.spot(p[:2]) for p in w["points"]] for w in walls])).convex_hull
    inside = {e["id"] for e in entries if "at" in e and ring.contains(shapely.Point(place.spot(e["at"])))}
    assert {"southwest-palace", "north-palace", "arsenal", "ishtar-temple"} <= inside and not {"hadba", "museum", "umayyad-mosque"} & inside
