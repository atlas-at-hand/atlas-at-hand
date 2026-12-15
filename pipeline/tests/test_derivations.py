from pathlib import Path
import numpy as np
import pytest
from affine import Affine
from PIL import Image

from atlas import tiles
from atlas.catalogue import Product, Snapshot, Uncertainty, Values
from atlas.derivations.common import link_into_release, write_relief_tiles
from atlas.derivations.glac1d import classify, north_up
from atlas.derivations.ice6g import _model_bedrock
from atlas.importers import glac1d, ice6g_c_1deg
from atlas.surface import SurfaceClass


def product(**overrides):
    fields = dict(
        id="x.terrain", layer="terrain", variant="surface", reconstruction="X", reconstruction_id="x",
        source_id="x", evidence_class="reconstruction", method="m", spatial_resolution_m=1,
        uncertainty=Uncertainty(state="unknown"), epoch=1950, epoch_assumed=True, attribution="a",
        citation="c", publishable=False, rectangle=(-180, -90, 180, 90), legend=(),
        values=Values(quantity="elevation", units="m", base=("x/base.tif",)),
        snapshots=(Snapshot(year=0, original_date="0", original_unit="ka BP", tiles="a/{z}/{x}/{y}.webp",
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


def test_ice6g_bedrock_subtracts_thickness_only_under_grounded_ice():
    as_grid = lambda v: np.array(v, dtype=np.float64).reshape(1, 3)
    data = ice6g_c_1deg.Slice(
        lat=np.array([0.0]), lon=np.array([0.0, 1.0, 2.0]),
        topo=as_grid([2000, -600, 50]), stgit=as_grid([1500, 300, 0]),
        sftlf=as_grid([100, 0, 100]), sftgif=as_grid([100, 100, 0]),
    )
    # Grounded: surface minus thickness. Floating: Topo is already the sea floor. Ice-free: Topo.
    assert _model_bedrock(data).tolist() == [[500, -600, 50]]


def test_link_into_release_shares_the_file(tmp_path):
    source = tmp_path / "derived" / "a.tif"
    source.parent.mkdir()
    source.write_bytes(b"cog")
    target = tmp_path / "web" / "x" / "a.tif"
    link_into_release(source, target)
    link_into_release(source, target)  # replacing an existing link works
    assert target.read_bytes() == b"cog" and target.stat().st_ino == source.stat().st_ino


def test_coastline_treats_marked_sea_as_sea(tmp_path):
    elevation = np.full((256, 512), -100, dtype=np.float32)
    elevation[100:150, 100:200] = 50  # an island
    sea = np.zeros_like(elevation, dtype=bool)
    sea[100:150, 100:200] = True  # but it is floating ice
    transform = tiles.level_transform(0)
    write_relief_tiles(elevation, transform, tmp_path / "t", 0, coastline_dir=tmp_path / "c", sea=sea)
    assert np.array(Image.open(tmp_path / "c" / "0" / "0" / "0.png"))[..., 3].max() == 0
    write_relief_tiles(elevation, transform, tmp_path / "t", 0, coastline_dir=tmp_path / "c2")
    assert np.array(Image.open(tmp_path / "c2" / "0" / "0" / "0.png"))[..., 3].max() == 255


def test_thickness_colours_leave_ice_free_cells_transparent():
    rgba = tiles.thickness_rgba(np.array([[np.nan, 100.0, 4000.0]], dtype=np.float32))
    assert rgba[0, :, 3].tolist() == [0, tiles.THICKNESS_ALPHA, tiles.THICKNESS_ALPHA]
    assert rgba[0, 2, :3].sum() < rgba[0, 1, :3].sum()  # thicker is darker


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
    for pid, rid in (("a.ice", "glac-1d"), ("b.ice", "ice-6g_c"), ("c.ice", "other")):
        (tmp_path / "products" / f"{pid}.json").write_text(json.dumps({**base, "id": pid, "reconstruction_id": rid}))
    assert [p.reconstruction_id for p in build_catalogue(tmp_path).products] == ["ice-6g_c", "glac-1d", "other"]


def test_worker_count_respects_memory_and_override(monkeypatch):
    from atlas.derivations import common

    monkeypatch.setattr(common.os, "cpu_count", lambda: 16)
    gib = 1024**3
    assert common.worker_count({}, available=32 * gib) == 10
    assert common.worker_count({}, available=128 * gib) == 16
    assert common.worker_count({}, available=1 * gib) == 1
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
