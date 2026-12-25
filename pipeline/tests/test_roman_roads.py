import json
import struct
import zipfile
from dataclasses import replace

import numpy as np
import pytest

from atlas.catalogue import Catalogue
from atlas.derivations.road_network import spreading
from atlas.derivations.road_use import STILL, Region, Use, along, chance, drift, end, followed, joined, moved, regions, taken_over, with_neighbours
from atlas.derivations.roman_roads import FAR, LAST_YEAR, NEAR, Road, begun, conquests, dated, middle, packed, write
from atlas.importers.grip import read_roads
from atlas.importers.itinere import Segment, read_segments
from atlas.paths import SOURCES_DIR
from atlas.sources import load_source

ROAD = Segment(1, "Roma-Capua", "Main Road", "Certain", None, None, None, None, ((12.5, 41.9), (13.0, 41.5), (14.2, 41.1)))


def feature(id, type="Main Road", line=((12.5, 41.9), (14.2, 41.1)), **values):
    blank = dict.fromkeys(("name", "lowerDate", "upperDate", "itinerary", "bibliography"))
    return {"id": id, "geometry": {"type": "LineString", "coordinates": line},
            "properties": {**blank, "type": type, "segmentCertainty": "Certain", **values}}


def test_reads_roads_and_leaves_out_lanes_and_rivers(tmp_path):
    path = tmp_path / "roads.ndjson"
    path.write_text("\n".join(map(json.dumps, [
        feature(1, name="Roma-Capua ", lowerDate=-312, upperDate=0, itinerary="Via  Appia"),
        feature(2, "Sea Lane"), feature(3, "River"), feature(4, "Secondary Road", lowerDate=0, upperDate=300),
    ])) + "\n")
    first, second = read_segments(path)
    assert (first.name, first.start, first.end, first.itinerary) == ("Roma-Capua", -312, None, "Via Appia")
    # The source writes 0 for a date that nobody knows.
    assert (second.id, second.start, second.end) == (4, None, 300)


def test_a_kind_of_road_that_is_new_stops_the_import(tmp_path):
    path = tmp_path / "roads.ndjson"
    path.write_text(json.dumps(feature(1, "Canal")))
    with pytest.raises(ValueError, match="Canal"):
        list(read_segments(path))


def test_conquests_are_the_first_years_the_map_shows_the_ground_as_romes():
    # Area 0 is Rome's throughout, 1 from 264 BCE, 2 never, 3 only within one year, 4 twice and 5 too late.
    files = [{"base": [7, 1, 1, 1, 1, 1], "entries": [{"owners": [1, 7, 4, 7]}, {"owners": [4, 1]}, {"owners": [3, 7, 4, 8]}]},
             {"base": [], "entries": [{"owners": [3, 1]}, {"owners": [1, 2]}, {"owners": [4, 2, 5, 7]}]}]
    years = [-263, -200, 100, 100, 410, LAST_YEAR + 5]
    assert conquests({7, 8}, years, files) == {0: -263, 1: -263, 4: -263}


REGION = Region(name="Here", countries=(380,), given_up=(500, 900), replaced=(1750, 1900), note="", sources=())
LOST, KEPT = Use(0.25, 2, 0, 380), Use(0.5, 2.5, 0, 380)


def test_years_come_from_the_source_before_the_estimates():
    def years(built=-263, found=LOST, **changes):
        road = dated(replace(ROAD, **changes), built, found, REGION)
        return road.first, road.last, road.replaced
    first, last, replaced = years()
    assert first == -263 and abs(last - 700) <= 12 and replaced == 0
    # People still go along a road that one of today follows.
    first, last, replaced = years(found=KEPT)
    assert (first, last) == (-263, STILL) and abs(replaced - 1825) <= 12
    # 312 BCE is the astronomical year -311.
    assert years(start=-312)[0] == -311
    assert years(start=98, end=300, found=KEPT) == (98, 300, 0)
    # Gone before Rome came, and built when others of its kind were already given up.
    assert years(end=-300) == (-299, -299, 0)
    assert years(start=700)[0] == 700 and abs(years(start=700)[1] - 800) <= 12
    assert years(start=1200)[0] == 1200 and 1200 <= years(start=1200)[1] <= 1212
    with pytest.raises(ValueError, match="before it starts"):
        years(start=300, end=200)


