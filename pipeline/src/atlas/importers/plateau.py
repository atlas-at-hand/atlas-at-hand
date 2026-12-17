"""Buildings of Tokyo's 23 wards from PLATEAU, as outlines with their heights (Pacific Spatial Solutions' "Flateau").

PLATEAU, the 3D city models of Japan's Ministry of Land, Infrastructure, Transport and Tourism, holds every building of
the wards with the height measured from the air. Flateau keeps their outlines and attributes as one Parquet file per ward.
Quirks are in the source-import skill.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq
import shapely

from atlas.fetch import Download

SOURCE_ID = "plateau-tokyo-23-wards-2023"
URL = "https://data.source.coop/pacificspatial/flateau/parquet/"
# The provider's md5 where its ETag is one; files sent in parts have none.
FILES = (
    ("13101_chiyoda-ku_2023_building_lod0.parquet", "36ae3d29b48278def7226a1c67188c66"),
    ("13102_chuo-ku_2023_building_lod0.parquet", "27ab00bdf1453786d1e131741b5cee9a"),
    ("13103_minato-ku_2023_building_lod0.parquet", None),
    ("13104_shinjuku-ku_2023_building_lod0.parquet", None),
    ("13105_bunkyo-ku_2023_building_lod0.parquet", None),
    ("13106_taito-ku_2023_building_lod0.parquet", None),
    ("13107_sumida-ku_2023_building_lod0.parquet", None),
    ("13108_koto-ku_2023_building_lod0.parquet", None),
    ("13109_shinagawa-ku_2023_building_lod0.parquet", None),
    ("13110_meguro-ku_2023_building_lod0.parquet", None),
    ("13111_ota-ku_2023_building_lod0.parquet", None),
    ("13112_setagaya-ku_2023_building_lod0.parquet", None),
    ("13113_shibuya-ku_2023_building_lod0.parquet", None),
    ("13114_nakano-ku_2023_building_lod0.parquet", None),
    ("13115_suginami-ku_2023_building_lod0.parquet", None),
    ("13116_toshima-ku_2023_building_lod0.parquet", None),
    ("13117_kita-ku_2023_building_lod0.parquet", None),
    ("13118_arakawa-ku_2023_building_lod0.parquet", None),
    ("13119_itabashi-ku_2023_building_lod0.parquet", None),
    ("13120_nerima-ku_2023_building_lod0.parquet", None),
    ("13121_adachi-ku_2023_building_lod0.parquet", None),
    ("13122_katsushika-ku_2023_building_lod0.parquet", None),
    ("13123_edogawa-ku_2023_building_lod0.parquet", None),
)
DOWNLOADS = [Download(name, URL + name, md5) for name, md5 in FILES]
COLUMNS = ("building_id", "usage", "class", "measured_height", "storeys_above_ground", "GEOM")


@dataclass(frozen=True)
class House:
    id: str
    # In longitude and latitude.
    shape: shapely.Geometry
    # 業務施設, 共同住宅, 住宅 and so on, or None.
    usage: str | None
    # 堅ろう建物 (of concrete or steel), 普通建物 (mostly of wood), and 無壁舎 for roofs without walls.
    kind: str | None
    height: float | None
    floors: int | None


def read(paths: list[Path], box: tuple[float, float, float, float]) -> Iterator[House]:
    """The buildings of some wards whose middle lies in a box of west, south, east and north."""
    west, south, east, north = box
    for path in paths:
        table = pq.read_table(path, columns=[*COLUMNS, "cal_xmin", "cal_xmax", "cal_ymin", "cal_ymax"])
        x = (table.column("cal_xmin").to_numpy() + table.column("cal_xmax").to_numpy()) / 2
        y = (table.column("cal_ymin").to_numpy() + table.column("cal_ymax").to_numpy()) / 2
        inside = (x > west) & (x < east) & (y > south) & (y < north)
        rows = table.filter(inside).to_pylist()
        # The outlines are longitude first, whatever the file's CRS says of its axes.
        shapes = shapely.from_wkb([row["GEOM"] for row in rows])
        for row, shape in zip(rows, shapes, strict=True):
            yield House(row["building_id"], shape, row["usage"], row["class"], row["measured_height"], row["storeys_above_ground"])
