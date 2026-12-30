import io

import numpy as np
import pytest
from PIL import Image

from atlas.derivations import landscape, shores
from atlas.importers import beyer, blue_marble

GRASS, SAND, WATER, MUD = (60, 90, 40), (180, 150, 100), (10, 25, 60), (90, 75, 35)


def test_the_picture_takes_each_hemispheres_summer():
    january, july = np.zeros((180, 2, 3), np.uint8), np.full((180, 2, 3), 200, np.uint8)
    out = landscape.summer(january, july)
    assert out[:80].min() == 200
    assert out[100:].max() == 0
    assert 0 < out[89, 0, 0] < 200


def test_a_blur_is_as_wide_on_the_ground_near_the_poles_as_at_the_equator():
    grid = np.zeros((180, 360, 1), np.float32)
    grid[90, 0] = grid[30, 0] = 1  # The equator and 60 N.
    out = landscape.smooth(grid, 3)[..., 0]
    assert out.sum() == pytest.approx(2, rel=1e-3)
    # It goes around the date line, and reaches twice as many columns at 60 N.
    assert out[90, 355] == pytest.approx(out[90, 5], rel=1e-3)
    assert out[90, 3] / out[90, 0] == pytest.approx(out[30, 6] / out[30, 0], rel=0.02)


def world(climate_now, colours):
    """A slice with one climate in the west and another in the east, with a picture of it."""
    climate = np.zeros((*beyer.SHAPE, 6), np.float32)
    west = np.arange(beyer.SHAPE[1]) < 360
    climate[:, west], climate[:, ~west] = climate_now
    # Many equal places would make the search slow.
    climate += np.random.default_rng(1).random(climate.shape, np.float32) * 0.5
    picture = np.zeros((*beyer.SHAPE, 3), np.uint8)
    picture[:, west], picture[:, ~west] = colours
    return beyer.Slice(climate=climate, biome=np.ones(beyer.SHAPE, np.uint8)), picture


def test_a_place_takes_the_colour_of_places_with_its_climate_today():
    wet, dry = (1200, 200, 4, 900, 20, 5), (20, 0, 0, 5, 30, 12)
    now, picture = world((wet, dry), (GRASS, SAND))
    palette = landscape.Palette.learn(now, *landscape.land_colours(now, picture))
    then, _ = world((dry, wet), (GRASS, SAND))
    out = landscape.estimate(palette, then)
    np.testing.assert_allclose(out[100, 180], SAND, atol=1)
    np.testing.assert_allclose(out[100, 540], GRASS, atol=1)


def test_a_forest_takes_the_colour_of_forests_and_near_places_count_more():
    climate = (500, 90, 2, 500, 17, 0)
    now, picture = world((climate, climate), (GRASS, SAND))
    # Another climate in the south, so that the small differences in the north count as small.
    now.climate[180:] += np.array((700, 110, 2, 400, 8, 12), np.float32)
    colours, good = landscape.land_colours(now, picture)
    # Fewer places, since many alike make the search slow.
    good &= np.random.default_rng(2).random(good.shape) < 0.02
    out = landscape.estimate(landscape.Palette.learn(now, colours, good), now)
    # The climate is the same everywhere, so only the distance tells the two apart.
    np.testing.assert_allclose(out[100, 180], GRASS, atol=3)
    np.testing.assert_allclose(out[100, 540], SAND, atol=3)
    # Trees in the east and none in the west: a forest in the west looks east.
    now.biome[:, :360] = 20
    then = beyer.Slice(now.climate, np.ones(beyer.SHAPE, np.uint8))
    near_the_border = landscape.estimate(landscape.Palette.learn(now, colours, good), then)[100, 340]
    np.testing.assert_allclose(near_the_border, SAND, atol=3)


def test_the_dates_hold_every_slice_and_more_once_farmland_spreads():
    dates = landscape.dates(1950)
    years = [date.year for date in dates]
    assert years == sorted(years) and len(set(years)) == len(years) and len({d.folder for d in dates}) == len(dates)
    assert {date.age_ka for date in dates} >= set(beyer.AGES_KA)
    by_label = {(date.label, date.unit): date for date in dates}
    assert by_label["1700", "CE"].age_ka == 0.25 and by_label["2004", "CE"].age_ka == 0
    assert by_label["0", "ka BP"].year == 1950


def test_cells_without_vegetation_take_the_colours_around_them():
    wet, dry = (1200, 200, 4, 900, 20, 5), (20, 0, 0, 5, 30, 12)
    now, picture = world((wet, dry), (GRASS, SAND))
    palette = landscape.Palette.learn(now, *landscape.land_colours(now, picture))
    now.biome[150:160, 170:180] = beyer.ICE
    now.climate[100:110, 530:540] = np.nan
    out = landscape.estimate(palette, now)
    assert np.isfinite(out).all()
    np.testing.assert_allclose(out[155, 175], GRASS, atol=2)
    np.testing.assert_allclose(out[105, 535], SAND, atol=2)


def test_only_hollows_cut_off_from_the_ocean_are_dry_land():
    sea = np.zeros((360, 720), bool)
    sea[:, :200] = True
    sea[100:140, 300:340] = True  # A hollow with dry ground.
    picture = np.full((360, 720, 3), GRASS, np.uint8)
    picture[sea] = WATER
    picture[100:140, 300:340] = SAND
    picture[200:260, 100:200] = MUD  # A river's mouth.
    dry = landscape.dry_land(picture, sea)
    assert dry[120, 320]
    assert not dry[:, :200].any()
    # South of the dikes in DIKED.
    assert not (dry & ~sea)[100:].any()


