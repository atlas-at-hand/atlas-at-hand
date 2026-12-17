from pathlib import Path
import numpy as np
import pytest
from affine import Affine
from PIL import Image

from atlas.catalogue import Product, Snapshot, Uncertainty, Values
from atlas.derivations import paleomist as paleomist_derivation
from atlas.derivations.ice6g import _model_bedrock
from atlas.importers import ice6g_c_1deg, paleomist
from atlas.surface import SurfaceClass


def product(**overrides):
    fields = dict(
        id="x.terrain", layer="terrain", variant="surface", reconstruction="X", reconstruction_id="x",
        source_id="x", evidence_class="reconstruction", method="m", spatial_resolution_m=1,
        uncertainty=Uncertainty(state="unknown"), epoch=1950, epoch_assumed=True, attribution="a",
        citation="c", publishable=False, rectangle=(-180, -90, 180, 90), legend=(),
        values=Values(quantity="elevation", units="m", base=("x/base.tif",)),
        snapshots=(Snapshot(year=0, original_date="0", original_unit="ka BP", grid="a.webp",
                            values="a.tif"),),
    )
    return Product(**(fields | overrides))


def test_products_must_use_a_variant_of_their_layer():
    product()
    product(layer="coastline", variant="default")
    with pytest.raises(ValueError):
        product(variant="default")
    with pytest.raises(ValueError):
        product(layer="coastline", variant="bedrock")


def paleomist_slice(paleo, base, ice):
    as_grid = lambda v: np.array(v, dtype=np.float32).reshape(1, len(v))
    return paleomist.Slice(age_ka=0, paleo_topography=as_grid(paleo), base_topography=as_grid(base),
                           ice_thickness=as_grid(ice), sea_level=as_grid([0] * len(paleo)))


def test_paleomist_classes_float_thin_ice_on_deep_sea_floor():
    # Sea, land, ice resting on the ground, ice too thin to rest on 600 m of water, and a smoothing tail.
    data = paleomist_slice(paleo=[-100, 50, 1500, -300, -99.5], base=[-100, 50, 500, -600, -100],
                           ice=[0, 0, 1000, 300, 0.5])
    assert paleomist_derivation.classify(data).tolist() == [[
        SurfaceClass.OCEAN, SurfaceClass.LAND, SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE, SurfaceClass.OCEAN]]
    surface = paleomist_derivation.surface(data, paleomist_derivation.classify(data))
    # Floating ice shows the part above water; the rest keeps paleo_topography.
    assert surface[0, 3] == pytest.approx(300 * (1 - 910 / 1028))
    assert surface[0, [0, 1, 2]].tolist() == [-100, 50, 1500]


def test_paleomist_nodes_reach_cells_by_nearest_node_and_bilinearly():
    # Nodes every 90 degrees: rows at 90, 0 and -90, columns at -180, -90, 0 and 90 east.
    nodes = np.array([[0, 0, 0, 0], [0, 10, 20, 30], [0, 0, 0, 0]], dtype=np.float32)
    # Cells of 45 degrees: the first row's centres lie at 67.5 N, the second's at 22.5 N.
    near = paleomist_derivation.nearest(nodes, (4, 8))
    assert near[1].tolist() == [0, 10, 10, 20, 20, 30, 30, 0]
    assert near[0].tolist() == [0] * 8
    smooth = paleomist_derivation.bilinear(nodes, (4, 8))
    # Centre at 22.5 N and -67.5 E: a quarter of the way from the node row at 0 to the pole, between -90 and 0 east.
    assert smooth[1, 2] == pytest.approx(0.75 * (0.75 * 10 + 0.25 * 20))
    # Longitudes wrap: the centre at 157.5 E lies between 90 E (30) and -180 (0).
    assert smooth[1, 7] == pytest.approx(0.75 * (0.25 * 30))


