from pathlib import Path
import numpy as np
import pytest
from affine import Affine
from PIL import Image

from atlas.catalogue import Product, Snapshot, Uncertainty, Values
from atlas.derivations.glac1d import classify, north_up
from atlas.importers import glac1d, ice7g_na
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


def glac_slice(hdc, hdcb, icem):
    lat = np.array([-45.0, 45.0])
    lon = np.array([90.0, 270.0])
    as_grid = lambda v: np.array(v, dtype=np.float32).reshape(2, 2)
    return glac1d.Slice(age_ka=0, lat=lat, lon=lon, hdc=as_grid(hdc), hdcb=as_grid(hdcb), icem=as_grid(icem))


def test_glac1d_classes_use_hdcb_for_land_and_a_majority_ice_rule():
    data = glac_slice(hdc=[-100, 50, 900, 300], hdcb=[-100, -400, 900, 300], icem=[0, 1, 0.6, 0.4])
    assert classify(data).tolist() == [
        [SurfaceClass.OCEAN, SurfaceClass.FLOATING_ICE],
        [SurfaceClass.GROUNDED_ICE, SurfaceClass.LAND],
    ]


def test_glac1d_centre_longitudes_place_cells_from_minus_180():
    data = glac_slice(hdc=[1, 2, 3, 4], hdcb=[1, 2, 3, 4], icem=[0, 0, 0, 0])
    grid, transform = north_up(data.hdc, data)
    # The cell centred on 270 E (-90) comes first, and north is up.
    assert grid.tolist() == [[4, 3], [2, 1]]
    assert transform == Affine(180, 0, -180, 0, -90, 90)


def test_ice7g_bedrock_subtracts_thickness_only_under_grounded_ice():
    as_grid = lambda v: np.array(v, dtype=np.float64).reshape(1, 4)
    data = ice7g_na.Slice(
        lat=np.array([0.0]), lon=np.array([0.5, 1.5, 2.5, 3.5]),
        topo=as_grid([2000, -600, 50, -40]), stgit=as_grid([1500, 300, 0, 0]),
    )
    # Grounded: surface minus thickness. Floating: Topo is already the sea floor. Ice-free: Topo.
    assert ice7g_na.model_bedrock(data).tolist() == [[500, -600, 50, -40]]


def test_despeckle_takes_small_patches_and_holes_and_joins_across_180_degrees():
    from atlas.ice7g_fine import despeckle

    ice = np.zeros((8, 12), bool)
    ice[1, 1] = True  # a speck
    ice[4:8, 0:2] = ice[4:8, 11] = True  # one patch across 180 degrees
    ice[0:4, 5:10] = True
    ice[1, 7] = False  # a small hole
    out = despeckle(ice, cells=3, holes=3)
    assert not out[1, 1] and out[1, 7] and out[4:8, 11].all() and out[4:8, 0:2].all()


def test_ice7g_fine_keeps_a_lone_ice_cell_round_and_near_its_size():
    from atlas import ice7g_fine

    lat, lon = np.arange(-89.5, 90), np.arange(0.5, 360)
    stgit = np.zeros((180, 360))
    stgit[90, 10] = 500  # the cell from 0 to 1 N, 10 to 11 E
    data = ice7g_na.Slice(lat, lon, np.full((180, 360), 1000.0), stgit)
    ice = ice7g_fine.ice_mask(data, np.zeros(ice7g_fine.SHAPE))
    rows, cols = np.nonzero(ice)
    # Rows 534 to 539 and columns 1140 to 1145 are the model cell on the 10 arc-minute grid.
    assert 0.7 * 36 < ice.sum() < 1.5 * 36
    assert abs(rows.mean() - 536.5) < 0.5 and abs(cols.mean() - 1142.5) < 0.5
    # Rounded: the corners of the cell are not ice.
    assert not ice[534, 1140] and not ice[539, 1145]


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
    for pid, rid in (("a.ice", "glac-1d"), ("b.ice", "ice-7g_na"), ("c.ice", "other")):
        (tmp_path / "products" / f"{pid}.json").write_text(json.dumps({**base, "id": pid, "reconstruction_id": rid}))
    assert [p.reconstruction_id for p in build_catalogue(tmp_path).products] == ["ice-7g_na", "glac-1d", "other"]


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


def test_slice_grids_hold_the_change_the_bedrock_and_the_thickness(tmp_path, monkeypatch):
    """A made-up 1-degree slice with a block of grounded ice, on the 10 arc-minute grid."""
    import rasterio

    from atlas.derivations import ice7g
    from atlas.derivations.common import SHARED

    lat, lon = np.arange(180) - 89.5, np.arange(360) + 0.5
    zeros = np.zeros((180, 360))
    # A block of grounded ice, 1500 m thick, from 20 to 60°E and 50 to 70°N, on ground 300 m lower than at present.
    block = np.zeros((180, 360), bool)
    block[140:160, 20:60] = True
    data = ice7g_na.Slice(lat, lon, np.where(block, 1300.0, 100.0), np.where(block, 1500.0, 0.0))
    monkeypatch.setattr(ice7g_na, "read_slice", lambda path: data)
    monkeypatch.setitem(SHARED, "data_dir", tmp_path)
    monkeypatch.setitem(SHARED, "present", ice7g_na.Slice(lat, lon, zeros + 100, zeros))
    monkeypatch.setitem(SHARED, "relief", np.zeros((1080, 2160)))
    ice7g._slice_grids("a" * 64, "21", tmp_path, {"source_id": "x"})

    def at(name, lat, lon):
        with rasterio.open(tmp_path / "21ka" / name) as dataset:
            value = next(dataset.sample([(lon, lat)]))[0]
            return None if value == dataset.nodata else int(value)

    assert at("surface-change.tif", 60.5, 40.5) == 1200
    assert at("surface-classes.tif", 60.5, 40.5) == SurfaceClass.GROUNDED_ICE
    assert at("surface-classes.tif", 60.5, -40.5) == SurfaceClass.LAND
    # The edge lies halfway between the centres of the model's cells at 19.5 and 20.5°E.
    assert at("surface-classes.tif", 60.5, 19.6) == SurfaceClass.LAND
    assert at("surface-classes.tif", 60.5, 20.4) == SurfaceClass.GROUNDED_ICE
    assert at("bedrock-change.tif", 60.5, 40.5) == -300
    assert at("bedrock-change.tif", 60.5, -40.5) == 0
    assert at("ice-thickness.tif", 60.5, 40.5) == 1500
    assert at("ice-thickness.tif", 60.5, -40.5) is None
    for name in ("surface.webp", "bedrock.webp", "ice-thickness.webp"):
        assert Image.open(tmp_path / "21ka" / name).size == (2160, 1080)
