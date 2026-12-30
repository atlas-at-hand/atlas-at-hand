"""The shores of San Francisco Bay and the ocean beside it as the United States Coast Survey and its successors mapped them
between 1850 and 1979 (NOAA National Geodetic Survey, historical shoreline surveys). Each download is one sheet, with its
scan and the vectors of the whole project the sheet belongs to, so one sheet of each project is enough.

The vectors lie in Access databases, which nothing in this project reads. They were read once with the Python package
access-parser, and the outlines that the city needs, simplified, are in content/san_francisco/surveys.yaml.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "noaa-shorelines-san-francisco"
SHEETS = ("T-00314", "T-00395", "T-00398", "T-00399", "T-00400", "T-00415", "T-00433", "T-00663", "T-00664", "T-00665", "T-00687",
          "T-01067", "T-01616", "T-01617", "T-01619", "T-01625B", "T-01629", "T-05920", "T-05922", "TP-00528")
DOWNLOADS = [Download(f"{sheet}.zip", f"https://nsde.ngs.noaa.gov/downloads/{sheet}.zip", None) for sheet in SHEETS]