def test_ice6g_bedrock_subtracts_thickness_only_under_grounded_ice():
    as_grid = lambda v: np.array(v, dtype=np.float64).reshape(1, 3)
    data = ice6g_c_1deg.Slice(
        lat=np.array([0.0]), lon=np.array([0.0, 1.0, 2.0]),
        topo=as_grid([2000, -600, 50]), stgit=as_grid([1500, 300, 0]),
        sftlf=as_grid([100, 0, 100]), sftgif=as_grid([100, 100, 0]),
    )
    # Grounded: surface minus thickness. Floating: Topo is already the sea floor. Ice-free: Topo.
    assert _model_bedrock(data).tolist() == [[500, -600, 50]]


def test_bilinear_points_keeps_leading_axes_and_wraps():
    from atlas.regrid import bilinear_points

    lat = np.array([-45.0, 45.0])
    lon = np.array([45.0, 135.0, 225.0, 315.0])
    grid = np.stack([np.zeros((2, 4)), np.array([[0, 0, 0, 8], [0, 0, 0, 8]], dtype=float)])
    out = bilinear_points(grid, lat, lon, np.array([0.0, 45.0]), np.array([0.0, 315.0]))
    assert out.shape == (2, 2)
    assert out[1].tolist() == [4.0, 8.0]


def test_model_rsl_interpolates_in_time_and_flips_the_sign():
    from atlas.derivations.gapslip import ModelSeries

    lat = np.array([-45.0, 45.0])
    lon = np.array([90.0, 270.0])
    # Height above sea level grows by 100 m at 10 ka, so sea level was 100 m lower.
    delta = np.stack([np.zeros((2, 2)), np.full((2, 2), 100.0)])
    series = ModelSeries("M", "m", np.array([0.0, 10.0]), delta, lat, lon)
    out = series.rsl(np.array([5.0, 10.0, 12.0]), np.zeros(3), np.zeros(3))
    assert out[:2].tolist() == [-50.0, -100.0] and np.isnan(out[2])

    # Ice in one cell at 10 ka flags points that draw on that cell.
    ice = np.zeros((2, 2, 2))
    ice[1, 1, 1] = 1  # north-east cell at 10 ka
    iced = ModelSeries("M", "m", np.array([0.0, 10.0]), delta, lat, lon, ice)
    flags = iced.near_ice(np.array([5.0, 5.0]), np.array([30.0, -45.0]), np.array([200.0, 90.0]))
    assert flags.tolist() == [True, False]


def test_judging_index_and_limiting_points():
    from atlas.derivations.gapslip import judge

    assert judge("index", -50, 2, 3, -52) == {"rsl": -52, "residual": -2, "consistent": True, "near_ice": False}
    assert judge("index", -50, 2, 3, -54)["consistent"] is False
    # Marine-limiting: sea level was at least rsl - lower.
    assert judge("marine_limiting", -50, 2, 3, -40)["consistent"] is True
    assert judge("marine_limiting", -50, 2, 3, -60)["consistent"] is False
    # Terrestrial-limiting: sea level was at most rsl + upper.
    assert judge("terrestrial_limiting", -50, 2, 3, -60)["consistent"] is True
    assert judge("index", -50, 2, 3, float("nan"))["residual"] is None


def test_catalogue_lists_the_baseline_reconstruction_first(tmp_path):
    import json

    from atlas.catalogue import build_catalogue

    (tmp_path / "products").mkdir()
    # Any valid product will do; the web fixture has one.
    fixture = Path(__file__).parents[2] / "web" / "e2e" / "fixtures" / "catalogue.json"
    base = json.loads(fixture.read_text())["products"][0]
    for pid, rid in (("a.ice", "paleomist"), ("b.ice", "ice-6g_c"), ("c.ice", "other")):
        (tmp_path / "products" / f"{pid}.json").write_text(json.dumps({**base, "id": pid, "reconstruction_id": rid}))
    assert [p.reconstruction_id for p in build_catalogue(tmp_path).products] == ["ice-6g_c", "paleomist", "other"]


