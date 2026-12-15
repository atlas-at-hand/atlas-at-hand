import numpy as np
import pytest

from atlas.derivations import farmland
from atlas.fetch import load_lock, raw_path
from atlas.importers import beyer, hyde
from atlas.paths import SOURCES_DIR, data_dir


def cell(latitude: float, longitude: float) -> tuple[int, int]:
    return int((90 - latitude) * 2), int((longitude + 180) * 2)


FRANCE, EGYPT, MAINE, LONDON, SEA = cell(48, 2), cell(30, 31), cell(45, -70), cell(51.2, 0.2), cell(0, -30)


@pytest.fixture
def farms(monkeypatch):
    """France and Egypt are farmed since 1800, Maine only then, and London is a town today."""
    shares = {(hyde.CROPLAND, 2004): {FRANCE: 0.8, EGYPT: 0.9}, (hyde.CROPLAND, 1800): {FRANCE: 0.2, MAINE: 0.6}, (hyde.URBAN, 2004): {LONDON: 0.7}}

    def read(path, name, year):
        grid = np.zeros(hyde.SHAPE, np.float32)
        for (row, column), share in shares.get((name, year), {}).items():
            grid[row * 6 : row * 6 + 6, column * 6 : column * 6 + 6] = share * farmland.cell_areas()[row] / 36
        return grid

    monkeypatch.setattr(hyde, "read", read)
    return farmland.Farmland({d.name: None for d in hyde.DOWNLOADS}, np.ones(beyer.SHAPE, np.float32))


def test_the_cells_cover_the_earth():
    assert farmland.cell_areas().sum() * 720 == pytest.approx(510.1e6, rel=1e-3)


def test_land_that_came_into_use_later_goes_and_land_given_up_comes_back(farms):
    rain = np.full(beyer.SHAPE, 800, np.float32)
    rain[EGYPT] = 50
    gone, grown = farms.since(1800, rain)
    # Three quarters of its farmland came later.
    assert gone[FRANCE] == pytest.approx(0.75) and grown[FRANCE] == 0
    assert grown[MAINE] == pytest.approx(0.6) and gone[MAINE] == 0
    # Egypt was green before it had fields, whatever the rain says.
    assert gone[EGYPT] == 0
    gone, grown = farms.since(farmland.PICTURE_YEAR, rain)
    assert not gone.any() and not grown.any()


def test_hardly_any_farmland_changes_hardly_anything(farms):
    farms.land[FRANCE] = 1
    rain = np.full(beyer.SHAPE, 800, np.float32)
    share = farms.share
    object.__setattr__(farms, "share", lambda year, *names: share(year, *names) * 0.25)
    gone, _ = farms.since(-5000, rain)
    # A fifth of the cell is farmed today, so its other ground keeps most of the picture.
    assert gone[FRANCE] == pytest.approx(0.25)


def test_the_share_counts_only_the_land_of_a_cell(farms):
    farms.land[FRANCE] = 0.8
    assert farms.share(2004)[FRANCE] == pytest.approx(1)
    assert farms.share(1800)[FRANCE] == pytest.approx(0.25)


def test_a_click_names_farmland_and_towns(farms):
    biome = np.full(beyer.SHAPE, 4, np.uint8)
    biome[SEA] = beyer.WATER
    names = farmland.CLASSES
    now, then = farms.classes(2004, biome), farms.classes(1800, biome)
    assert (names[now[FRANCE]], names[now[LONDON]], now[MAINE], now[SEA]) == ("Farmland", "Town", 4, beyer.WATER)
    assert (then[FRANCE], names[then[MAINE]], then[LONDON]) == (4, "Farmland", 4)


def test_the_whole_record_is_read():
    lock = load_lock(SOURCES_DIR, hyde.SOURCE_ID)
    path = raw_path(data_dir(), lock.get(hyde.CROPLAND).sha256)
    if not path.exists():
        pytest.skip(f"{hyde.SOURCE_ID} is not fetched")
    total = {year: hyde.read(path, hyde.CROPLAND, year).sum() / 1e6 for year in (-12000, -10000, -50, 0, 100, 50, 1700, 2004, 2023, 2030)}
    assert total[-12000] == 0 and total[-10000] < 0.01
    # A year between two steps lies between them, and after the last step nothing changes.
    assert total[50] == pytest.approx((total[0] + total[100]) / 2, rel=1e-3)
    assert 14 < total[2004] < 16 and total[2030] == total[2023]
    assert total[-50] < total[0] < total[1700] < total[2004]
