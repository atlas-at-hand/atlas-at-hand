import io
from collections import Counter

from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from atlas.derivations import green_sahara, landscape
from atlas.fetch import load_lock, raw_path
from atlas.gebco_stream import half_minute_path
from atlas.importers import africa_biome_latitudes, beyer, biome6000, namphora
from atlas.paths import SOURCES_DIR, data_dir

SAHEL = namphora.Taxon(frozenset({"Sahel", "Sudanian", "Guineo-Congolian"}), "", "Trees")
DESERT = namphora.Taxon(frozenset({"Sahara", "Sahel"}), "", "Shrubs")
EVERYWHERE = namphora.Taxon(frozenset({"Sahara", "Sahel", "Sudanian"}), "Widespread", "Herbs")
TAXA = {"Commiphora": SAHEL, "Calligonum": DESERT, "Poaceae": EVERYWHERE, "Typha": namphora.Taxon(frozenset(), "", "Aquatic")}


def sample(age: float | None, latitude=22.0, longitude=10.0, site="A", area="Sahara", **pollen) -> namphora.Sample:
    return namphora.Sample(site, latitude, longitude, area, age, pollen)


def fetched(source_id: str, name: str):
    lock = load_lock(SOURCES_DIR, source_id)
    path = raw_path(data_dir(), lock.get(name).sha256) if lock else None
    if path is None or not path.exists():
        pytest.skip(f"{source_id} is not fetched")
    return path


def namphora_data() -> namphora.Namphora:
    fetched(namphora.SOURCE_ID, namphora.SITES)
    return namphora.read(green_sahara.stored(data_dir(), namphora.SOURCE_ID))


def test_only_plants_that_stop_at_the_sahel_or_the_sudan_need_rain():
    assert [green_sahara.needs_rain(t) for t in (SAHEL, DESERT, EVERYWHERE)] == [True, False, False]
    assert green_sahara.needs_rain(namphora.Taxon(frozenset({"Sudanian", "Asia"}), "", "Trees"))
    assert not green_sahara.needs_rain(namphora.Taxon(frozenset({"Guineo-Congolian"}), "", "Trees"))


def test_sites_count_once_within_500_years_when_their_pollen_shows_the_sahel():
    samples = [sample(6000, Commiphora=2), sample(6300, Commiphora=3), sample(6000, site="B", Commiphora=1),
               sample(6000, site="C", Calligonum=5), sample(6000, site="D", Commiphora=0.4),
               sample(6000, 15, site="E", Commiphora=2), sample(6000, site="F", area="Mediterranean", Commiphora=2),
               sample(8000, site="G", Commiphora=2), sample(None, site="H", Commiphora=2)]
    assert green_sahara.wet_sites_by_age(samples, TAXA, [0, 5, 6, 7, 8]) == [0, 0, 2, 0, 1]


def test_the_share_follows_the_sites_and_never_passes_6000_years_ago():
    share = green_sahara.shares({0: 1, 2: 1, 4: 3, 6: 5, 9: 9, 20: 0})
    assert (share[0], share[2], share[4], share[6], share[9], share[20]) == (0, 0, 0.5, 1, 1, 0)


def made_up_analogues() -> green_sahara.Analogues:
    """Two modern samples: one of the desert in a pale place, one of the Sahel in a darker one."""
    modern = [sample(None, 25, 0, "dry", Calligonum=80, Poaceae=20, Typha=50),
              sample(None, 14, 0, "wet", Commiphora=30, Poaceae=70)]
    colours = np.zeros((*beyer.SHAPE, 3), np.float32)
    kinds = np.zeros(beyer.SHAPE, np.uint8)
    for s, colour, kind in zip(modern, (180, 100), (21, 13)):
        colours[green_sahara.cells_at(s.latitude, s.longitude)] = colour
        kinds[green_sahara.cells_at(s.latitude, s.longitude)] = kind
    return green_sahara.Analogues(namphora.Namphora(TAXA, [], modern), colours, kinds)


def test_a_sample_takes_the_colour_and_class_of_the_places_whose_pollen_is_alike():
    analogues = made_up_analogues()
    # Water plants are not compared.
    assert analogues.taxa == ["Calligonum", "Commiphora", "Poaceae"]
    site = analogues.site([sample(6000, 20, 5, Commiphora=29, Poaceae=71)])
    assert site.kind == 13 and site.weight == 1
    assert 100 <= site.colour[0] < 110
    # A sample with nothing to compare tells nothing.
    assert analogues.site([sample(6000, 20, 5, Typha=100)]) is None


