"""Buildings of a city from Overture Maps, where OpenStreetMap alone is thin.

Overture joins OpenStreetMap with outlines that Microsoft, Google and others found in pictures from the air. Its files
hold the whole world, so fetching asks the bucket for one city's box and stores only that, as one Parquet file.

To add a city, give it a line in AREAS and a source record like sources/overture-cairo-2026.yaml. `atlas fetch` prints
which datasets the outlines come from and under which licences, and the record must name them all. Overture deletes a
release after about two months, so take the newest one, and keep the older cities' releases as they are. Quirks are in
the source-import skill.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from math import cos, radians
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import shapely
from pyarrow import fs

from atlas.fetch import Download

BUCKET, REGION = "overturemaps-us-west-2", "us-west-2"
FILE = "buildings.parquet"
# Kept as delivered. Of `sources` only the dataset, the licence and the record number of the outline are kept.
COLUMNS = ("id", "geometry", "height", "num_floors", "subtype", "class", "has_parts", "is_underground", "roof_shape")


@dataclass(frozen=True)
class Area:
    """A box around the middle of a city, and the release it is cut from."""

    lat: float
    lon: float
    release: str
    # From the middle to each side, in kilometres: a little more than half the city's ground (city/place.py).
    reach: float = 14.0

    @property
    def box(self) -> tuple[float, float, float, float]:
        """West, south, east and north."""
        up = self.reach / 111.19
        side = up / cos(radians(self.lat))
        return tuple(round(v, 4) for v in (self.lon - side, self.lat - up, self.lon + side, self.lat + up))


AREAS = {
    "overture-cairo-2026": Area(30.0340, 31.2430, "2026-12-16.0"),
    "overture-athens-2026": Area(37.9715, 23.7260, "2026-12-16.0"),
    "overture-baghdad-2026": Area(33.3400, 44.3900, "2026-12-16.0"),
    "overture-beijing-2026": Area(39.9120, 116.3800, "2026-12-16.0"),
    "overture-mexico-city-2026": Area(19.4330, -99.1330, "2026-12-16.0"),
    "overture-delhi-2026": Area(28.6100, 77.2200, "2026-12-16.0"),
    "overture-xian-2026": Area(34.2750, 108.9300, "2026-12-16.0"),
    "overture-cusco-2026": Area(-13.5167, -71.9787, "2026-12-16.0"),
    "overture-damascus-2026": Area(33.5110, 36.3050, "2026-12-16.0"),
    "overture-seoul-2026": Area(37.5650, 127.0150, "2026-12-16.0"),
    "overture-lisbon-2026": Area(38.7120, -9.1400, "2026-12-16.0"),
    "overture-fez-2026": Area(34.0600, -4.9850, "2026-12-16.0"),
    "overture-hanoi-2026": Area(21.0350, 105.8470, "2026-12-16.0"),
    "overture-bangkok-2026": Area(13.7500, 100.5000, "2026-12-16.0"),
    "overture-samarkand-2026": Area(39.6620, 66.9760, "2026-12-16.0"),
    "overture-gyeongju-2026": Area(35.8310, 129.2330, "2026-12-16.0"),
    "overture-jerusalem-2026": Area(31.7760, 35.2330, "2026-12-16.0"),
    "overture-ayutthaya-2026": Area(14.3480, 100.5660, "2026-12-16.0"),
    "overture-alexandria-2026": Area(31.1980, 29.8980, "2026-12-16.0"),
    "overture-angkor-2026": Area(13.4050, 103.8650, "2026-12-16.0"),
    "overture-tunis-2026": Area(36.8260, 10.2470, "2026-12-16.0"),
    "overture-marrakesh-2026": Area(31.6260, -7.9930, "2026-12-16.0"),
    "overture-nanjing-2026": Area(32.0320, 118.7900, "2026-12-16.0"),
    "overture-lahore-2026": Area(31.5750, 74.3200, "2026-12-16.0"),
    "overture-timbuktu-2026": Area(16.7550, -3.0030, "2026-12-16.0"),
    "overture-agra-2026": Area(27.1840, 78.0300, "2026-12-16.0"),
    "overture-hangzhou-2026": Area(30.2480, 120.1600, "2026-12-16.0"),
    "overture-babylon-2026": Area(32.5400, 44.4240, "2026-12-16.0"),
    "overture-hue-2026": Area(16.4600, 107.5870, "2026-12-16.0"),
    "overture-samarra-2026": Area(34.2600, 43.8550, "2026-12-16.0"),
    "overture-troy-2026": Area(39.9575, 26.2389, "2026-12-16.0"),
    "overture-ephesus-2026": Area(37.9340, 27.3380, "2026-12-16.0"),
    "overture-varanasi-2026": Area(25.3150, 83.0100, "2026-12-16.0"),
    "overture-tikal-2026": Area(17.2220, -89.6230, "2026-12-16.0"),
    "overture-great-zimbabwe-2026": Area(-20.2500, 30.9300, "2026-12-16.0"),
    "overture-chichen-itza-2026": Area(20.6800, -88.5690, "2026-12-16.0"),
    "overture-luoyang-2026": Area(34.6520, 112.5200, "2026-12-16.0"),
    "overture-lima-2026": Area(-12.0520, -77.0450, "2026-12-16.0"),
    "overture-quito-2026": Area(-0.2150, -78.5100, "2026-12-16.0"),
    "overture-chan-chan-2026": Area(-8.1100, -79.0600, "2026-12-16.0"),
    "overture-hattusa-2026": Area(40.0170, 34.6180, "2026-12-16.0"),
    "overture-petra-2026": Area(30.3290, 35.4430, "2026-12-16.0"),
    "overture-kaifeng-2026": Area(34.8000, 114.3500, "2026-12-16.0"),
    "overture-mohenjo-daro-2026": Area(27.3290, 68.1380, "2026-12-16.0"),
    "overture-teotihuacan-2026": Area(19.6880, -98.8480, "2026-12-16.0"),
    "overture-cahokia-2026": Area(38.6500, -90.0900, "2026-12-16.0"),
    "overture-ur-2026": Area(30.9800, 46.1400, "2026-12-16.0"),
    "overture-palmyra-2026": Area(34.5510, 38.2680, "2026-12-16.0"),
    "overture-thebes-2026": Area(25.7180, 32.6290, "2026-12-16.0"),
    "overture-uxmal-2026": Area(20.3450, -89.7530, "2026-12-16.0"),
    "overture-palenque-2026": Area(17.4890, -92.0350, "2026-12-16.0"),
    "overture-bagan-2026": Area(21.1650, 94.8700, "2026-12-16.0"),
    "overture-nineveh-2026": Area(36.3550, 43.1500, "2026-12-16.0"),
    "overture-corinth-2026": Area(37.9130, 22.8980, "2026-12-16.0"),
    "overture-mycenae-2026": Area(37.6500, 22.7600, "2026-12-16.0"),
    "overture-knossos-2026": Area(35.3100, 25.1550, "2026-12-16.0"),
    "overture-merv-2026": Area(37.6600, 62.1800, "2026-12-16.0"),
    "overture-uruk-2026": Area(31.3240, 45.6400, "2026-12-16.0"),
    "overture-antioch-2026": Area(36.2000, 36.1580, "2026-12-16.0"),
    "overture-memphis-2026": Area(29.8350, 31.2250, "2026-12-16.0"),
    "overture-hebron-2026": Area(31.5250, 35.1400, "2026-12-16.0"),
    "overture-monte-alban-2026": Area(17.0450, -96.7400, "2026-12-16.0"),
    "overture-sukhothai-2026": Area(17.0150, 99.7550, "2026-12-16.0"),
    "overture-delphi-2026": Area(38.4600, 22.4700, "2026-12-16.0"),
    "overture-meroe-2026": Area(16.9380, 33.7300, "2026-12-16.0"),
    "overture-caral-2026": Area(-10.8930, -77.5200, "2026-12-16.0"),
    "overture-aksum-2026": Area(14.1300, 38.7200, "2026-12-16.0"),
    "overture-vijayanagara-2026": Area(15.3100, 76.4400, "2026-12-16.0"),
    "overture-pergamon-2026": Area(39.1250, 27.1790, "2026-12-16.0"),
    "overture-shanghai-2026": Area(31.2330, 121.4850, "2026-12-16.0"),
    "overture-seville-2026": Area(37.3860, -5.9920, "2026-12-16.0"),
    "overture-guangzhou-2026": Area(23.1230, 113.2680, "2026-12-16.0"),
    "overture-amarna-2026": Area(27.6750, 30.8800, "2026-12-16.0"),
    "overture-olympia-2026": Area(37.6400, 21.6280, "2026-12-16.0"),
    "overture-jericho-2026": Area(31.8620, 35.4480, "2026-12-16.0"),
    "overture-hong-kong-2026": Area(22.3050, 114.1720, "2026-12-16.0"),
    "overture-volubilis-2026": Area(34.0700, -5.5480, "2026-12-16.0"),
    "overture-el-tajin-2026": Area(20.4540, -97.3860, "2026-12-16.0"),
    "overture-sparta-2026": Area(37.0660, 22.4300, "2026-12-16.0"),
    "overture-abydos-2026": Area(26.2050, 31.9450, "2026-12-16.0"),
}


@dataclass(frozen=True)
class House:
    id: str
    # Longitude and latitude.
    shape: shapely.Geometry
    # In metres, and the number of floors. None where no source knows them, which is most houses.
    height: float | None
    floors: int | None
    # What it is used for, such as "mosque" or "residential", or an empty text.
    use: str
    underground: bool
    # Who drew the outline, and its number there ("w123@4" for a way of OpenStreetMap).
    dataset: str
    record: str


def _folder(release: str) -> str:
    return f"{BUCKET}/release/{release}/theme=buildings/type=building"


def open_release(release: str) -> ds.Dataset:
    bucket = fs.S3FileSystem(anonymous=True, region=REGION)
    if bucket.get_file_info(_folder(release)).type == fs.FileType.NotFound:
        raise SystemExit(f"Overture no longer has release {release}. It keeps each for about two months. Copy the stored file "
                         "from another computer, or choose a newer release and write a new source record.")
    return ds.dataset(_folder(release), filesystem=bucket, format="parquet")


def cut(world: ds.Dataset, area: Area, target: Path) -> None:
    """Writes every building that touches the area's box, in the order of their ids."""
    west, south, east, north = area.box

    def at(side: str) -> pc.Expression:
        return pc.field("bbox", side)

    try:
        found = world.to_table(columns=[*COLUMNS, "sources"],
                               filter=(at("xmin") < east) & (at("xmax") > west) & (at("ymin") < north) & (at("ymax") > south))
    except OSError as error:  # pyarrow's only sign of a lost connection. `atlas fetch` tries again after this one.
        raise ConnectionError(str(error)) from error
    # The first entry without a property is who drew the outline. Others are for single fields, such as a height.
    drawn = [next((s for s in sources if not s["property"]), sources[0]) for sources in found["sources"].to_pylist()]
    found = found.drop_columns(["sources"])
    for name, field in (("dataset", "dataset"), ("licence", "license"), ("record", "record_id")):
        found = found.append_column(name, pa.array([s[field] for s in drawn], pa.string()))
    for (dataset, licence), count in Counter(zip(found["dataset"].to_pylist(), found["licence"].to_pylist())).most_common():
        print(f"{count:>9,} outlines from {dataset} ({licence})")
    pq.write_table(found.sort_by("id"), target, compression="zstd", compression_level=15)


def _download(area: Area) -> Download:
    return Download(FILE, f"s3://{_folder(area.release)}?bbox={','.join(map(str, area.box))}", None,
                    lambda target: cut(open_release(area.release), area, target))


DOWNLOADS = {source_id: [_download(area)] for source_id, area in AREAS.items()}


def read(path: Path) -> Iterator[House]:
    """Every building of a fetched file, a few thousand at a time."""
    for batch in pq.ParquetFile(path).iter_batches(20_000):
        rows = batch.drop_columns(["geometry"]).to_pylist()
        for row, shape in zip(rows, shapely.from_wkb(batch["geometry"].to_numpy(zero_copy_only=False))):
            yield House(row["id"], shape, row["height"], row["num_floors"], row["class"] or row["subtype"] or "", bool(row["is_underground"]),
                        row["dataset"], row["record"] or "")
