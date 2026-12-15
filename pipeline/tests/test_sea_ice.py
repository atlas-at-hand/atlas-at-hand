import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from atlas.derivations import sea_ice
from atlas.importers import glomap, sea_ice_index


def test_land_takes_the_value_of_the_nearest_sea():
    share = np.array([[1.0, 0.0, 0.0, 0.25]])
    np.testing.assert_array_equal(sea_ice.fill_land(share, np.array([[True, False, False, True]])), [[1, 1, 0.25, 0.25]])


def test_only_the_largest_patch_of_northern_ice_stays():
    share = np.array([[1.0, 0.9, 0.0, 0.4, 1.0], [0.0, 0.0, 0.8, 0.0, 0.0]])
    # The patch touches the third cell at a corner. A share below the threshold is no ice and stays.
    np.testing.assert_array_equal(
        sea_ice.main_pack(share, np.ones_like(share, bool)), [[1, 0.9, 0, 0.4, 0], [0, 0, 0.8, 0, 0]])


def test_the_glacial_grid_takes_each_hemispheres_summer(monkeypatch, tmp_path):
    lat, lon = np.arange(180) - 89.5, np.arange(360) + 0.5
    sea = np.ones((180, 360), bool)
    sea[170, 350] = False  # 80.5 N, 9.5 W

    def read(path, month):
        fraction = np.zeros((180, 360), np.float32)
        fraction[160:] = 1 if month == 8 else 0.25
        fraction[:20] = 1 if month == 2 else 0.25
        return glomap.Month(lat=lat, lon=lon, fraction=fraction, sea=sea)

    monkeypatch.setattr(glomap, "read_month", read)
    share, land = sea_ice.glacial_share(tmp_path)
    assert share[0].min() == share[-1].min() == 1
    assert share[360].max() == 0
    rows, cols = np.nonzero(land)
    assert (rows.min(), rows.max(), cols.min(), cols.max()) == (36, 39, 680, 683)


def test_an_unknown_code_in_the_sea_ice_index_is_an_error(tmp_path):
    path = tmp_path / "N.tif"
    with rasterio.open(path, "w", driver="GTiff", width=2, height=1, count=1, dtype="uint8", crs="EPSG:3411",
                       transform=from_origin(0, 0, 25000, 25000)) as dataset:
        dataset.write(np.array([[[1, 7]]], np.uint8))
    with pytest.raises(ValueError, match=r"unknown codes \[7\]"):
        sea_ice_index.read_extent(path)