def test_the_evidence_spreads_further_along_the_latitudes_and_fades_at_the_edges():
    sites = [green_sahara.Site(20, 10, np.array([50.0, 60, 30]), 13, 1.0), green_sahara.Site(26, 10, np.array([150.0, 120, 90]), 19, 1.0)]
    colour, weight, kind, sure, area = green_sahara.spread(sites)

    def at(grid, latitude, longitude):
        return grid[tuple(int(v) for v in green_sahara.cells_at(latitude, longitude))]

    assert at(colour, 20.2, 10.2)[0] < 55 and at(colour, 26.2, 10.2)[0] > 145
    assert at(weight, 20.2, 10.2) > 0.85 and at(sure, 20.2, 10.2) > 0.85
    # Six degrees east reaches further than four degrees south.
    assert at(sure, 20.2, 16.2) > at(sure, 16.2, 10.2)
    assert at(kind, 20.2, 10.2) == 13 and at(kind, 26.2, 10.2) == 19
    assert at(weight, 36, 10) == at(weight, 20, -40) == at(weight, 20, 80) == 0
    # Iran is beyond the evidence of Arabia.
    assert at(area, 25, 45) == at(area, 8, 30) == 1 and at(area, 29, 54) == at(area, 2, 20) == 0


def test_a_gap_between_sites_takes_a_blend_of_them_but_mountains_keep_the_model():
    sites = [green_sahara.Site(18, 0, np.array([100.0, 100, 50]), 13, 1.0), green_sahara.Site(18, 24, np.array([140.0, 120, 80]), 19, 1.0)]
    height = np.zeros(beyer.SHAPE, np.float32)
    height[green_sahara.cells_at(18.2, 6.2)] = 3000
    colour, weight, kind, sure, area = green_sahara.spread(sites, height)

    def at(grid, latitude, longitude):
        return grid[tuple(int(v) for v in green_sahara.cells_at(latitude, longitude))]

    # Halfway, 12 degrees from each, where the class is not known.
    assert at(weight, 18.2, 12.2) > 0.9 and at(sure, 18.2, 12.2) < 0.5
    assert 115 < at(colour, 18.2, 12.2)[0] < 125
    # Nearer the first, its colour weighs more.
    assert at(colour, 18.2, 6.7)[0] < at(colour, 18.2, 12.2)[0]
    assert at(weight, 18.2, 6.2) == 0


def test_a_date_is_a_blend_of_the_model_and_the_evidence():
    shape = beyer.SHAPE
    weight = np.zeros(shape)
    weight[100, 400] = 1
    area = np.zeros(shape)
    area[100, 300] = 1
    drier = np.ones(3) / np.sqrt(3)
    sahara = green_sahara.GreenSahara(np.full((*shape, 3), 60.0), weight, np.full(shape, 19), weight, area,
                                       {12: 0.4, 6: 1.0, 4: 0.5, 0: 0.0}, np.full(shape, 325.0), np.arange(720) == np.full(shape, 500), drier, np.zeros(shape))
    model, today = np.full((*shape, 3), 8.0), np.full((*shape, 3), 180.0)
    assert sahara.change(6, model, today, today)[100, 400, 0] == -120
    assert sahara.change(4, model, today, today)[100, 400, 0] == -56
    assert sahara.change(0, model, today, today)[100, 400, 0] == 8
    assert sahara.change(6, model, today, today)[100, 200, 0] == 8
    # Within the area no date is drier than today while the Sahara was greener, but a greener model stays.
    assert sahara.change(6, model, today, today)[100, 300] == pytest.approx([0, 0, 0], abs=1e-9)
    assert sahara.change(0, model, today, today)[100, 300, 0] == 8
    assert sahara.change(6, -model, today, today)[100, 300, 0] == -8
    # Watered fields count as what the rain grows there, and that is all today's picture counts as elsewhere.
    fields, rain = np.full((*shape, 3), 120.0), np.full((*shape, 3), 150.0)
    assert sahara.change(6, model, rain, fields)[100, 300] == pytest.approx([0, 0, 0], abs=1e-9)
    watered = replace(sahara, watered=area)
    assert watered.change(6, model, rain, fields)[100, 300] == pytest.approx([8, 8, 8])
    # Olive over green, towards desert and redder: the hue goes with the drying.
    olive = np.zeros((*shape, 3))
    olive[100, 300] = drier * 40 + np.array([1.0, -1.0, 0]) * 10
    assert np.abs(sahara.change(6, olive, today, today)[100, 300]).max() < 2.5
    assert sahara.lake(8).any() and not sahara.lake(5).any() and not sahara.lake(12).any()
    # A click names the same: grassland at (100, 400), the lake in column 500, and the model's class elsewhere.
    biome = np.full(shape, 7)
    assert [sahara.classes(6, biome)[100, column] for column in (400, 500, 600)] == [19, green_sahara.LAKE, 7]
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


def test_lake_chad_at_its_old_shore_has_the_published_area():
    """Leblanc et al. (2006) found about 340,000 km² below the shore at 325 m."""
    path = half_minute_path(data_dir(), "surface")
    if not path.exists():
        pytest.skip("the terrain is not there")
    _, mostly = green_sahara.chad_level(np.load(path, mmap_mode="r"))
    rows, _ = np.nonzero(mostly)
    area = sum((111.32 / 2) ** 2 * np.cos(np.radians(90 - (row + 0.5) / 2)) for row in rows)
    assert area == pytest.approx(340_000, rel=0.1)


