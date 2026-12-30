import gzip
import json

import numpy as np
import pytest
import shapely
from pydantic import ValidationError

from atlas.derivations import modern_roads as modern
from atlas.derivations.modern_roads import HIGHWAY, KNOWN, PRIMARY, SECONDARY, STILL, Dated, Region
from atlas.derivations.road_use import along, joined
from atlas.importers.ohm_roads import read_roads, year

HERE = Region(name="Here", countries=(1,), roads=(1800, 1900), motorways=(1950, 2000), note="", sources=())


def road(west, east, lat=50.0, points=50):
    return np.column_stack([np.linspace(west, east, points), np.full(points, lat)])


def test_a_long_road_is_cut_into_stretches_that_meet():
    line = road(10, 11)
    parts = list(modern.cut(line))
    assert len(parts) == 4  # 71 km
    assert all((a[-1] == b[0]).all() for a, b in zip(parts, parts[1:]))
    assert (parts[0][0] == line[0]).all() and (parts[-1][-1] == line[-1]).all()


def test_a_road_that_ends_beside_another_makes_a_crossing_there():
    # The second ends 50 metres north of the first, which has no point there, the third 500 metres north of it.
    lines = shapely.linestrings([[(10, 50), (11, 50)], [(10.5, 50.00045), (10.5, 50.3)], [(10.8, 50.0045), (10.8, 50.3)]])
    points, owner = shapely.get_coordinates(lines, return_index=True)
    points, owner, crossing = modern.with_junctions(lines, points, owner, np.zeros(6, bool))
    assert owner.tolist() == [0, 0, 0, 1, 1, 2, 2]
    assert points[crossing].tolist() == [[10.5, 50]]


def test_all_lengths_at_once_are_those_of_each_line():
    lines = [road(10, 11), road(-170, -169.5, 60, 2), road(5, 5.1, 0)]
    assert modern.whole_lengths(lines) == pytest.approx([modern.lengths(line)[-1] for line in lines])


def test_every_country_has_one_region_and_primary_roads_come_first():
    found = modern.regions()
    assert found[250].name == "France"
    assert HERE.span(PRIMARY) == (1800, 1870) and HERE.span(SECONDARY) == (1830, 1900)
    assert HERE.span(HIGHWAY) == (1950, 2000)
    # A country without motorways has only large main roads.
    assert HERE.model_copy(update={"motorways": None}).span(HIGHWAY) == (1800, 1900)


def test_years_that_run_backward_or_past_the_source_are_refused():
    for roads in ((1900, 1800), (1900, 2020)):
        with pytest.raises(ValidationError):
            Region(name="Here", countries=(1,), roads=roads, motorways=None, note="", sources=())


def test_a_stretch_takes_the_year_of_a_dated_road_along_most_of_it():
    lines = [road(10, 10.2), road(10, 10.2, 51), road(10, 10.2, 52)]
    looks = along(*joined(lines), modern.STEP)
    # The first is followed all along, 100 metres away, the second for a quarter of its way and the third not at all.
    dated = [road(10, 10.2, 50.001), road(10, 10.05, 51)]
    assert modern.followed_years(looks, 3, dated, np.array([1931, 1950]), modern.REACH).tolist() == [1931, 0, 0]
    assert modern.followed_years(looks, 3, [], np.array([]), modern.REACH).tolist() == [0, 0, 0]


def test_densely_settled_land_gets_its_roads_first():
    places = np.array([[10.0, 50.0], [20.0, 50.0], [10.0, 50.0]])
    land = np.zeros((2160, 4320))
    land[:, 2280:2290] = 5  # 10 to 10.8 degrees east
    years, low, high = modern.estimate(np.array([PRIMARY, PRIMARY, HIGHWAY]), np.array([1, 1, 1]), places, np.ones(3), {1: HERE},
                                       {y: land for y in (1800, 1840, 1870, 1950, 1980, 2000)})
    assert years[0] < years[1]
    assert low.tolist() == [1800, 1800, 1950] and high.tolist() == [1870, 1870, 2000]


def test_land_counts_as_settled_once_its_farms_have_begun(monkeypatch):
    # Fields that grow from 1860 on at 100 degrees west, and that were always there at 10 east.
    def fields(files, year):
        land = np.zeros((2160, 4320))
        land[:, :2160] = max(0, year - 1850)
        land[:, 2160:] = 40
        return land
    monkeypatch.setattr(modern, "settled", fields)
    assert modern.settled_since({}, np.array([[-100.0, 40.0], [10.0, 50.0]])).tolist() == [1860, 1700]


def test_known_dates_pull_only_near_roads_of_their_own_group():
    places = np.array([[10.0, 50.0], [10.1, 50.0], [40.0, 50.0], [10.1, 50.0]])
    known = np.array([True, False, False, False])
    out = modern.pulled(np.full(4, 1900.0), places, known, np.array([1840, 0, 0, 0]), np.array([0, 0, 0, 1]))
    assert 1850 < out[1] < 1880
    assert out[2:].tolist() == [1900, 1900]


def test_a_dated_road_is_one_witness_however_many_stretches_it_has():
    # Ten stretches of a road of 1800 on one side, and one of a road of 1950 on the other, equally far away.
    places = np.array([[10 + i / 1000, 50.2] for i in range(10)] + [[10.0, 49.8], [10.0, 50.0]])
    years = np.array([1800] * 10 + [1950, 0])
    out = modern.pulled(np.full(12, 1875.0), places, years > 0, years, np.zeros(12, int))
    assert abs(out[-1] - 1875) < 2


def test_newly_dated_roads_do_not_empty_an_old_town():
    places = np.column_stack([np.linspace(135.4, 135.6, 30), np.full(30, 34.7)])
    years = np.where(np.arange(30) % 3 == 0, 1965, 0)
    out = modern.pulled(np.full(30, 1880.0), places, years > 0, years, np.zeros(30, int))
    assert np.all((out > 1900) & (out <= 1880 + modern.LATE))


