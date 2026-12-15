import io

import numpy as np
import pytest
from PIL import Image

from atlas.derivations import green_sahara, landscape
from atlas.fetch import load_lock, raw_path
from atlas.importers import africa_6k, beyer, biome6000, sahara_hydrology
from atlas.paths import SOURCES_DIR, data_dir


def lake(age: int, latitude: float = 22, longitude: float = 5, status: str = "L") -> sahara_hydrology.Sample:
    return sahara_hydrology.Sample(latitude, longitude, age - 100, age + 100, status)


def fetched(module):
    lock = load_lock(SOURCES_DIR, module.SOURCE_ID)
    path = raw_path(data_dir(), lock.get(module.FILE).sha256)
    if not path.exists():
        pytest.skip(f"{module.SOURCE_ID} is not fetched")
    return path


def test_lakes_count_once_per_place_within_500_years_and_only_in_the_sahara():
    samples = [lake(6000), lake(6300), lake(6000, 22.1, 5.1), lake(6000, 25), lake(6000, 12), lake(6000, 27, status="P"), lake(8000)]
    assert green_sahara.lakes_by_age(samples, [0, 5, 6, 7, 8]) == [0, 0, 2, 0, 1]


def test_the_share_follows_the_lakes_and_never_passes_the_map():
    samples = [lake(0, 20)] + [lake(6000, lat) for lat in (20, 22, 24, 26, 28)] + [lake(9000, 19 + i / 2) for i in range(12)] + [
        lake(4000, lat) for lat in (20, 22, 24)]
    share = green_sahara.shares(samples)
    assert (share[0], share[4], share[6], share[9], share[20]) == (0, 0.5, 1, 1, 0)


def test_drier_places_take_the_colours_of_drier_places_today():
    sites = [biome6000.Site(0, 10 + i / 2 + 0.1, 5, "steppe") for i in range(20)] + [biome6000.Site(6, 25, 5, "steppe")]
    rain = np.tile(np.linspace(0, 3600, 360)[:, None], (1, 720))
    colours = np.repeat(rain[..., None] / 20, 3, axis=2)
    colour = green_sahara.colours_of("steppe", sites, rain, colours, np.ones(beyer.SHAPE, bool))
    dry, middle, wet = colour(np.array([0.25, 0.5, 0.75]))[:, 0]
    assert dry < middle < wet
    assert colours[138:161].min() < dry and wet < colours[138:161].max()


def test_ranks_count_by_weight():
    np.testing.assert_allclose(green_sahara.ranks(np.array([30, 10, 20]), np.array([1, 1, 2])), [0.875, 0.125, 0.5])


def made_up_map() -> africa_6k.Africa6k:
    lat, lon = (a.ravel() for a in np.meshgrid(np.arange(30.5, 10, -1), np.arange(-9.5, 10), indexing="ij"))
    cover = np.zeros((len(lat), 5))
    cover[np.arange(len(lat)), np.where(lat > 20, 0, 1)] = 1
    all_lake = (lat == 25.5) & (lon == 0.5)
    cover[all_lake] = 0
    return africa_6k.Africa6k(lat, lon, all_lake.astype(float), cover)


def test_the_map_gives_the_colours_inside_it_and_fades_out_north_of_it():
    palette = {cover: (lambda wet, c=(index + 1) * 50: np.full((len(wet), 3), float(c))) for index, cover in enumerate(africa_6k.COVERS)}
    colour, weight, kind = green_sahara.plant_colours(made_up_map(), np.full(beyer.SHAPE, 100, np.float32), palette)

    def at(grid, latitude, longitude):
        return grid[tuple(int(v) for v in green_sahara.cells_at(latitude, longitude))]

    np.testing.assert_allclose(at(colour, 26, 1), 50, atol=0.1)
    np.testing.assert_allclose(at(colour, 15, 1), 100, atol=0.1)
    # A cell that is all lake takes the colour around it.
    np.testing.assert_allclose(at(colour, 25.5, 0.5), 50, atol=0.1)
    assert at(weight, 25, 0) == pytest.approx(1, abs=0.01)
    assert 1 > at(weight, 32, 0) > at(weight, 33.5, 0) > 0
    assert [green_sahara.CLASSES[at(kind, lat, 1)] for lat in (33, 26, 15)] == ["Steppe", "Steppe", "Savanna"]
    assert at(weight, 36, 0) == at(weight, 20, 14) == at(weight, 7, 0) == 0


