"""The Baltic around the land that rises out of it."""

import json

import numpy as np
import pytest
import rasterio
import rasterio.transform
import rasterio.warp
import shapely

from atlas.derivations import shore_maps, shore_maps_baltic, shores
from atlas.importers import nls_finland_dem as finland
from atlas.importers import sgu_shore_displacement as sgu

PLACES = {name: np.array(sgu.PLACES[[place[:2] for place in sgu.PLACES].index(at)][2:], float) for name, at in
          {"Stockholm": (17.99, 59.18), "Umeå": (20.41, 63.79), "Vaasa": (21.55, 63.09)}.items()}


def level(place: str, year: int) -> float:
    return float(sgu.level(*PLACES[place], 1950 - year))


def test_the_curves_are_those_of_the_report():
    # Its figure 6 has Stockholm's water some 110 metres higher 10,500 years before 1950, and all curves end at 0.
    assert level("Stockholm", -8550) == pytest.approx(110, abs=4)
    assert all(level(place, 1950) == pytest.approx(0, abs=0.02) for place in PLACES)
    # The land rises faster in the north, and at Umeå by some 8 millimetres a year in the last centuries.
    assert level("Umeå", 1000) > level("Vaasa", 1000) > level("Stockholm", 1000) > 4
    assert (level("Umeå", 1600) - level("Umeå", 1900)) / 300 == pytest.approx(0.0085, abs=0.001)
    # The Ancylus Lake stood higher than the ocean, whose water had stood lower against the land 250 years before.
    assert level("Stockholm", -8250) > level("Stockholm", -8450)


def test_every_map_has_its_year():
    assert shore_maps_baltic.YEARS["baltic-1200"] == 1200 and shore_maps_baltic.YEARS["baltic-500bce"] == -499
    assert set(shore_maps_baltic.YEARS) <= set(shore_maps.MAPS)
    for region in shores.regions():
        for coast in region.coasts:
            if coast.map and coast.map.startswith("baltic-"):
                assert shore_maps_baltic.YEARS[coast.map] == coast.year


@pytest.fixture
def made_up(tmp_path, monkeypatch):
    """A Swedish shore that moves east by the same way every age, and Finnish ground that rises to the east."""
    monkeypatch.setattr(shore_maps_baltic, "_KEPT", {})
    monkeypatch.setattr(sgu, "AGES", (100, 1000, 2000))
    monkeypatch.setattr(shore_maps_baltic, "raw_path", lambda _data, name: tmp_path / name)

    class Lock:
        files = [type("File", (), {"sha256": "sheet.tif"})]

        def get(self, name):
            return type("File", (), {"sha256": name})

    monkeypatch.setattr(shore_maps_baltic, "load_lock", lambda *_: Lock())
    for box in sgu.BOXES:
        for age, shore in ((100, 19.9), (1000, 19.8), (2000, 19.7)):
            areas = [{"geometry": shapely.geometry.mapping(shapely.box(shore, 62, 21, 65))}]
            (tmp_path / sgu.name(age, box)).write_text(json.dumps({"features": areas}))
    (west,), (north,) = rasterio.warp.transform("EPSG:4326", finland.CRS, [21.6], [63.5])
    # A slope of a metre in a kilometre from a shore at the sheet's edge, with a hollow in it that the sea never reached.
    heights = np.tile(np.arange(3000, dtype=np.float32) / 100, (1000, 1))
    heights[400:500, 2400:2500] = 1
    with rasterio.open(tmp_path / "sheet.tif", "w", driver="GTiff", width=3000, height=1000, count=1, dtype="float32", crs=finland.CRS, nodata=-9999,
                       transform=rasterio.transform.from_origin(west, north, 10, 10)) as file:
        file.write(heights, 1)


def test_the_land_rises_out_of_the_sea(made_up):
    # Sweden with the two older shores, and Finland.
    grid = shores.Grid((19.6, 63.38, 22.2, 63.5))
    water = {year: shore_maps_baltic.read(year, grid, shapely.box(21.95, 63.44, 21.97, 63.45)) for year in (-50, 500, 950, 1850)}

    def shore(year: int, first: float, last: float, row: int = 60) -> float:
        """The longitude between two others where the water of a row begins or ends."""
        longitude = grid.box[0] + (np.arange(water[year].shape[1]) + 0.5) / (shores.PARTS * shores.FINER)
        here = (longitude > first) & (longitude < last)
        return float(longitude[here][np.flatnonzero(np.diff(water[year][row][here].astype(int)))[0]])

    # The years of SGU's maps have its shores, and a year between them one that lies between.
    assert [shore(year, 19.6, 20) for year in (-50, 950, 1850)] == pytest.approx([19.7, 19.8, 19.9], abs=0.003)
    assert 19.72 < shore(500, 19.6, 20) < 19.78
    # Water 8 metres higher than today reaches some 8 kilometres up the Finnish slope. The hollow behind stays dry.
    risen = float(sgu.level(*PLACES["Vaasa"], 1000) - sgu.level(*PLACES["Vaasa"], -50))
    assert (shore(950, 21.65, 21.9) - 21.6) * 111.2 * np.cos(np.radians(63.45)) == pytest.approx(risen, abs=1.2)
    hollow = shapely.box(22.09, 63.45, 22.10, 63.46)
    assert not (water[950] & grid.mask(hollow)).any()
    # Today's lake shows in every year.
    assert all(found[grid.mask(shapely.box(21.955, 63.442, 21.965, 63.448))].all() for found in water.values())


def test_specks_are_left_out():
    grid = shores.Grid((20, 63, 20.4, 63.2))
    water = np.zeros(grid.fine_shape, bool)
    water[:, 150:] = True
    without = water.copy()
    water[20:22, 20:22], water[20:22, 200:202] = True, False
    assert (shore_maps_baltic._without_specks(water, grid) == without).all()


def test_the_finnish_sheets_are_read_coarsely(tmp_path):
    path = tmp_path / "sheet.tif"
    heights = np.arange(100, dtype=np.float32).reshape(10, 10)
    heights[:5, :5] = -9999
    with rasterio.open(path, "w", driver="GTiff", width=10, height=10, count=1, dtype="float32", crs=finland.CRS, nodata=-9999,
                       transform=rasterio.transform.from_origin(200_000, 7_000_000, 10, 10)) as file:
        file.write(heights, 1)
    found, corner = finland.coarse(path, 5)
    assert np.isnan(found[0, 0]) and found[1, 1] == pytest.approx(77) and corner.a == 50 and (corner.c, corner.f) == (200_000, 7_000_000)
