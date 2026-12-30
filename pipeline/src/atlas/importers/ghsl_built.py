"""How much of each hectare was built on, every five years since 1975 (GHS-BUILT-S R2023A)."""

from __future__ import annotations

from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "ghs-built-s-r2023a"
EPOCHS = tuple(range(1975, 2021, 5))
# Tiles of 1,000 by 1,000 km, counted from the map's north-west corner.
TILES = ("R5_C21",  # Istanbul, Athens, Knossos, Ephesus, Corinth and Pergamon
         "R6_C21",  # Cairo and Alexandria
         "R5_C28",  # Beijing and Xi'an
         "R5_C22", "R5_C23",  # Baghdad and Damascus
         "R3_C21",  # Moscow and St Petersburg
         "R6_C26",  # Delhi, Kathmandu, Agra and Varanasi
         "R7_C9",  # Mexico City and El Tajín
         "R5_C31",  # Tokyo and Kyoto
         "R4_C20",  # Vienna, Prague, Budapest, Kraków and Venice
         "R6_C23",  # Isfahan and Babylon
         "R11_C11",  # Cusco and Lima
         "R3_C20",  # St Petersburg, Berlin, Stockholm, Warsaw and Vilnius
         "R3_C19",  # Amsterdam, Copenhagen and Bruges
         "R5_C30",  # Seoul and Gyeongju
         "R5_C18",  # Madrid, Lisbon, Fez, Córdoba, Toledo, Granada, Seville and Volubilis
         "R7_C29",  # Hanoi, Hue and Hong Kong
         "R5_C24",  # Samarkand, Bukhara and Herat
         "R8_C28",  # Bangkok and Ayutthaya
         "R4_C21",  # Kyiv
         "R8_C29",  # Angkor
         "R6_C22",  # Jerusalem, Hebron and Jericho
         "R5_C19",  # Tunis
         "R5_C20",  # Naples, Olympia, Sparta and Thessaloniki
         "R3_C18",  # Edinburgh and Dublin
         "R6_C29",  # Nanjing
         "R6_C30",  # Hangzhou and Shanghai
         "R6_C25",  # Lahore
         "R6_C18",  # Marrakesh
         "R5_C29",  # Luoyang and Kaifeng
         "R7_C18",  # Timbuktu
         "R10_C11",  # Quito
         "R4_C19",  # Florence, Bruges, Trier and Marseille
         "R7_C28",  # Mandalay and Bagan
         "R7_C11",  # Havana
         "R5_C12",  # Washington and New York
         "R5_C8",  # Los Angeles
         "R6_C10",  # New Orleans
         "R6_C11",  # Miami
         "R7_C10",  # Tikal, Chichen Itza and Palenque
         "R12_C22",  # Great Zimbabwe
         "R5_C11",  # Cahokia
         "R2_C20")  # Umeå
SIDE, WEST, NORTH = 1_000_000, -18_041_000, 9_000_000
_BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A"


def tile_of(east: float, north: float) -> str:
    """The tile that holds a place, given in CRS."""
    return f"R{int((NORTH - north) // SIDE) + 1}_C{int((east - WEST) // SIDE) + 1}"


def _set(epoch: int) -> str:
    return f"GHS_BUILT_S_E{epoch}_GLOBE_R2023A_54009_100"


def name(epoch: int, tile: str) -> str:
    return f"{_set(epoch)}_V1_0_{tile}.zip"


DOWNLOADS = [Download(name(e, tile), f"{_BASE}/{_set(e)}/V1-0/tiles/{name(e, tile)}", None) for tile in TILES for e in EPOCHS]
CRS = "ESRI:54009"
NODATA = 65535


def raster(path: Path, file: str) -> str:
    """What GDAL opens to read a tile inside its zip file. Values are square metres of buildings per cell."""
    return f"/vsizip/{{{path}}}/{file.removesuffix('.zip')}.tif"
