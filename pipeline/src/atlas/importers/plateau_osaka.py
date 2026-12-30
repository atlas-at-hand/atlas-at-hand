"""Buildings of the cities of Osaka and Sakai from PLATEAU, as outlines with their heights (Pacific Spatial Solutions' "Flateau").

PLATEAU, the 3D city models of Japan's Ministry of Land, Infrastructure, Transport and Tourism, holds every building of the
two cities with its height measured from the air. Flateau keeps their outlines and attributes as one Parquet file per
city, in the form that plateau.py reads for Tokyo. Quirks are in the source-import skill.
"""

from __future__ import annotations

from atlas.fetch import Download
from atlas.importers.plateau import URL

SOURCE_ID = "plateau-osaka-sakai-2022"
FILES = ("27100_osaka-shi_2022_building_lod0.parquet", "27140_sakai-shi_2022_building_lod0.parquet")
# The provider sent both in parts, whose ETag is no md5.
DOWNLOADS = [Download(name, URL + name, None) for name in FILES]