def test_less_of_a_road_followed_means_an_earlier_end():
    ends = [end(Use(share, 2, 0, 380), REGION, 0) for share in (0, 0.1, 0.3, 0.49)]
    assert ends == sorted(ends) and (ends[0], ends[-1]) == (500, 892)
    # A highway took over before a small road did, and the way was used on.
    assert [taken_over(Use(1, kind, 0, 380), REGION, 0) for kind in (1, 4)] == [1750, 1900]
    assert end(Use(1, 1, 0, 380), REGION, 0) == STILL and taken_over(Use(0.2, 1, 0, 380), REGION, 0) == 0
    # A road that was in use between 1350 and 1650 was not given up before.
    assert end(Use(0, 0, 0.6, 380), REGION, 0) == 1650


def test_estimates_of_neighbours_change_together():
    places = np.array([[12.5, 41.9], [12.51, 41.9], [18.0, 44.0]])
    assert abs(drift(places[:1])[0] - drift(places[1:2])[0]) < 0.1 and np.abs(drift(places)).max() <= 1
    assert ((chance(places) >= 0) & (chance(places) < 1)).all() and chance(places).tolist() == chance(places).tolist()


def test_roads_are_built_onwards_from_those_that_are_there():
    # Four roads of 100 km in a row, and one that nothing reaches.
    joints, places = np.array([[0, 1], [1, 2], [2, 3], [3, 4], [5, 6]]), np.array([[i, 0.0] for i in range(5)] + [[50, 0], [51, 0]], float)
    opens, known = np.array([-300.0, -300, -300, 0, -300]), np.array([False, False, True, False, False])
    opens[2] = -290
    year = spreading(joints, places, np.full(5, 100.0), opens, known, np.full(5, 10.0), 0)
    assert year[0] == -300 and year[1] == -290 and year[2] == -290 and year[3] == 0 and np.isinf(year[4])


def test_a_conquered_land_does_not_get_all_its_roads_in_one_year():
    chain = [replace(ROAD, id=i, line=((12.5 + i / 2, 41.9), (13.0 + i / 2, 41.9))) for i in range(40)]
    years = begun(chain, [-200] * 40)
    assert years.min() == -200 and (years >= -200).all() and len(set(years.tolist())) > 10
    assert begun([replace(ROAD, start=-312), ROAD], [None, None])[0] == -311


def test_the_file_of_regions_gives_each_country_one():
    found = regions()
    assert found[826].name == "Britain" and found[380].name == "Italy"


def road(*line, step=100.0):
    return along(*joined([line]), step)


def test_a_road_is_followed_by_one_that_runs_the_same_way_nearby():
    # About 11 km to the north, at 45 degrees north. A thousandth of a degree is 111 metres north and 79 east.
    roman = road((10, 45), (10, 45.1), step=200)
    beside, way_off, across = (road(*line) for line in (
        ((10.002, 45), (10.002, 45.1)), ((10.01, 45), (10.01, 45.1)), ((9.9, 45.05), (10.1, 45.05))))
    kind = lambda later: np.full(len(later.at), 3, np.int8)  # noqa: E731
    share = lambda later: (followed([roman], later, kind(later), 400)[0] == 3).mean()  # noqa: E731
    assert (share(beside), share(way_off), share(across)) == (1, 0, 0)
    # A road is the same whichever way it is drawn.
    assert share(road((10.002, 45.1), (10.002, 45))) == 1
    aside = moved(roman)
    assert (followed([aside], beside, kind(beside), 400)[0] == 0).all()
    assert np.abs(aside.at[:, 0] - 10) * 78.7 == pytest.approx(3, abs=0.4)


def test_a_road_leans_towards_those_it_meets():
    chain = [replace(ROAD, id=i, line=((10 + i, 40), (11 + i, 40))) for i in range(3)]
    alone = replace(ROAD, id=9, line=((30, 40), (31, 40)))
    values = with_neighbours([*chain, alone], np.ones(4), np.array([1.0, 0.3, 1.0, 0.3]))
    # The gap between two roads that are followed closes, and a road on its own keeps its answer.
    assert values[0] == values[2] < 1 and 0.5 < values[1] < values[0] and values[3] == 0.3