def test_worker_count_respects_memory_and_override(monkeypatch):
    from atlas.derivations import common

    monkeypatch.setattr(common.os, "cpu_count", lambda: 16)
    gib = 1024**3
    assert common.worker_count({}, available=5 * gib) == 10
    assert common.worker_count({}, available=128 * gib) == 16
    assert common.worker_count({}, available=gib // 4) == 1
    assert common.worker_count({"ATLAS_WORKERS": "3"}, available=1 * gib) == 3
    with pytest.raises(ValueError):
        common.worker_count({"ATLAS_WORKERS": "0"})


def test_available_memory_reads_meminfo(tmp_path):
    from atlas.derivations.common import available_memory_bytes

    meminfo = tmp_path / "meminfo"
    meminfo.write_text("MemTotal:       65536000 kB\nMemAvailable:   2048 kB\n")
    assert available_memory_bytes(meminfo) == 2048 * 1024
    assert available_memory_bytes(tmp_path / "missing") is None


def test_near_ice_counts_only_records_with_a_model_value():
    from atlas.derivations.gapslip import ModelSeries, judge, summarise

    series = ModelSeries("M", "m", np.array([0.0]), np.zeros((1, 2, 2)), np.array([0.0, 1.0]), np.array([0.0, 1.0]))

    def feature(model):
        return {"properties": {"type": "index", "models": {"m": model}}}

    features = [
        feature(judge("index", -50, 2, 3, -51, near_ice=True)),
        feature(judge("index", -50, 2, 3, float("nan"), near_ice=True)),
        feature(judge("index", -50, 2, 3, -51)),
    ]
    summary = summarise(series, features)
    assert summary.near_ice == 1
    assert summary.index_points == 1


def test_bedrock_grids_hold_the_change_and_the_thickness_under_the_ice_mask(tmp_path, monkeypatch):
    """Made-up 1-degree slices, since the real files come from a slow archive."""
    import rasterio

    from atlas.derivations import ice6g
    from atlas.derivations.common import SHARED
    from atlas.importers import ice6g_c

    lat, lon = np.arange(180) - 89.5, np.arange(360) + 0.5
    zeros = np.zeros((180, 360))
    # A block of grounded ice, 1500 m thick, from 20 to 60°E and 50 to 70°N, on ground 300 m lower than at present.
    block = np.zeros((180, 360), bool)
    block[140:160, 20:60] = True
    one = ice6g_c_1deg.Slice(lat, lon, np.where(block, 1300.0, 100.0), np.where(block, 1500.0, 0.0),
                             zeros + 100, np.where(block, 100.0, 0.0))
    fine_lat, fine_lon = -90 + (np.arange(1080) + 0.5) / 6, np.arange(2160) / 6
    fine = np.repeat(np.repeat(block, 6, axis=0), 6, axis=1)
    ten = ice6g_c.Slice(**{f: None for f in ice6g_c.Slice.__dataclass_fields__}
                        | {"lat": fine_lat, "lon": fine_lon, "topo": fine * 1.0,
                           "sftlf": np.full(fine.shape, 100), "sftgif": fine * 100})
    monkeypatch.setattr(ice6g_c_1deg, "read_slice", lambda path: one)
    monkeypatch.setattr(ice6g_c, "read_slice", lambda path: ten)
    monkeypatch.setitem(SHARED, "data_dir", tmp_path)
    monkeypatch.setitem(SHARED, "present_bedrock", zeros + 100)
    ice6g._bedrock_grids("a" * 64, "b" * 64, "21", tmp_path, {"source_id": "x"})

    def at(name, lat, lon):
        with rasterio.open(tmp_path / "21ka" / name) as dataset:
            value = next(dataset.sample([(lon, lat)]))[0]
            return None if value == dataset.nodata else int(value)

    assert at("bedrock-change.tif", 60.5, 40.5) == -300
    assert at("bedrock-change.tif", 60.5, -40.5) == 0
    assert at("ice-thickness.tif", 60.5, 40.5) == 1500
    assert at("ice-thickness.tif", 60.5, -40.5) is None
    for name, shape in (("bedrock.webp", (360, 180)), ("ice-thickness.webp", (2160, 1080))):
        assert Image.open(tmp_path / "21ka" / name).size == shape
