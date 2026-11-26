import numpy as np
import pytest
import rasterio

from atlas.importers.ice6g_c import DOWNLOADS, slice_age
from atlas.surface import SurfaceClass, classify, read_classes, to_north_up, write_cog, write_display_images


def test_classify():
    land = np.array([[0, 100, 100, 0]])
    ice = np.array([[0, 0, 100, 100]])
    assert classify(land, ice).tolist() == [[
        SurfaceClass.OCEAN, SurfaceClass.LAND, SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE,
    ]]


def test_classify_rejects_fractional_masks():
    with pytest.raises(ValueError, match="only 0 and 100"):
        classify(np.array([[50]]), np.array([[0]]))


def synthetic_grid():
    # 30-degree cells: latitude centres from -75 to 75, longitude west edges from 0 to 330.
    lat = np.arange(-75, 76, 30, dtype=float)
    lon = np.arange(0, 360, 30, dtype=float)
    # Each cell's value encodes its row (latitude index) and column (longitude index).
    grid = np.arange(len(lat))[:, None] * 100 + np.arange(len(lon))[None, :]
    return grid, lat, lon


def test_to_north_up_flips_and_starts_at_minus_180():
    grid, lat, lon = synthetic_grid()
    north_up, transform = to_north_up(grid, lat, lon)
    # Top-left is the northernmost row at the cell whose west edge is 180 E (= -180).
    assert north_up[0, 0] == 5 * 100 + 6
    assert north_up[-1, -1] == 0 * 100 + 5
    assert (transform.c, transform.f, transform.a, transform.e) == (-180, 90, 30, -30)


def test_to_north_up_rejects_partial_grids():
    grid, lat, lon = synthetic_grid()
    with pytest.raises(ValueError, match="whole globe"):
        to_north_up(grid[:, :6], lat, lon[:6])
    with pytest.raises(ValueError, match="start at 0"):
        to_north_up(grid, lat, lon - 180)
    with pytest.raises(ValueError, match="pole to pole"):
        to_north_up(grid[:3], lat[:3], lon)


def test_to_north_up_tolerates_float32_coordinates():
    lat = (-90 + (np.arange(1080) + 0.5) / 6).astype(np.float32).astype(float)
    lon = (np.arange(2160) / 6).astype(np.float32).astype(float)
    _, transform = to_north_up(np.zeros((1080, 2160)), lat, lon)
    assert transform.a == 1 / 6 and transform.e == -1 / 6


def test_cog_round_trip(tmp_path):
    grid, lat, lon = synthetic_grid()
    classes = (grid % 4).astype(np.uint8)
    north_up, transform = to_north_up(classes, lat, lon)
    path = tmp_path / "classes.tif"
    write_cog(path, north_up, transform, {"age": "21 ka BP"})
    read, read_transform = read_classes(path)
    assert (read == north_up).all() and read_transform == transform
    with rasterio.open(path) as dataset:
        assert dataset.crs.to_epsg() == 4326
        assert dataset.tags()["age"] == "21 ka BP"


def test_display_images_are_palette_pngs_with_transparency(tmp_path):
    from PIL import Image

    classes = np.array([[0, 1, 2, 3]], dtype=np.uint8)
    write_display_images(classes, tmp_path / "land.png", tmp_path / "ice.png")
    land = Image.open(tmp_path / "land.png")
    ice = Image.open(tmp_path / "ice.png")
    assert land.mode == ice.mode == "P"
    assert np.array(land).tolist() == [[0, 1, 1, 0]]
    assert np.array(ice).tolist() == [[0, 0, 1, 2]]
    # Alpha per class: ocean, ice-free land, grounded ice, floating ice.
    assert np.array(land.convert("RGBA"))[0, :, 3].tolist() == [0, 255, 255, 0]
    assert np.array(ice.convert("RGBA"))[0, :, 3].tolist() == [0, 0, 235, 220]


def test_ice6g_downloads():
    assert len(DOWNLOADS) == 48
    assert slice_age("I6_C.VM5a_10min.20.5.nc") == 20.5
    assert sorted(slice_age(d.name) for d in DOWNLOADS)[-1] == 26
    with pytest.raises(ValueError):
        slice_age("I6_C.VM5a_1deg.21.nc")