def test_known_dikes_keep_the_ground_behind_them():
    sea = np.zeros((360, 720), bool)
    sea[60:90, 340:400] = True  # 45 N to 60 N, 10 W to 20 E.
    dry = landscape.dry_land(np.full((360, 720, 3), GRASS, np.uint8), sea)
    assert dry[76, 370]  # 52 N, 5 E.
    assert not dry[76, 350]
    assert not dry[76, 390]


def test_the_sea_gives_way_to_the_colour_of_the_land_beside_it():
    sea = np.zeros((360, 720), bool)
    sea[:, 360:] = True
    picture = np.full((360, 720, 3), GRASS, np.uint8)
    picture[sea] = WATER
    picture[100:104, 100:104] = WATER  # A lake.
    present = np.full((*beyer.SHAPE, 3), SAND, np.float32)
    out = landscape.without_sea(picture, sea, present)
    np.testing.assert_allclose(out[180, 366], GRASS, atol=12)
    # Far from land only the estimate is left.
    np.testing.assert_allclose(out[180, 540], SAND, atol=2)
    np.testing.assert_array_equal(out[102, 102], landscape.LAKE)
    np.testing.assert_array_equal(out[180, 200], GRASS)


def test_the_water_of_a_lake_with_shores_of_its_own_becomes_ground():
    ring = [[60, 40], [80, 40], [80, 60], [60, 60]]
    region = shores.Region.model_validate({
        "id": "made-up", "name": "Made up", "box": (55, 35, 85, 65), "cells": 50, "sea": [], "note": "A sea.", "method": "Drawn.", "uncertainty": "Large.",
        "sources": [{"title": "A book"}], "attribution": "Us", "openstreetmap": [], "rivers": [], "natural_earth": {"lakes": ring},
        "levels": [{"name": "Sea", "area": ring, "levels": [[1900, 50], [2000, 20]]}]})
    picture = np.full((1800, 3600, 3), SAND, np.uint8)
    heights = np.full((1800, 3600), 45)
    clear, green, pond, high, outside = (np.s_[row : row + 20, 2450 : 2450 + width] for row, width in ((320, 20), (350, 20), (380, 2), (410, 20), (510, 20)))
    for part in (clear, pond, high, outside):
        picture[part] = WATER
    picture[green] = (40, 110, 30)
    heights[high] = 60
    gone = landscape.lake_beds(picture, heights, [region])
    assert gone[clear].all() and gone[green].all()
    assert not gone[pond].any() and not gone[high].any() and not gone[outside].any()
    # Where the green is reeds, only the open water goes.
    reeds = region.model_copy(update={"natural_earth": region.natural_earth.model_copy(update={"reeds": True})})
    gone = landscape.lake_beds(picture, heights, [reeds])
    assert gone[clear].all() and not gone[green].any()


def test_a_change_is_stored_around_the_middle(tmp_path):
    path = tmp_path / "change.webp"
    path.write_bytes(landscape.change_image(np.array([[[0, 5.4, -300], [400, -5, 0]]])))
    np.testing.assert_array_equal(np.asarray(Image.open(path).convert("RGB")), [[[128, 133, 0], [255, 123, 128]]])


def test_a_picture_of_another_size_is_an_error(tmp_path):
    path = tmp_path / "small.png"
    Image.new("RGB", (20, 10)).save(path)
    with pytest.raises(ValueError, match="expected 21600 x 10800"):
        blue_marble.read_picture(path)


def test_a_slice_outside_the_release_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="no slice for 23 ka"):
        beyer.read_slice(tmp_path / "none.nc", 23)


def test_woods_replace_farmland_where_trees_grew():
    """Pale fields with a dark wood in every cell, in a place with trees (west) and on the steppe (east)."""
    now, _ = world(((500, 90, 2, 500, 17, 0),) * 2, (GRASS, SAND))
    now.biome[:, 360:] = 20
    picture = np.full((beyer.SHAPE[0] * 5, beyer.SHAPE[1] * 5, 3), SAND, np.uint8)
    picture[::5, ::5] = picture[1::5, ::5] = (30, 45, 15)
    standing = landscape.woods(picture, now)
    np.testing.assert_allclose(standing[100, 180], (30, 45, 15), atol=1)
    pale = np.full((*beyer.SHAPE, 3), SAND, np.float32)
    out = landscape.wooded(pale, now, now, standing)
    np.testing.assert_allclose(out[100, 180], (30, 45, 15), atol=1)
    np.testing.assert_allclose(out[100, 540], SAND, atol=1)
    # Forests that are darker still keep their colour.
    dark = np.full_like(pale, 10)
    np.testing.assert_array_equal(landscape.wooded(dark, now, now, standing), dark)


def test_the_share_that_farmland_gives_way_is_the_opacity():
    share = np.zeros((4, 8, 1))
    share[0, 0] = 1
    image = np.asarray(Image.open(io.BytesIO(landscape.wild_image(np.full((4, 8, 3), (30.0, 45, 15)), share, quality=None))))
    assert image[0, 0].tolist() == [30, 45, 15, 255] and image[2, 2].tolist() == [30, 45, 15, 0]