def test_a_date_is_a_blend_of_the_model_and_the_evidence():
    shape = beyer.SHAPE
    weight = np.zeros(shape)
    weight[100, 400] = 1
    sahara = green_sahara.GreenSahara(np.full((*shape, 3), 60.0), weight, np.full(shape, 30),
                                       {12: 0.4, 6: 1.0, 4: 0.5, 0: 0.0}, np.full(shape, 325.0), np.arange(720) == np.full(shape, 500))
    model, today = np.full((*shape, 3), 8.0), np.full((*shape, 3), 180.0)
    assert sahara.change(6, model, today, today)[100, 400, 0] == -120
    assert sahara.change(4, model, today, today)[100, 400, 0] == -56
    assert sahara.change(0, model, today, today)[100, 400, 0] == 8
    assert sahara.change(6, model, today, today)[100, 300, 0] == 8
    assert sahara.lake(8).any() and not sahara.lake(5).any() and not sahara.lake(12).any()
    # A click names the same: steppe at (100, 400), the lake in column 500, and the model's class elsewhere.
    biome = np.full(shape, 7)
    assert [sahara.classes(6, biome)[100, column] for column in (400, 500, 600)] == [30, green_sahara.LAKE, 7]
    assert [sahara.classes(12, biome)[100, column] for column in (400, 500, 600)] == [7, 7, 7]


def test_lake_chad_fills_only_its_own_basin():
    heights = np.full((1440, 2880), 500, np.int16)
    # The basin, with an unconnected hollow next to it. Four rows per half degree.
    heights[560:620, 1560:1600] = 200
    heights[560:620, 1610:1620] = 200
    level, mostly = green_sahara.chad_level(heights)
    wet = np.argwhere(level > 0)
    assert level.max() == green_sahara.CHAD_SHORE
    assert wet.min(axis=0).tolist() == [139, 389] and wet.max(axis=0).tolist() == [155, 400]
    assert np.argwhere(mostly).min(axis=0).tolist() == [140, 390] and mostly.sum() == 150
    with pytest.raises(ValueError, match="Lake Chad"):
        green_sahara.chad_level(np.full((1440, 2880), 100, np.int16))


def test_a_lake_is_stored_beside_the_change_in_colour():
    level = np.array([[0, 325, 0]])
    image = np.asarray(Image.open(io.BytesIO(landscape.change_image(np.full((1, 3, 3), -20), level))))
    assert image[0].tolist() == [[108, 108, 108, 255], [108, 108, 108, 125], [108, 108, 108, 255]]
    assert Image.open(io.BytesIO(landscape.change_image(np.zeros((1, 3, 3))))).mode == "RGB"


def test_the_whole_map_of_6000_years_ago_is_read():
    cells = africa_6k.read(fetched(africa_6k))
    assert (cells.latitude.min(), cells.latitude.max()) == (10.5, 30.5)
    assert -18 < cells.longitude.min() and cells.longitude.max() < 60
    assert 0 <= cells.lake.min() and cells.lake.max() == 1
    total = cells.cover.sum(axis=1)
    assert np.all(np.isclose(total, 1) | (total == 0))
    # It agrees with the lake that the shore at 325 m holds.
    chad = (cells.latitude > 10) & (cells.latitude < 19) & (cells.longitude > 12) & (cells.longitude < 20)
    area = (cells.lake * 111.2**2 * np.cos(np.radians(cells.latitude)))[chad].sum()
    assert area == pytest.approx(350_000, rel=0.05)


def test_all_dated_places_are_read_and_the_lakes_peak_in_the_humid_period():
    samples = sahara_hydrology.read(fetched(sahara_hydrology))
    assert all(s.youngest <= s.oldest for s in samples)
    share = green_sahara.shares(samples)
    assert min(share[age] for age in range(6, 11)) == 1
    assert share[4] < 0.4 and share[2] < 0.2 and share[18] == 0


def test_all_pollen_sites_are_read_and_every_cover_has_some_today():
    sites = biome6000.read(fetched(biome6000))
    assert {s.age_ka for s in sites} == {0, 6, 21}
    assert all(-90 <= s.latitude <= 90 and -180 <= s.longitude <= 180 for s in sites)
    assert {green_sahara.COVER.get(s.biome) for s in sites if s.age_ka == 0} >= set(africa_6k.COVERS)
