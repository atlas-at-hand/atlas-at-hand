"""What Athens has that no other city has: its rock, the straight blocks of Piraeus, and houses from two maps."""

import numpy as np
import pytest
import shapely

from atlas.derivations.athens import fabric, gaps, modern, rock
from atlas.derivations.city import ground, place, quarters, today
from atlas.importers import overture


@pytest.fixture(autouse=True)
def athens():
    with place.visit(place.ATHENS):
        yield


@pytest.fixture
def geography():
    return place.content("geography")


def plain(z=80.0):
    return ground.Ground(np.full((ground.CELLS, ground.CELLS), z), np.full((ground.INNER_CELLS, ground.INNER_CELLS), z))


def at(heights, lat, lon):
    return float(heights.at(*place.spot([lat, lon]))[0])


def test_the_rock_has_a_level_top_and_steep_sides(geography):
    heights = rock.raised(plain(), geography)
    assert at(heights, 37.97150, 23.72662) == pytest.approx(155, abs=1.5)
    assert at(heights, 37.97175, 23.72517) == pytest.approx(144, abs=2.5)
    edge = rock.edge(geography)
    ring = np.array(edge.buffer(16).exterior.segmentize(10).coords)
    assert heights.at(ring[:, 0], ring[:, 1]).max() < 95
    assert at(heights, 37.9750, 23.7230) == pytest.approx(80)


def test_a_floor_on_the_rock_stays_level(geography):
    floor = shapely.box(30, -15, 80, 15)
    on_top, beside = rock.parted([(floor, 154.0), (shapely.box(500, 0, 520, 20), 70.0)], geography)
    assert len(on_top) == len(beside) == 1
    below = ground.levelled(plain(), beside)
    heights = rock.raised(below, geography, ground.levelled(rock.raised(below, geography), on_top, margin=12))
    assert heights.at([35, 55, 75], [0, 10, -10]) == pytest.approx([154] * 3, abs=0.05)
    assert float(heights.at(510, 10)[0]) == pytest.approx(70, abs=0.05)


def test_piraeus_has_straight_streets_between_blocks_of_one_size(geography):
    area = shapely.box(-400, -400, 400, 400)
    streets = fabric.blocks(geography["grid"], area)
    blocks = [b for b in shapely.get_parts(area.difference(streets)) if b.distance(area.exterior) > 1]
    wide, long = (side - geography["grid"]["width"] for side in geography["grid"]["block"])
    assert len(blocks) > 60 and [b.area for b in blocks] == pytest.approx([wide * long] * len(blocks), rel=0.01)


def test_no_quarter_of_the_classical_city_is_left_out(geography):
    found = fabric.ancient(geography, shapely.Polygon(), shapely.Polygon())
    standing = shapely.STRtree([b.shape for b in found if b.start <= -399 < b.end])
    assert len(standing) > 5000
    for quarter in quarters.quarters(geography["ancient"]):
        share = np.interp(-399, quarter.years, quarter.shares)
        if share < 0.5:
            continue
        west, south, east, north = quarter.area.bounds
        spots = [p for x in np.arange(west, east, 60) for y in np.arange(south, north, 60) if quarter.area.buffer(-60).contains(p := shapely.Point(x, y))]
        bare = sum(not len(standing.query(p.buffer(60), predicate="intersects")) for p in spots)
        assert len(spots) > 5 and bare <= len(spots) * 0.02, quarter.name


def test_overture_fills_the_gaps_and_repeats_nothing(monkeypatch, tmp_path):
    def globe(x, y, wide, deep):
        box = shapely.box(x, y, x + wide, y + deep)
        return shapely.transform(box, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))

    def house(name, shape, dataset="Microsoft ML Buildings", underground=False):
        return overture.House(name, shape, None, None, "", underground, dataset, "")

    known = shapely.box(0, 0, 12, 12)
    crowd = [today.Outline(f"w{i}.0", {"building": "yes"}, s := shapely.box(500 + i * 12, 60, 510 + i * 12, 70), s.centroid) for i in range(20)]
    rows = [today.Outline("w0.0", {"building": "yes"}, known, known.centroid), *crowd]
    houses = [house("same", globe(1, 1, 12, 12)), house("theirs", globe(40, 0, 12, 12), "OpenStreetMap"), house("new", globe(80, 0, 12, 12)), house("cellar", globe(120, 0, 12, 12), underground=True),
              house("shed", globe(160, 0, 5, 5)), house("hall", globe(-900, 0, 60, 20)), house("row", globe(580, 0, 100, 14)), house("ruin", globe(-300, 0, 12, 12))]
    monkeypatch.setattr(gaps.overture, "read", lambda path: iter(houses))
    monkeypatch.setattr(gaps.city, "lock", lambda name: type("Lock", (), {"get": lambda self, file: type("File", (), {"sha256": "0" * 64})()})())
    found = gaps.missing(rows, tmp_path, shapely.box(-310, -10, -280, 20))
    names = [r.name.split(".")[0] for r in found]
    assert names.count("new") == names.count("hall") == 1 and names.count("row") > 2
    assert set(names) == {"new", "hall", "row"}


def test_flats_are_higher_in_the_middle_and_low_where_a_tag_says_so():
    rng = np.random.default_rng(1)
    inner, outer = (np.mean([modern.looks({"building": "apartments"}, 300, 1970, middle=m, rng=rng)[1] for _ in range(200)]) for m in (1, 0))
    assert inner > outer + 8
    assert modern.looks({"building": "yes", "building:levels": "2"}, 300, 1970, middle=1, rng=rng)[1] == pytest.approx(7.3)
