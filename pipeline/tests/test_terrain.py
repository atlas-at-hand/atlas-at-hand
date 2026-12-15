import numpy as np
import pytest
import rasterio
from affine import Affine
from rasterio.io import MemoryFile

from atlas.importers.ice6g_c_1deg import DOWNLOADS as DOWNLOADS_1DEG
from atlas.importers.ice6g_c_1deg import slice_age as slice_age_1deg
from atlas.regrid import bilinear_periodic, block_mean, cell_centres
from atlas.terrain import interpolate_to_grid, upsample_nearest, west_edges_to_centres, write_float_cog


def test_block_mean_skips_nodata():
    grid = np.array([[1, 3, 5, 5], [-32767, 3, 5, 5]], dtype="int16")
    profile = {"driver": "GTiff", "dtype": "int16", "count": 1, "width": 4, "height": 2,
               "nodata": -32767, "crs": "EPSG:4326", "transform": Affine(90, 0, -180, 0, -90, 90)}
    with MemoryFile() as memory:
        with memory.open(**profile) as dataset:
            dataset.write(grid, 1)
        with memory.open() as dataset:
            out, transform = block_mean(dataset, 2, rows_per_read=2)
    assert out.tolist() == [[pytest.approx(7 / 3), 5.0]]
    assert transform == Affine(180, 0, -180, 0, -180, 90)


def test_bilinear_wraps_round_the_antimeridian():
    lat = np.array([-45.0, 45.0])
    lon = np.array([45.0, 135.0, 225.0, 315.0])
    grid = np.array([[0.0, 0.0, 0.0, 8.0], [0.0, 0.0, 0.0, 8.0]])
    # 0 degrees lies halfway between 315 (value 8) and 45 (value 0), across the seam.
    out = bilinear_periodic(grid, lat, lon, np.array([0.0]), np.array([0.0, -45.0, 180.0]))
    assert out.tolist() == [[4.0, 8.0, 0.0]]


def test_bilinear_clamps_beyond_the_outermost_rows():
    lat = np.array([-45.0, 45.0])
    lon = np.array([90.0, 270.0])
    grid = np.array([[1.0, 1.0], [3.0, 3.0]])
    out = bilinear_periodic(grid, lat, lon, np.array([89.0, 0.0, -89.0]), np.array([90.0]))
    assert out[:, 0].tolist() == [3.0, 2.0, 1.0]


def test_delta_uses_model_cell_centres():
    # Two model columns with west edges at 0 and 180, so centres at 90 and 270.
    lat = np.array([-45.0, 45.0])
    lon_west = np.array([0.0, 180.0])
    topo = np.array([[10.0, 30.0], [10.0, 30.0]])
    delta = interpolate_to_grid(topo, lat, west_edges_to_centres(lon_west), (2, 4))
    # Target centres -135, -45, 45 and 135 sit a quarter of the way between the
    # model centres at 90 (10 m) and 270 (30 m), counting across the seam.
    assert delta[0].tolist() == [25.0, 25.0, 15.0, 15.0]


def test_upsample_nearest_repeats_cells():
    assert upsample_nearest(np.array([[1, 2]]), (2, 4)).tolist() == [[1, 1, 2, 2], [1, 1, 2, 2]]
    with pytest.raises(ValueError):
        upsample_nearest(np.array([[1, 2]]), (2, 5))


def test_int16_cog_rounds_and_marks_nodata(tmp_path):
    grid = np.array([[1.4, np.nan], [-2.6, 40000.0]], dtype=np.float32)
    path = tmp_path / "t.tif"
    write_float_cog(path, grid, Affine(180, 0, -180, 0, -90, 90), {"source_id": "x"}, "int16")
    with rasterio.open(path) as dataset:
        assert dataset.read(1).tolist() == [[1, -32768], [-3, 32767]]
        assert dataset.nodata == -32768 and dataset.tags()["source_id"] == "x"


def test_ice6g_1deg_downloads_pin_wayback_captures():
    assert len(DOWNLOADS_1DEG) == 48
    assert all("web.archive.org/web/" in d.url and "id_/https://www.atmosp" in d.url for d in DOWNLOADS_1DEG)
    assert slice_age_1deg("I6_C.VM5a_1deg.20.5.nc.gz") == 20.5
    with pytest.raises(ValueError):
        slice_age_1deg("I6_C.VM5a_10min.21.nc")


def test_cell_centres():
    assert cell_centres(2, 90, -90).tolist() == [45.0, -45.0]