def shapefile(path, lines):
    """A zip with a shapefile of lines: their parts, type and country."""
    shapes, index, at = b"", b"", 50
    for number, (parts, _, _) in enumerate(lines):
        points = [p for part in parts for p in part]
        starts = np.cumsum([0, *map(len, parts)])[:-1]
        body = struct.pack("<i4d2i", 3, 0, 0, 0, 0, len(parts), len(points)) + starts.astype("<i4").tobytes() + np.array(points, "<f8").tobytes()
        shapes += struct.pack(">2i", number + 1, len(body) // 2) + body
        index += struct.pack(">2i", at, len(body) // 2)
        at += 4 + len(body) // 2
    head = struct.pack("<32xi64x", 3)
    fields = b"".join(struct.pack("<11sc4xB15x", name, b"N", 6) for name in (b"GP_RTP", b"OTHER", b"GP_RCY"))
    rows = b"".join(b" %6d%6d%6d" % (kind, 7, country) for _, kind, country in lines)
    table = struct.pack("<B3xIHH20x", 3, len(lines), 32 + len(fields) + 1, 19) + fields + b"\r" + rows
    with zipfile.ZipFile(path, "w") as zipped:
        for name, data in (("a.shp", head + shapes), ("a.shx", head + index), ("a.dbf", table)):
            zipped.writestr(name, data)


def test_reads_the_lines_of_a_shapefile(tmp_path):
    shapefile(tmp_path / "a.zip", [
        ([[(1, 2), (3, 4)], [(5, 6), (7, 8), (9, 10)]], 2, 380), ([[(11, 12), (13, 14)]], 5, 826)])
    (found,) = read_roads(tmp_path / "a.zip")
    lines = [found.points[a:b].tolist() for a, b in zip(found.starts, found.ends)]
    assert lines == [[[1, 2], [3, 4]], [[5, 6], [7, 8], [9, 10]], [[11, 12], [13, 14]]]
    assert (found.type.tolist(), found.country.tolist()) == ([2, 2, 5], [380, 380, 826])


def test_packed_lines_keep_close_to_the_road():
    line = tuple((10 + i / 100, 40 + (i % 2) / 2_000) for i in range(50))
    numbers = packed(line, NEAR)
    assert numbers[:2] == [100_000, 400_000]
    # Wiggles of 50 metres go, and both ends stay.
    assert len(numbers) == 4
    assert np.cumsum(np.reshape(packed(line, FAR), (-1, 2)), axis=0)[-1].tolist() == [10_490, 40_000]


def test_files_for_the_map(tmp_path):
    record = load_source(SOURCES_DIR / "itiner-e-2026.yaml")
    side = replace(ROAD, id=2, type="Secondary Road", certainty="Hypothetical", line=((11.0, 42.0), (11.1, 42.1)))
    far_off = replace(ROAD, id=3, name="Londinium-Verulamium", start=-100, line=((-0.1, 51.5), (-0.3, 51.75)))
    kept = [Road(ROAD, -311, 1800, 1750), Road(side, -263, 700), Road(far_off, -99, 409)]
    write(record, kept, {road.segment.id: middle(road.segment.line) for road in kept}, tmp_path)
    index = json.loads((tmp_path / record.id / "index.json").read_text())
    assert (index["first_year"], index["last_year"]) == (-311, 1800)
    assert [box["box"] for box in index["boxes"]] == [[-0.3, 51.5, -0.1, 51.75], [11.0, 41.1, 14.2, 42.1]]
    far = json.loads((tmp_path / index["far"]).read_text())
    # The surest road is drawn last.
    assert [[road[:3] for road in box] for box in far] == [[[0, -99, 409]], [[5, -263, 700], [0, -311, 1800]]]
    near = json.loads((tmp_path / index["boxes"][0]["path"]).read_text())
    assert near == [[0, -99, 409, [-1000, 515_000, -2000, 2500], "Londinium-Verulamium", None, -99, None, None, 0]]
    catalogue = Catalogue.model_validate_json((tmp_path / "catalogue.json").read_text())
    (product,) = catalogue.vectors
    assert (product.layer, product.first_year, product.last_year, product.publishable) == ("roads", -311, 1800, True)

