"""The water of the Mississippi delta from the maps of the USGS."""

import json

import numpy as np
import rasterio
import rasterio.transform
import shapely

from atlas.derivations import shore_maps, shore_maps_louisiana, shores
from atlas.importers import usgs_louisiana_land as source


def test_a_map_of_the_usgs_becomes_water(tmp_path, monkeypatch):
    # The survey's western half is land and its eastern half water. It ends in the south, and a river runs through the water.
    cells = np.full((60, 60), source.LAND, np.uint8)
    cells[:, 30:] = source.WATER
    cells[40:] = source.OUTSIDE
    survey = tmp_path / "survey.tif"
    west, north, size = 700_000, 3_320_000, 500
    with rasterio.open(survey, "w", driver="GTiff", width=60, height=60, count=1, dtype="uint8", crs=source.CRS,
                       transform=rasterio.transform.from_origin(west, north, size, size)) as file:
        file.write(cells, 1)
    kept = tmp_path / "derived" / "shores" / "mississippi-delta.json"
    kept.parent.mkdir(parents=True)
    river = "MULTILINESTRING ((-90.70 29.0, -90.70 30.1))"
    kept.write_text(json.dumps({"rivers": {name: river for name in shore_maps_louisiana.RIVERS}}))
    monkeypatch.setattr(shore_maps_louisiana, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(shore_maps_louisiana, "raw_path", lambda *_: survey)

    grid = shores.Grid((-90.92, 29.76, -90.64, 29.98))
    today = shapely.box(-90.9, 29.7, -90.8, 29.8)
    water = shore_maps.MAPS["louisiana-1932"](grid, today)

    def wet(lon: float, lat: float) -> bool:
        return bool(water[int((grid.box[3] - lat) * shores.PARTS * shores.FINER), int((lon - grid.box[0]) * shores.PARTS * shores.FINER)])

    assert wet(-90.75, 29.92) and not wet(-90.85, 29.92)
    assert not wet(-90.70, 29.92)
    # Outside the survey it is as today.
    assert wet(-90.85, 29.77) and not wet(-90.72, 29.77)
