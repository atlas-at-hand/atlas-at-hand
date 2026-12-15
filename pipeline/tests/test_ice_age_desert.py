import numpy as np
import pytest

from atlas.derivations import ice_age_desert
from atlas.fetch import load_lock, raw_path
from atlas.importers import beyer, sahara_edge
from atlas.paths import SOURCES_DIR, data_dir

DESERT, SAVANNA = 21, 12


def cell(latitude: float, longitude: float) -> tuple[int, int]:
    return int((90 - latitude) * 2), int((longitude + 180) * 2)


def made_up_slice() -> beyer.Slice:
    """Rain that grows by 100 mm a degree towards the south from 30 N, and desert north of 19 N. All of it is land, but for a lake."""
    latitude = np.repeat(90 - (np.arange(360) + 0.5)[:, None] / 2, 720, axis=1)
    rain = np.maximum(30 - latitude, 0) * 100
    climate = np.stack([rain, rain / 100, rain / 1000, rain / 10, 40 - latitude, 30 - latitude], axis=-1).astype(np.float32)
    biome = np.where(latitude > 19, DESERT, SAVANNA).astype(np.uint8)
    lake = cell(17.25, 0.25)
    climate[lake], biome[lake] = np.nan, beyer.WATER
    return beyer.Slice(climate, biome)


def test_the_shift_is_the_mean_distance_from_todays_edge_around_a_slice():
    edges = [sahara_edge.Edge(age, latitude) for age, latitude in ((0, 18), (20.5, 14), (20.75, 1), *((a, 15) for a in range(15, 20)), (20, 16), (21, 13), (22, 13))]
    shift = ice_age_desert.shifts(edges)
    assert set(shift) == set(range(15, 23))
    assert (shift[19], shift[20], shift[22]) == (4, 4, 6)


def test_the_desert_moves_south_and_takes_its_rain_along():
    before = made_up_slice()
    after = ice_age_desert.moved(before, 4)
    here = cell(14.25, 0.25)
    np.testing.assert_allclose(after.climate[here][:4], before.climate[cell(18.25, 0.25)][:4], rtol=1e-5)
    # The temperature is that of the place.
    np.testing.assert_array_equal(after.climate[here][4:], before.climate[here][4:])
    column = cell(0, 0.25)[1]
    assert after.biome[cell(15.25, 0)[0], column] == DESERT and after.biome[cell(14.25, 0)[0], column] == SAVANNA
    # A part of a cell mixes the two rows around it.
    half = ice_age_desert.moved(before, 4.25).climate[here][0]
    assert before.climate[cell(18.75, 0.25)][0] < half < before.climate[cell(18.25, 0.25)][0]


def test_rain_still_grows_southward_and_nothing_moves_beyond_the_evidence():
    before = made_up_slice()
    after = ice_age_desert.moved(before, 6.1)
    north, south = cell(29, 0)[0], cell(5, 0)[0]
    rain = after.climate[north:south, cell(0, 5.25)[1], 0]
    assert np.all(np.diff(rain) >= 0)
    for latitude, longitude in ((4.75, 5), (30, 5), (12, 37), (12, -30), (14, 100)):
        place = cell(latitude, longitude)
        np.testing.assert_array_equal(after.climate[place], before.climate[place])
    assert before.climate[cell(12, 5)][0] > after.climate[cell(12, 34)][0] > after.climate[cell(12, 5)][0]


def test_a_lake_neither_moves_nor_leaves_a_gap():
    before = made_up_slice()
    after = ice_age_desert.moved(before, 4)
    lake = cell(17.25, 0.25)
    assert after.biome[lake] == beyer.WATER and np.isnan(after.climate[lake]).all()
    assert np.isfinite(after.climate).all(axis=-1).sum() == 360 * 720 - 1
    assert (after.biome == beyer.WATER).sum() == 1


def test_the_whole_record_is_read():
    lock = load_lock(SOURCES_DIR, sahara_edge.SOURCE_ID)
    path = raw_path(data_dir(), lock.get(sahara_edge.FILE).sha256)
    if not path.exists():
        pytest.skip(f"{sahara_edge.SOURCE_ID} is not fetched")
    edges = sahara_edge.read(path)
    assert (edges[0].age_ka, edges[-1].age_ka) == (1.75, 56.25)
    assert all(12 < e.latitude < 22 for e in edges)
    shift = ice_age_desert.shifts(edges)
    assert all(3 < s < 6.5 for s in shift.values())
    assert max(shift, key=shift.get) == 16


def test_todays_fields_fade_in_the_ice_age_but_not_in_todays_desert():
    present, seen = np.full((*beyer.SHAPE, 3), 100.0), np.full((*beyer.SHAPE, 3), 140.0)
    change = ice_age_desert.evened(np.full((*beyer.SHAPE, 3), 10.0), present, seen)
    # The picture shows 140 + change: the new colour, 110, and 35 % of the difference of 40.
    assert 140 + change[cell(13, 5)][0] == pytest.approx(110 + 0.35 * 40)
    assert change[cell(24, 5)][0] == change[cell(0, 5)][0] == change[cell(13, 60)][0] == 10
