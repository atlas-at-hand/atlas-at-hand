"""The palaeogeographic maps of the Netherlands."""

import json

import pytest

from atlas.importers import rce_paleogeography as rce


def test_areas_of_a_class_come_in_longitude_and_latitude(tmp_path):
    # The origin of the Dutch grid's coordinates is the tower of Amersfoort at 155,000 and 463,000.
    square = [[[155_000, 463_000], [156_000, 463_000], [156_000, 464_000], [155_000, 463_000]]]
    features = [{"properties": {"legenda": name}, "geometry": {"type": "Polygon", "coordinates": square}} for name in ("wad", "veen", "droogmakerij")]
    path = tmp_path / "map.json"
    path.write_text(json.dumps({"features": features}))
    assert len(rce.areas(path, rce.WATER)) == len(rce.areas(path, rce.DRAINED)) == 1
    west, south, _, _ = rce.areas(path, rce.WATER)[0].bounds
    assert (west, south) == pytest.approx((5.3876, 52.1552), abs=0.001)
