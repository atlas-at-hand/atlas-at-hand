import numpy as np
import pytest

from atlas.derivations import ice_age_steppe
from atlas.derivations.ice_age_steppe import Steppe
from atlas.fetch import load_lock, raw_path
from atlas.importers import beyer, glacial_pollen, legacy_vegetation
from atlas.importers.biome6000 import Site
from atlas.importers.legacy_vegetation import Sample
from atlas.paths import SOURCES_DIR, data_dir


def cell(latitude: float, longitude: float) -> tuple[int, int]:
    return int((90 - latitude) * 2), int((longitude + 180) * 2)


GERMANY, SIBERIA, CHINA, BRITAIN = cell(50, 10), cell(54, 84), cell(35, 110), cell(54, -2)
FOREST = np.ones(beyer.SHAPE, np.float32)


@pytest.fixture
def steppe():
    """Germany had 10 % trees in the ice age and 80 % at its best, and a site in Siberia was steppe."""
    return Steppe(glacial=[Sample("a", 50, 10, 21, 0.1), Sample("a", 50, 10, 30, 0.9)],
                  later=[Sample("1", 50, 10, 7, 0.8), Sample("1", 50, 10, 12, 0.4), Sample("2", 54, 84, 7, 0.8), Sample("2", 54, 84, 12, 0.8)],
                  biomes=[Site(21, 54, 84, "steppe"), Site(21, 50.5, 10, "cool mixed forest"), Site(0, 54, -2, "steppe")])


def test_trees_count_by_the_share_of_those_7000_years_ago(steppe):
    assert steppe.opened(21, FOREST)[GERMANY] == pytest.approx(1 - 0.1 / 0.8, abs=0.01)
    assert steppe.opened(12, FOREST)[GERMANY] == pytest.approx(0.5, abs=0.01)
    assert steppe.opened(12, FOREST)[SIBERIA] == pytest.approx(0, abs=0.01)


def test_other_pollen_sites_fill_in_only_far_from_those_with_numbers(steppe):
    assert steppe.opened(21, FOREST)[SIBERIA] == pytest.approx(1 - ice_age_steppe.OPEN_SHARE, abs=0.01)
    places, _ = steppe.sites(21)
    assert len(places) == 2


def test_only_forest_near_the_evidence_changes(steppe):
    assert steppe.opened(21, FOREST)[CHINA] == 0
    assert not steppe.opened(21, np.zeros(beyer.SHAPE, np.float32)).any()


def test_a_click_names_the_open_land():
    climate = np.zeros((*beyer.SHAPE, 6), np.float32)
    climate[..., beyer.CLIMATE.index("BIO10")] = 10
    climate[(*BRITAIN, beyer.CLIMATE.index("BIO10"))] = 16
    biome = np.full(beyer.SHAPE, 10, np.uint8)
    biome[CHINA] = beyer.WATER
    opened = np.full(beyer.SHAPE, 0.8)
    opened[SIBERIA] = 0.2
    out = ice_age_steppe.classes(opened, beyer.Slice(climate=climate, biome=biome))
    assert (out[GERMANY], out[BRITAIN], out[SIBERIA], out[CHINA]) == (
        ice_age_steppe.STEPPE_TUNDRA, ice_age_steppe.GRASSLAND, 10, beyer.WATER)


def test_the_whole_records_are_read():
    paths = {(m, name): raw_path(data_dir(), load_lock(SOURCES_DIR, m.SOURCE_ID).get(name).sha256) for m, name in (
        (glacial_pollen, glacial_pollen.FILE), (legacy_vegetation, legacy_vegetation.EUROPE), (legacy_vegetation, legacy_vegetation.ASIA))}
    if not all(path.exists() for path in paths.values()):
        pytest.skip("the pollen data are not fetched")
    for (module, name), path in paths.items():
        samples = module.read(path)
        sites, count = {glacial_pollen.FILE: (61, 1630), legacy_vegetation.EUROPE: (1275, 86583), legacy_vegetation.ASIA: (441, 21320)}[name]
        assert (len({s.site for s in samples}), len(samples)) == (sites, count)
        assert all(0 <= s.trees <= 1 and -90 <= s.latitude <= 90 and -180 <= s.longitude <= 180 for s in samples)
    steppe = ice_age_steppe.load(data_dir())
    # Mostly open at the height of the ice age, and nearly all forest again 10,000 years ago.
    assert steppe.opened(21, FOREST)[GERMANY] > 0.6 > 0.35 > steppe.opened(10, FOREST)[GERMANY]
