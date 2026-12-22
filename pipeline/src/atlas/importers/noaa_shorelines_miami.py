"""The shores of Biscayne Bay as the United States Coast and Geodetic Survey mapped them in 1913, 1927 to 1928, 1935, 1945
to 1947 and 1971 to 1975 (NOAA National Geodetic Survey, historical shoreline surveys). Each download is one sheet, with
its scan and the vectors of the whole project the sheet belongs to.

The vectors lie in an Access database, which nothing in this project reads. They were read once with the Python package
access-parser, and the outlines that the city needs, simplified, are in content/miami/surveys.yaml.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "noaa-shorelines-miami"
SHEETS = ("T-03375", "T-04528", "T-05627", "T-08596", "TP-00422")
DOWNLOADS = [Download(f"{sheet}.zip", f"https://nsde.ngs.noaa.gov/downloads/{sheet}.zip", None) for sheet in SHEETS]