def test_a_lake_is_stored_beside_the_change_in_colour():
    level = np.array([[0, 325, 0]])
    image = np.asarray(Image.open(io.BytesIO(landscape.change_image(np.full((1, 3, 3), -20), level))))
    assert image[0].tolist() == [[108, 108, 108, 255], [108, 108, 108, 125], [108, 108, 108, 255]]
    assert Image.open(io.BytesIO(landscape.change_image(np.zeros((1, 3, 3))))).mode == "RGB"


def test_every_pollen_file_is_the_one_the_archive_names():
    path = fetched(namphora.SOURCE_ID, namphora.ARCHIVE)
    lock = load_lock(SOURCES_DIR, namphora.SOURCE_ID)
    assert {name: lock.get(name).sha256 for name in namphora.FILES} == namphora.lfs_oids(path)


def test_all_pollen_is_read_and_the_sites_with_sahel_plants_peak_in_the_humid_period():
    data = namphora_data()
    assert len({s.site for s in data.fossil}) == len(namphora.FOSSIL) and len({s.site for s in data.modern}) == len(namphora.MODERN)
    assert all(7.5 <= s.latitude <= 31.5 for s in data.fossil) and all(0 <= s.latitude <= 37 for s in data.modern)
    assert all(-1000 < s.age_bp < 300_000 for s in data.fossil if s.age_bp is not None)
    # Water plants and spores are percent of the land pollen, so only land pollen stays below 100.
    assert max(p for s in data.modern for name, p in s.pollen.items() if green_sahara.Analogues.on_land(data.taxa[name], name)) <= 100.01
    counts = dict(zip(beyer.AGES_KA, green_sahara.wet_sites_by_age(data.fossil, data.taxa, beyer.AGES_KA)))
    share = green_sahara.shares(counts)
    assert counts[green_sahara.MAP_KA] >= 4
    assert min(share[age] for age in range(6, 11)) == 1
    assert share[2] < 0.5 and share[18] == 0


def test_the_pollen_of_6000_years_ago_agrees_with_the_biomes_by_latitude():
    """Harrison and Prentice (2018) find no desert at pollen sites south of 23 N between 20 W and 30 E 6,000 years ago."""
    biomes_then = africa_biome_latitudes.read(fetched(africa_biome_latitudes.SOURCE_ID, africa_biome_latitudes.THEN))
    assert min(latitude for latitude, biome in biomes_then if biome == "desert") > 23
    data = namphora_data()
    lock = load_lock(SOURCES_DIR, beyer.SOURCE_ID)
    path = raw_path(data_dir(), lock.get(beyer.FILE).sha256) if lock else None
    heights_path = half_minute_path(data_dir(), "surface")
    if path is None or not path.exists() or not heights_path.exists():
        pytest.skip("the climate model or the terrain is not there")
    now = beyer.read_slice(path, 0)
    land = now.biome != beyer.WATER
    colours = np.zeros((*beyer.SHAPE, 3), np.float32)
    analogues = green_sahara.Analogues(data, colours, green_sahara.on_land(now.biome, land))
    heights = np.load(heights_path, mmap_mode="r")
    sites = green_sahara.evidence(data, biome6000.read(fetched(biome6000.SOURCE_ID, biome6000.FILE)), analogues, colours,
                                  lambda latitude, longitude: green_sahara.highest(heights, latitude, longitude))
    north_africa = [s for s in sites if -20 <= s.longitude <= 30]
    assert len(sites) > 40
    assert not [s for s in north_africa if s.latitude < 23 and s.kind == 21]
    # Nearly all sites between 18 N and 23 N had grassland or shrubs.
    kinds = Counter(s.kind for s in north_africa if 18 <= s.latitude < 23)
    assert kinds[19] + kinds[13] >= 0.75 * sum(kinds.values())


def test_the_latitudes_of_today_and_6000_years_ago_are_read():
    now = africa_biome_latitudes.read(fetched(africa_biome_latitudes.SOURCE_ID, africa_biome_latitudes.NOW))
    then = africa_biome_latitudes.read(fetched(africa_biome_latitudes.SOURCE_ID, africa_biome_latitudes.THEN))
    assert (len(now), len(then)) == (34, 24)
    assert min(latitude for latitude, biome in now if biome == "desert") < 16


def test_all_pollen_sites_are_read_and_every_biome_has_some_today():
    sites = biome6000.read(fetched(biome6000.SOURCE_ID, biome6000.FILE))
    assert {s.age_ka for s in sites} == {0, 6, 21}
    assert all(-90 <= s.latitude <= 90 and -180 <= s.longitude <= 180 for s in sites)
    colours = np.ones((*beyer.SHAPE, 3), np.float32)
    assert set(green_sahara.palette(sites, colours)) == set(green_sahara.BIOME_CLASSES.values())
