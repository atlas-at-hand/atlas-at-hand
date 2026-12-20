import json
from dataclasses import replace

import numpy as np
import pytest

from atlas.catalogue import Catalogue
from atlas.derivations.roman_roads import FAR, LAST_YEAR, NEAR, Road, dated, middle, packed, spans, write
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


def test_spans_are_the_years_the_map_shows_the_ground_as_romes():
    # Area 0 is Rome's throughout, 1 from 264 BCE to 409, 2 never, 3 only within one year, and 4 twice.
    files = [{"base": [7, 1, 1, 1, 1], "entries": [{"owners": [1, 7, 4, 7]}, {"owners": [4, 1]}, {"owners": [3, 7, 4, 8]}]},
             {"base": [], "entries": [{"owners": [3, 1]}, {"owners": [1, 2]}, {"owners": [4, 2, 2, 7]}]}]
    years = [-263, -200, 100, 100, 410, LAST_YEAR + 5]
    assert spans({7, 8}, years, files) == {0: (-263, LAST_YEAR), 1: (-263, 409), 4: (-263, LAST_YEAR)}


def test_years_come_from_the_source_before_the_borders():
    held = (-263, 409)
    years = lambda **changes: (lambda road: road and (road.first, road.last))(dated(replace(ROAD, **changes), held))  # noqa: E731
    assert years() == held
    # 312 BCE is the astronomical year -311.
    assert years(start=-312) == (-311, 409)
    assert years(start=98, end=300) == (98, 300)
    # Built after the map takes the ground from Rome, or gone before it gives it.
    assert years(start=420) == (420, LAST_YEAR)
    assert years(end=-300) == (-299, -299)
    assert years(start=600) is None
    assert dated(ROAD, None) == Road(ROAD, 116, LAST_YEAR)
    with pytest.raises(ValueError, match="before it starts"):
        years(start=300, end=200)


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
    kept = [Road(ROAD, -311, 480), Road(side, -263, 480), Road(far_off, -99, 409)]
    write(record, kept, {road.segment.id: middle(road.segment.line) for road in kept}, tmp_path)
    index = json.loads((tmp_path / record.id / "index.json").read_text())
    assert (index["first_year"], index["last_year"]) == (-311, LAST_YEAR)
    assert [box["box"] for box in index["boxes"]] == [[-0.3, 51.5, -0.1, 51.75], [11.0, 41.1, 14.2, 42.1]]
    far = json.loads((tmp_path / index["far"]).read_text())
    # The surest road is drawn last.
    assert [[road[:3] for road in box] for box in far] == [[[0, -99, 409]], [[5, -263, 480], [0, -311, 480]]]
    near = json.loads((tmp_path / index["boxes"][0]["path"]).read_text())
    assert near == [[0, -99, 409, [-1000, 515_000, -2000, 2500], "Londinium-Verulamium", None, -99, None, None]]
    catalogue = Catalogue.model_validate_json((tmp_path / "catalogue.json").read_text())
    (product,) = catalogue.vectors
    assert (product.layer, product.first_year, product.last_year, product.publishable) == ("roads", -311, LAST_YEAR, True)

