import numpy as np
import pytest

from atlas.derivations import reservoirs
from atlas.derivations.landscape import is_water
from atlas.fetch import load_lock, raw_path
from atlas.importers import dams
from atlas.importers.dams import Reservoir
from atlas.paths import SOURCES_DIR, data_dir


def lake(west=10.0, south=20.0, size=5.0, **fields) -> Reservoir:
    ring = np.array([(west, south), (west, south + size), (west + size, south + size), (west + size, south), (west, south)])
    return Reservoir(**{"name": "", "country": "Egypt", "year": 1970, "area_km2": 5000.0, "dam_height": 111.0,
                        "natural_lake": False, "rings": (ring,)} | fields)


def test_natural_lakes_and_old_tanks_stay():
    kept = [lake(natural_lake=True), lake(dam_height=6), lake(name="Cedar"), lake(year=386), lake(area_km2=1),
            lake(dam_height=None, country="Sweden"), lake(dam_height=None, year=None), lake(year=2013)]
    assert reservoirs.flooded(kept) == []


def test_natural_lakes_with_a_regulating_dam_stay():
    assert reservoirs.flooded([lake(name=name, dam_height=59.0, year=1939) for name in ("Flathead Lake", "Lake Chelan", "Storuman")]) == []
    assert len(reservoirs.flooded([lake(name="Lake Mead", dam_height=223.0, year=1935)])) == 1


@pytest.mark.skipif(load_lock(SOURCES_DIR, dams.SOURCE_ID) is None or not data_dir().exists(), reason="the dams are not fetched")
def test_the_large_natural_lakes_stay():
    lock = load_lock(SOURCES_DIR, dams.SOURCE_ID)
    path = raw_path(data_dir(), lock.get(dams.FILE).sha256)
    if not path.exists():
        pytest.skip("the dams are not fetched")
    found = {r.name for r, _ in reservoirs.flooded(dams.read(path))}
    assert not found & (reservoirs.NATURAL | {"Lake Victoria", "Ontario", "Baikal", "Lake Onega", "Vanern", "Saimaa", "Lake Winnipeg"})
    assert {"Lake Nasser", "Kariba", "Volta"} <= found


def test_the_opacity_tells_when_a_dam_was_built():
    found = reservoirs.flooded([lake(year=year) for year in (1890, 1932, 1970, None)])
    assert [short for _, short in found] == [reservoirs.SHORT[year] for year in (1900, 1950, 2004, 2004)]


def test_each_date_shows_the_dams_built_by_then():
    assert reservoirs.window(1850) is None and reservoirs.window(-3000) is None
    short = reservoirs.SHORT
    for year, shown in ((1900, {short[1900]}), (1950, {short[1900], short[1950]}), (2004, set(short.values()))):
        none, whole = reservoirs.window(year)
        assert {s for s in short.values() if s >= whole} == shown
        assert not any(none < s < whole for s in short.values())


def test_land_takes_the_place_of_a_reservoir_and_other_water_stays():
    sand, water = (180, 150, 100), (10, 25, 60)
    picture = np.full((720, 1440, 3), sand, np.uint8)
    # A reservoir, and a natural lake well away from it.
    row, column = int((90 - 22.5) * 4), int((12.5 + 180) * 4)
    picture[row - 8 : row + 8, column - 8 : column + 8] = water
    picture[100:110, 100:110] = water
    out, short = reservoirs.take_out(picture, is_water, reservoirs.flooded([lake()]))
    np.testing.assert_allclose(out[row, column], sand, atol=2)
    # All of the outline is water, also where the picture shows mud. The outline has 20 pixels a side.
    assert short[row, column] == round(reservoirs.SHORT[2004] * 255) and (short > 0).sum() == 20 * 20
    assert tuple(out[105, 105]) == water and short[105, 105] == 0


def test_the_whole_database_is_read():
    path = raw_path(data_dir(), load_lock(SOURCES_DIR, dams.SOURCE_ID).get(dams.FILE).sha256)
    if not path.exists():
        pytest.skip(f"{dams.SOURCE_ID} is not fetched")
    found = dams.read(path)
    nasser = next(r for r in found if r.name == "Lake Nasser")
    assert nasser.year == 1970 and nasser.dam_height == 111 and not nasser.natural_lake
    assert all(20 < y < 25 and 30 < x < 34 for ring in nasser.rings for x, y in ring)
    assert next(r for r in found if r.name == "Lake Victoria").natural_lake
    every = np.concatenate([ring for r in found for ring in r.rings])
    assert np.abs(every[:, 0]).max() <= 180 and np.abs(every[:, 1]).max() <= 90
    names = {r.name for r, _ in reservoirs.flooded(found)}
    assert {"Lake Nasser", "Volta", "Kariba"} <= names and not {"Lake Victoria", "Moosehead Lake", "Cedar"} & names
