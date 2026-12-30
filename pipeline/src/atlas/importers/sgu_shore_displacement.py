"""Sweden's shore displacement model (Strandförskjutningsmodell) of the Geological Survey of Sweden (SGU): sea, dammed lakes and ice
every 100 years since 13,500 years before 1950, as areas on a height model of 50 metres.

The whole is a GeoPackage of 6.2 GB. SGU's open interface (OGC API Features) gives the areas of one age that touch a box, so the atlas
asks for those of two boxes. Areas are whole, and reach beyond the box. The answer carries the time of asking, which `_write` leaves
out, so that a second fetch gives the same file.

`PLACES` and `level` are the curves behind the model, from T. Påsse and J. Daniels (2015), Past shore-level and sea-level displacements,
SGU Rapporter och meddelanden 137.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from functools import partial
from pathlib import Path

import numpy as np
import shapely

from atlas.fetch import USER_AGENT, Download

SOURCE_ID = "sgu-shore-displacement-1.0"
SERVICE = "https://api.sgu.se/oppnadata/strandforskjutningsmodell/ogc/features/v1/collections"
# West, south, east and north of what the atlas asks for.
BOXES = {"malaren": (15.0, 58.6, 19.5, 60.6), "bothnia": (17.0, 62.3, 21.2, 64.2)}
# Years before 1950. The product has none for 1100, and gaps of 100 years matter less the older they are.
AGES = (*(age for age in range(100, 3100, 100) if age != 1100), *range(3200, 6200, 200), 6500, 7000, 7500, 8000, 8500, 9000, 9500, 10000, 10200, 10500, 10800, 11000, 11200, 11300)
# The oldest age with water in each box. Before it all lay under the ice.
FIRST = {"malaren": 11300, "bothnia": 10500}
# The classes: 1 is the sea and 2 a lake dammed by ice or, for the Ancylus Lake, by land. Not taken: 4, hollows that the height model
# fills up as lakes, and 5, the ice.
SEA = (1, 2)


def _collection(age: int) -> str:
    return "bp1-900" if age < 1000 else "bp13000-13500" if age >= 13000 else f"bp{age // 1000 * 1000}-{age // 1000 * 1000 + 900}"


def _url(age: int, box: str) -> str:
    asked = {"f": "application/json", "limit": 100_000, "bbox": ",".join(map(str, BOXES[box])), "filter": f"bp='{age}' AND code IN ({','.join(map(str, SEA))})"}
    return f"{SERVICE}/{_collection(age)}/items?{urllib.parse.urlencode(asked)}"


def _write(url: str, target: Path) -> None:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=600) as answer:
        found = json.load(answer)
    if not found["features"] or found["numberMatched"] != len(found["features"]):
        raise ValueError(f"{url}: {len(found['features'])} of {found['numberMatched']} areas")
    areas = sorted(found["features"], key=lambda feature: feature["id"])
    target.write_text(json.dumps({"type": "FeatureCollection", "features": areas}, separators=(",", ":")))


def name(age: int, box: str) -> str:
    return f"{box}-{age}bp.json"


DOWNLOADS = [Download(name(age, box), _url(age, box), None, partial(_write, _url(age, box))) for box in BOXES for age in AGES if age <= FIRST[box]]


def areas(path: Path) -> list[shapely.Geometry]:
    """The sea and the dammed lakes of one age, in longitude and latitude."""
    return shapely.from_geojson([json.dumps(feature["geometry"]) for feature in json.loads(path.read_text())["features"]]).tolist()


# --- the curves

# Longitude and latitude of places with a curve in table 1 of the report (its numbers 31 to 46, 57 to 63 and
# 71 to 76, with its SWEREF 99 TM coordinates turned into degrees), each with its A in metres, T and Be in years.
PLACES = (
    (17.66, 59.17, 150, 11350, 1200),  # Södertälje
    (17.86, 58.74, 135, 11500, 1200),  # Landsort
    (18.91, 59.29, 150, 11400, 1200),  # Grönskär
    (17.99, 59.18, 148, 11350, 1200),  # Stockholm
    (14.93, 59.07, 134, 11350, 1200),  # Närke
    (18.37, 59.58, 152, 11350, 1200),  # Tärnan
    (16.51, 59.37, 151, 11200, 1200),  # Eskilstuna
    (18.15, 60.40, 165, 11250, 1400),  # Forsmark
    (17.05, 60.74, 175, 11100, 1500),  # Gästrikland
    (17.42, 62.54, 213, 10600, 1900),  # Spikarna
    (17.46, 62.21, 202, 10700, 1600),  # Hälsingland
    (18.98, 63.31, 224, 10600, 1900),  # Ångermanland
    (20.41, 63.79, 225, 10600, 2000),  # S Västerbotten
    (21.17, 64.69, 229, 10600, 2000),  # Furugrund
    (20.92, 64.10, 225, 10600, 2000),  # Ratan
    (21.65, 66.00, 192, 10800, 1500),  # Norrbotten
    (25.05, 66.22, 195, 10800, 1200),  # Rovaniemi
    (24.66, 65.69, 206, 10700, 1200),  # Kemi
    (23.04, 63.80, 207, 10600, 1300),  # Kronoby
    (21.87, 62.50, 197, 11000, 1200),  # Lauhanwuori
    (22.42, 61.05, 170, 11400, 1100),  # Olkiluoto
    (19.52, 60.33, 165, 11250, 1400),  # Åland
    (21.49, 60.64, 162, 11500, 1100),  # Turku
    (21.35, 62.34, 201, 11000, 1200),  # Kristinestad
    (21.78, 61.50, 185, 11100, 1200),  # Pori
    (21.47, 61.13, 176, 11400, 1200),  # Rauma
    (21.41, 60.70, 167, 11400, 1200),  # Uusikapunki
    (21.55, 63.09, 218, 10600, 1300),  # Vaasa
    (25.42, 64.95, 206, 10600, 1200),  # Oulu
)
# The height in metres at which land dammed the Ancylus Lake above the sea, by years before 1950, read off figure 3 of the report.
ANCYLUS = ((8900, 0.0), (9000, 3.0), (9300, 7.0), (9500, 10.5), (9800, 13.5), (10200, 17.0), (10500, 0.0))


def level(a: np.ndarray, t: np.ndarray, be: np.ndarray, age: float) -> np.ndarray:
    """Metres that the water stood above the shore of 1950, so many years before it: formulas 3, 4 and 5 of the report, and ANCYLUS."""
    def risen(size: np.ndarray | float, middle: np.ndarray | float, width: np.ndarray | float) -> np.ndarray:
        return 2 / np.pi * size * (np.arctan(middle / width) - np.arctan((middle - age) / width))

    sea = -risen(29, 9200, 1300) - risen(36, 13700, 1350) - 1.5 * np.exp(-0.5 * ((age - 12000) / 5300) ** 2) * np.sin((age - 310) * 0.01) + 0.01
    return risen(a, t, a * 19 + 5000) + risen(a, t, be) + sea + np.interp(age, *zip(*ANCYLUS))
