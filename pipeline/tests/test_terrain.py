import numpy as np
import pytest
import rasterio
from affine import Affine
from PIL import Image
from rasterio.io import MemoryFile
from rasterio.warp import Resampling

from atlas import tiles
from atlas.catalogue import Snapshot
from atlas.importers.ice6g_c_1deg import DOWNLOADS as DOWNLOADS_1DEG
from atlas.importers.ice6g_c_1deg import slice_age as slice_age_1deg
from atlas.regrid import bilinear_periodic, block_mean, cell_centres
from atlas.terrain import interpolate_to_grid, paleo_elevation, upsample_nearest, west_edges_to_centres, write_float_cog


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


def test_paleo_elevation_uses_sub_ice_base_under_present_floating_ice():
    surface = np.array([[50.0, 300.0]])
    sub_ice = np.array([[-600.0, -100.0]])
    floating = np.array([[True, False]])
    delta = np.array([[1000.0, 100.0]])
    assert paleo_elevation(surface, sub_ice, floating, delta).tolist() == [[400.0, 400.0]]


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


def test_level_zero_is_two_tiles_wide_and_writes_cesium_paths(tmp_path):
    assert tiles.level_shape(0) == (256, 512)
    assert tiles.level_transform(1) == Affine(360 / 1024, 0, -180, 0, -180 / 512, 90)
    image = np.zeros((256, 512, 3), dtype=np.uint8)
    image[:, 256:] = 255
    assert tiles.write_level(image, 0, tmp_path, "png") == 2
    assert np.array(Image.open(tmp_path / "0" / "1" / "0.png")).min() == 255
    with pytest.raises(ValueError):
        tiles.write_level(image[:, :256], 0, tmp_path, "png")


def test_resample_keeps_north_up_orientation():
    grid = np.zeros((180, 360), dtype=np.float32)
    grid[:90] = 1000  # northern hemisphere
    out = tiles.resample(grid, Affine(1, 0, -180, 0, -1, 90), 0, Resampling.average)
    assert out[0].mean() == 1000 and out[-1].mean() == 0


def test_relief_colours_split_at_sea_level():
    rgb = tiles.shaded_relief(np.array([[-10.0] * 4, [10.0] * 4] * 2, dtype=np.float32), 6)
    sea, land = rgb[0, 0], rgb[1, 0]
    assert sea[2] > sea[1] and land[1] > land[2]


@pytest.mark.parametrize(
    ("east", "south", "lit"),
    [
        (1, 1, True),  # rises to the south-east, so it faces the north-west light
        (-1, -1, False),  # faces south-east, away from the light
        (1, 0, True),  # faces west
        (-1, 0, False),  # faces east
        (0, 1, True),  # faces north
        (0, -1, False),  # faces south
    ],
)
def test_hillshade_lights_slopes_facing_north_west(east, south, lit):
    height, width = tiles.level_shape(1)
    rows, cols = np.mgrid[0:height, 0:width].astype(float)
    # 100 m per 39 km pixel: a gentle slope, even after the level's exaggeration.
    plane = 100.0 * (east * cols + south * rows)
    # Away from the wrapped east-west edge and the clamped poles.
    sample = tiles.hillshade(plane, 1)[height // 2 - 20 : height // 2 + 20, width // 4 : width // 2].mean()
    flat = tiles.hillshade(np.zeros((height, width)), 1)[0, 0]
    assert bool(sample > flat) == lit


def test_outline_marks_the_mask_boundary_and_wraps():
    mask = np.zeros((256, 512), dtype=bool)
    mask[100:110, :] = True  # a band right round the globe, so no east or west edge
    image = tiles.outline(mask, 0, "#102030")
    edge_rows = np.flatnonzero(image[:, 5, 3])
    assert edge_rows.tolist() == [100, 109]
    assert image[100, 0].tolist() == [16, 32, 48, 255]


def test_snapshot_has_image_or_tiles():
    Snapshot(year=0, original_date="0", original_unit="ka BP", tiles="a/{z}/{x}/{y}.webp")
    with pytest.raises(ValueError):
        Snapshot(year=0, original_date="0", original_unit="ka BP")
    with pytest.raises(ValueError):
        Snapshot(year=0, original_date="0", original_unit="ka BP", image="a.png", tiles="a/{z}/{x}/{y}.png")
    with pytest.raises(ValueError):
        Snapshot(year=0, original_date="0", original_unit="ka BP", tiles="a/{z}.png")


def test_ice6g_1deg_downloads_pin_wayback_captures():
    assert len(DOWNLOADS_1DEG) == 48
    assert all("web.archive.org/web/" in d.url and "id_/https://www.atmosp" in d.url for d in DOWNLOADS_1DEG)
    assert slice_age_1deg("I6_C.VM5a_1deg.20.5.nc.gz") == 20.5
    with pytest.raises(ValueError):
        slice_age_1deg("I6_C.VM5a_10min.21.nc")


def test_cell_centres():
    assert cell_centres(2, 90, -90).tolist() == [45.0, -45.0]