def test_a_loose_piece_is_joined_to_the_next_road_but_not_across_water():
    kilometre = 1 / 111.195
    long = np.array([[0.0, 0.0], [2.0, 0.0]])
    # A side road that ends 2 km short of the long one, one that ends 5 km short, and a road joined to the first piece.
    near, far = np.array([[1.0, 2 * kilometre], [1.0, 0.1]]), np.array([[0.5, 5 * kilometre], [0.5, 0.1]])
    behind = np.array([[1.01, 0.1], [1.01, 0.2]])
    found = modern.Stretches([long, near, far, behind], np.full(4, 3, np.int8), np.array([484, 170, 170, 170], np.int16), np.zeros(4, bool))
    [(country, first), (_, second)] = sorted(modern.links(found, lambda at: np.ones(len(at), bool)), key=lambda link: link[1][:, 1].min())
    assert country == 170 and np.allclose(first, [[1.0, 2 * kilometre], [1.0, 0.0]], atol=1e-4)
    assert np.allclose(second[:, 1], 0.1)
    assert modern.links(found, lambda at: np.zeros(len(at), bool)) == []


def test_files_hold_the_roads_of_each_box_with_how_their_year_is_known(tmp_path):
    found = Dated([road(1, 1.2), road(1.2, 1.4), road(1, 1.4, 51), road(8, 8.4), road(9, 9.008), road(6, 6.4, 52)],
                  np.array([PRIMARY, PRIMARY, SECONDARY, HIGHWAY, HIGHWAY, SECONDARY]), np.arange(6) == 5,
                  np.array([1850, 1850, 1870, 1960, 1970, 1880]), np.array([KNOWN, KNOWN, 0, 0, 0, 0]), np.full(6, STILL))
    assert modern.write(modern.rows(found), tmp_path / "modern") == (5, 1850, STILL)
    index = json.loads((tmp_path / "modern" / "index.json").read_text())
    assert index["dense"] and [entry["path"] for entry in index["boxes"]] == ["modern/near/0_50.json", "modern/near/5_50.json"]
    near = json.loads((tmp_path / "modern" / "near" / "0_50.json").read_text())
    # Neighbours with one year are one road again, and the larger road comes last, on top.
    assert [(row[:3], row[4:]) for row in near] == [([1, 1870, STILL], [0, SECONDARY]), ([2, 1850, STILL], [KNOWN, PRIMARY])]
    # From afar, very short roads are left out, and secondary ones unless they lead from town to town.
    far = json.loads((tmp_path / "modern" / "far.json").read_text())
    assert [[row[0] for row in box] for box in far] == [[2], [2, 0]]


def test_dated_roads_need_a_year_a_line_and_an_open_licence(tmp_path):
    line = [{"lon": 1.0, "lat": 2.0}, {"lon": 1.1, "lat": 2.0}]
    ways = [{"tags": {"highway": "trunk", "start_date": "1926-11-11", "ref": "US 1"}, "geometry": line},
            {"tags": {"highway": "trunk", "start_date": "soon"}, "geometry": line},
            {"tags": {"highway": "trunk", "start_date": "1950"}, "geometry": line[:1]},
            {"tags": {"highway": "trunk", "start_date": "1950", "license": "CC-BY-NC-4.0"}, "geometry": line}]
    path = tmp_path / "trunk.json.gz"
    with gzip.open(path, "wt") as file:
        json.dump({"elements": ways}, file)
    (only,) = read_roads(path)
    assert (only.start, only.end, only.name) == (1926, None, "US 1")
    assert [year(text) for text in ("-0312", "0090", None, "19260")] == [-312, 90, None, None]


def test_a_highway_on_an_older_road_was_a_main_road_first():
    here, mixed = HERE, HERE.model_copy(update={"mixed": True})
    kind, motorway = np.array([HIGHWAY, HIGHWAY, HIGHWAY, SECONDARY]), np.array([False, True, False, False])
    places = np.array([[10.0, 50.0], [10.1, 50.0], [20.0, 50.0], [10.0, 50.0]])
    kinds, years, how, last, again = modern.as_built(kind, motorway, np.array([1, 1, 2, 1]), np.array([1800, 1966, 1810, 1900]), np.array([modern.REPLACED, KNOWN, 0, 0]),
                                                     places, {1: here, 2: mixed})
    assert kinds.tolist() == [PRIMARY, HIGHWAY, PRIMARY, SECONDARY, HIGHWAY]
    assert years.tolist() == [1800, 1966, 1810, 1900, 1966] and last.tolist() == [1965, STILL, STILL, STILL, STILL]
    assert again.tolist() == [0] and how[-1] == modern.ESTIMATED


def test_no_road_lies_on_the_bed_of_a_lake():
    found = Dated([road(1, 1.2)] * 3, np.array([PRIMARY] * 3), np.zeros(3, bool), np.array([1880, 1850, 1870]), np.array([0, KNOWN, 0]), np.array([STILL, STILL, 1920]))

    class Drained:
        since = staticmethod(lambda lines: np.full(len(lines), 1942))

    dry = modern.on_dry_ground(found, Drained())
    assert dry.year.tolist() == [1942, 1850] and dry.how.tolist() == [0, KNOWN]


def test_lines_are_whole_after_joining():
    found = Dated([road(1, 1.2), road(1.2, 1.4)], np.array([PRIMARY] * 2), np.zeros(2, bool), np.array([1850] * 2), np.array([0, 0]), np.full(2, STILL))
    ((only,),) = modern.rows(found).values()
    assert shapely.length(only[5]) == pytest.approx(0.4)
