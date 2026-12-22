import gzip
import json

import pytest

from atlas.importers import microsoft_buildings
from atlas.sources import get_source


def line(west, south, **properties):
    ring = [[west, south], [west + 0.001, south], [west + 0.001, south + 0.001], [west, south + 0.001], [west, south]]
    return json.dumps({"type": "Feature", "properties": {"height": None, "confidence": None, **properties},
                       "geometry": {"type": "Polygon", "coordinates": [ring]}}) + "\n"


def stored(tmp_path, *lines):
    path = tmp_path / "file"
    path.write_bytes(gzip.compress("".join(lines).encode()))
    return path


def test_only_outlines_in_the_box_are_read(tmp_path):
    path = stored(tmp_path, line(-82.4, 23.1), line(-81.7, 23.1), line(-82.4, 22.7))
    found = list(microsoft_buildings.read(path, (-82.5, 23.0, -82.2, 23.3)))
    assert [shape.bounds for shape in found] == [pytest.approx((-82.4, 23.1, -82.399, 23.101))]


def test_heights_and_confidences_are_not_dropped_unseen(tmp_path):
    path = stored(tmp_path, line(-82.4, 23.1, height=6.5))
    with pytest.raises(ValueError, match="6.5"):
        list(microsoft_buildings.read(path, (-82.5, 23.0, -82.2, 23.3)))


def test_the_record_and_the_files_are_of_one_release_and_the_licence_goes_along():
    for source_id, (release, _, parts) in microsoft_buildings.FILES.items():
        record = get_source(source_id)
        assert release in record.version and all(quadkey in record.version for quadkey in parts)
        assert record.licence_url == "https://cdla.dev/permissive-2-0/"
