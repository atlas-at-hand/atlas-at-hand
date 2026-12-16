import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import pytest
import shapely

from atlas.importers import overture
from atlas.sources import load_sources


def entry(dataset, licence, property="", record="1"):
    return {"property": property, "dataset": dataset, "license": licence, "record_id": record}


def building(id, x, y, sources, **more):
    shape = shapely.box(x, y, x + 0.0002, y + 0.0001)
    west, south, east, north = shape.bounds
    return {"id": id, "geometry": shapely.to_wkb(shape), "height": None, "num_floors": None, "subtype": None, "class": None, "has_parts": False,
            "is_underground": False, "roof_shape": None, "bbox": {"xmin": west, "ymin": south, "xmax": east, "ymax": north}, "sources": sources, **more}


@pytest.fixture
def world(tmp_path):
    """Three buildings: two in a city and one far away."""
    rows = [
        building("b", 31.2, 30.0, [entry("Microsoft ML Buildings", "ODbL-1.0")]),
        building("a", 31.25, 30.05, [entry("A model of heights", "CC-BY-4.0", "/properties/height"), entry("OpenStreetMap", "ODbL-1.0", record="w12@3")],
                 height=12.5, num_floors=4, subtype="religious", **{"class": "mosque"}),
        building("c", 2.35, 48.85, [entry("OpenStreetMap", "ODbL-1.0")]),
    ]
    schema = pa.schema([("id", pa.string()), ("geometry", pa.binary()), ("height", pa.float64()), ("num_floors", pa.int32()), ("subtype", pa.string()),
                        ("class", pa.string()), ("has_parts", pa.bool_()), ("is_underground", pa.bool_()), ("roof_shape", pa.string()),
                        ("bbox", pa.struct([(side, pa.float64()) for side in ("xmin", "ymin", "xmax", "ymax")])),
                        ("sources", pa.list_(pa.struct([(name, pa.string()) for name in ("property", "dataset", "license", "record_id")])))])
    pq.write_table(pa.Table.from_pylist(rows, schema), tmp_path / "world.parquet")
    return ds.dataset(tmp_path / "world.parquet")


def test_a_city_is_cut_out_with_who_drew_each_outline(world, tmp_path, capsys):
    overture.cut(world, overture.Area(30.03, 31.24, "made-up"), tmp_path / "city.parquet")
    first, second = overture.read(tmp_path / "city.parquet")
    assert (first.id, first.use, first.height, first.floors) == ("a", "mosque", 12.5, 4)
    # The outline's own source counts, and not the one that gave the height.
    assert (first.dataset, first.record) == ("OpenStreetMap", "w12@3")
    assert (second.id, second.use, second.height, second.floors) == ("b", "", None, None)
    assert second.shape.bounds == pytest.approx((31.2, 30.0, 31.2002, 30.0001))
    assert "1 outlines from Microsoft ML Buildings (ODbL-1.0)" in capsys.readouterr().out


def test_the_same_cut_gives_the_same_file(world, tmp_path):
    for name in ("one", "two"):
        overture.cut(world, overture.Area(30.03, 31.24, "made-up"), tmp_path / name)
    assert (tmp_path / "one").read_bytes() == (tmp_path / "two").read_bytes()


def test_the_box_reaches_as_far_on_every_side():
    west, south, east, north = overture.Area(60, 10, "made-up").box
    assert (north - south) * 111.19 == pytest.approx(28, abs=0.1)
    assert (east - west) * 111.19 / 2 == pytest.approx(28, abs=0.1)


def test_every_area_has_a_record_that_names_its_release():
    records = {r.id: r for r in load_sources()}
    for source_id, area in overture.AREAS.items():
        assert area.release in records[source_id].version
