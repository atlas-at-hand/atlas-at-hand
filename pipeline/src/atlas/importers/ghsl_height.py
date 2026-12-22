"""How high the houses of each hectare were in 2018, on average (GHS-BUILT-H R2023A)."""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "ghs-built-h-r2023a"
# The tiles of ghsl_built.py: the one with Cairo, and those of the capitals still to come.
TILES = ("R6_C21", "R5_C28", "R5_C22", "R5_C23", "R3_C21", "R6_C26", "R7_C9", "R5_C31",
         "R4_C20", "R6_C23", "R11_C11", "R3_C20", "R3_C19", "R5_C30", "R5_C18",
         "R7_C29", "R5_C24", "R8_C28", "R4_C21", "R8_C29", "R6_C22",
         "R5_C19", "R5_C20", "R3_C18", "R6_C29", "R6_C30", "R6_C25",
         "R6_C18", "R5_C29", "R7_C18", "R10_C11", "R4_C19", "R7_C28", "R7_C11",
         "R5_C12", "R5_C8", "R6_C10", "R6_C11", "R7_C10", "R12_C22", "R5_C11",
         "R2_C20", "R5_C21")
_SET = "GHS_BUILT_H_ANBH_E2018_GLOBE_R2023A_54009_100"
_BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_H_GLOBE_R2023A"


def name(tile: str) -> str:
    return f"{_SET}_V1_0_{tile}.zip"


DOWNLOADS = [Download(name(tile), f"{_BASE}/{_SET}/V1-0/tiles/{name(tile)}", None) for tile in TILES]
CRS = "ESRI:54009"
# Values are metres. Cells without buildings hold 0, and those without data this.
NODATA = 255
