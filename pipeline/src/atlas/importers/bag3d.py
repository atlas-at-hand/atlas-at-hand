"""Heights and roofs of today's buildings around Amsterdam from the 3D BAG, with their years from the national register.

One GeoPackage per tile of a quadtree, gzipped, in the Dutch grid with NAP heights (EPSG:7415). The table `pand` has a row
per building of the register with its year and the height of the ground, and `lod12_2d` a row per part of its roof with
the heights of its points. Only these columns are read, without the outlines, which OpenStreetMap has too.
"""

from __future__ import annotations

import gzip
import shutil
import sqlite3
import tempfile
from dataclasses import dataclass
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from atlas.fetch import Download, load_lock, raw_path
from atlas.paths import SOURCES_DIR

SOURCE_ID = "3dbag-2025.09.03"
VERSION = "v20250903"
# The tiles that touch 13 km around the Dam, from the release's tile_index.fgb.
TILES = (
    "8-480-768", "6-480-736", "7-480-720", "7-480-704", "7-480-688", "7-480-672", "8-480-664", "7-448-656",
    "9-448-672", "8-440-672", "9-448-676", "9-452-676", "9-452-672", "8-456-672", "8-464-664", "8-472-664",
    "7-464-672", "9-464-688", "9-468-688", "10-468-692", "10-468-694", "9-464-692", "8-464-696", "10-470-694",
    "10-470-692", "8-472-688", "8-472-696", "7-464-704", "9-452-700", "9-452-704", "9-452-708", "8-456-704",
    "8-456-712", "8-448-712", "9-444-712", "9-444-716", "9-440-716", "9-440-712", "9-440-708", "9-440-704",
    "9-444-708", "9-448-708", "9-448-704", "9-444-704", "9-448-700", "9-444-700", "9-440-700", "9-440-696",
    "8-440-688", "9-448-692", "9-444-696", "9-448-696", "9-452-696", "8-456-696", "8-456-688", "9-452-692",
    "9-452-688", "8-456-680", "8-448-680", "9-448-688", "8-440-680", "9-436-680", "9-436-684", "9-432-684",
    "8-424-680", "9-420-680", "9-420-684", "9-420-688", "9-424-688", "9-428-688", "9-428-692", "9-424-692",
    "10-420-692", "10-420-694", "10-422-694", "10-422-692", "9-420-696", "8-424-696", "8-432-688", "8-432-696",
    "9-432-704", "10-432-708", "10-434-708", "9-436-704", "9-436-708", "9-436-712", "9-436-716", "10-432-716",
    "10-434-716", "10-434-718", "10-432-718", "10-430-718", "10-430-716", "10-430-714", "10-430-712", "10-432-714",
    "10-434-714", "10-434-712", "10-432-712", "10-434-710", "10-432-710", "10-426-712", "10-426-714", "10-428-712",
    "10-428-714", "10-428-716", "10-428-718", "10-426-718", "10-426-716", "10-422-716", "10-424-716", "10-424-718",
    "10-422-718", "10-420-718", "10-420-716", "10-420-714", "10-420-712", "10-422-714", "10-424-714", "10-424-712",
    "10-422-712", "9-420-708", "9-420-704", "9-424-708", "9-428-708", "9-428-704", "9-424-704", "9-420-700",
    "9-416-700", "9-412-704", "9-412-708", "9-416-704", "9-416-708", "9-416-712", "9-416-716", "9-412-716",
    "9-412-712", "9-404-712", "9-408-712", "9-408-716", "9-404-716", "9-400-716", "9-400-712", "9-400-708",
    "9-400-704", "9-404-708", "9-408-708", "9-408-704", "9-404-704", "7-400-688", "9-416-696", "9-416-692",
    "9-412-684", "9-416-688", "9-416-684", "9-416-680", "9-412-680", "9-408-680", "9-408-684", "8-400-680",
    "9-400-676", "9-404-676", "9-408-676", "9-404-672", "9-408-672", "9-400-672", "8-400-664", "9-408-664",
    "9-408-668", "9-412-668", "9-412-664", "9-412-672", "9-412-676", "8-416-672", "8-424-672", "8-432-672",
    "7-432-656", "7-416-656", "8-392-664", "9-396-672", "9-396-676", "9-392-676", "9-392-672", "8-384-672",
    "8-384-664", "8-376-664", "8-376-672", "8-376-712", "8-376-704", "8-376-680", "9-376-688", "9-376-692",
    "8-376-696", "9-380-692", "9-380-688", "8-384-680", "8-392-680", "7-384-688", "9-396-704", "9-396-708",
    "9-392-704", "9-392-708", "8-384-704", "8-384-712", "8-392-712", "8-392-720", "9-388-720", "9-384-720",
    "9-384-724", "9-388-724", "8-384-728", "8-392-728", "7-384-736", "8-392-752", "8-384-752", "8-376-744",
    "7-368-752", "8-376-736", "8-376-728", "8-376-720", "8-376-768", "8-384-768", "8-384-760", "9-392-768",
    "8-392-760", "9-396-768", "9-396-772", "10-392-774", "10-392-772", "10-394-772", "10-394-774", "7-416-768",
    "8-432-768", "8-424-760", "8-416-760", "9-412-760", "9-412-764", "8-408-768", "9-404-772", "9-400-772",
    "9-400-768", "9-400-764", "9-404-768", "9-408-764", "9-404-764", "9-408-760", "9-404-760", "9-400-760",
    "9-400-756", "9-400-752", "9-404-752", "9-408-752", "9-404-756", "9-408-756", "9-412-756", "8-416-752",
    "10-414-750", "10-412-750", "10-414-752", "10-414-754", "10-412-754", "10-412-752", "9-412-744", "10-412-748",
    "10-414-748", "9-416-748", "9-416-744", "9-408-744", "9-408-748", "8-400-744", "8-400-736", "8-400-728",
    "9-400-724", "9-400-720", "9-404-720", "9-408-720", "9-408-724", "9-404-724", "9-412-724", "9-412-720",
    "9-416-720", "9-416-724", "8-416-728", "8-408-728", "8-408-736", "8-416-736", "9-424-736", "9-428-736",
    "9-424-732", "9-428-732", "9-420-724", "9-420-720", "10-424-720", "10-424-722", "10-426-722", "10-426-720",
    "10-428-720", "10-428-722", "10-428-724", "10-428-726", "9-424-724", "9-424-728", "9-428-728", "9-432-728",
    "9-432-724", "10-430-726", "10-430-724", "10-430-722", "10-430-720", "10-432-720", "10-434-720", "10-434-722",
    "10-432-722", "9-436-720", "9-436-724", "9-436-728", "9-436-732", "9-432-732", "9-432-736", "9-436-736",
    "9-436-740", "9-436-744", "9-436-748", "9-432-744", "9-432-748", "9-432-740", "9-428-740", "9-424-740",
    "9-420-744", "9-420-748", "9-424-748", "9-424-744", "9-428-744", "9-428-748", "8-424-752", "7-432-752",
    "7-448-752", "7-448-736", "8-440-744", "8-440-736", "9-444-732", "9-440-732", "9-440-728", "9-440-724",
    "9-440-720", "9-444-720", "9-444-724", "9-444-728", "7-448-720", "7-464-720", "7-464-736", "9-468-752",
    "9-464-752", "9-464-756", "9-468-756", "8-472-752", "8-472-760", "8-472-768", "8-464-768", "8-464-760",
    "9-452-768", "9-440-768", "9-444-768", "9-448-768", "9-448-772", "9-444-772", "9-440-772", "9-452-772",
    "8-456-768"
)
DOWNLOADS = [Download(f"{t}.gpkg.gz", f"https://3dbag.fsn1.your-objectstorage.com/{VERSION}/tiles/{t.replace('-', '/')}/{t}.gpkg.gz", None) for t in TILES]


@dataclass(frozen=True)
class Measured:
    """What the 3D BAG says of a building: heights above NAP of its ground, its top and its roof's 70th percentile."""

    ground: float
    top: float
    eaves: float
    # "slanted", "horizontal", "multiple horizontal", or what the 3D BAG says where it found no planes.
    roof: str


# A roof's top above its 70th percentile, at most, so that chimneys and masts do not count.
RIDGE = 8.0


def _tile(path: str) -> list[tuple]:
    with tempfile.NamedTemporaryFile(suffix=".gpkg") as plain:
        with gzip.open(path) as packed:
            shutil.copyfileobj(packed, plain)
        plain.flush()
        db = sqlite3.connect(plain.name)
        try:
            buildings = {name: (ground, roof or "") for name, ground, roof in db.execute("SELECT identificatie, b3_h_maaiveld, b3_dak_type FROM pand")}
            parts: dict[str, list] = {}
            for name, p70, high in db.execute("SELECT identificatie, b3_h_70p, b3_h_max FROM lod12_2d"):
                if p70 is not None:
                    parts.setdefault(name, []).append((p70, high if high is not None else p70))
        finally:
            db.close()
    out = []
    for name, found in parts.items():
        ground, roof = buildings.get(name, (None, ""))
        if ground is None:
            continue
        eaves = max(p for p, _ in found)
        top = eaves if roof != "slanted" else min(max(h for _, h in found), eaves + RIDGE)
        out.append((name, float(ground), float(top), float(eaves), roof))
    return out


def measured(data_dir: Path) -> dict[str, Measured]:
    """Every building's ground, top and the 70th percentile of its roof, in metres above NAP, by its number in the
    register. Reading the tiles takes a while, so the numbers are kept in data/derived."""
    lock = load_lock(SOURCES_DIR, SOURCE_ID)
    if lock is None:
        raise SystemExit(f"run `atlas fetch {SOURCE_ID}` first")
    kept = data_dir / "derived" / f"amsterdam-3dbag-{VERSION}.npz"
    if not kept.exists():
        paths = [str(raw_path(data_dir, lock.get(d.name).sha256)) for d in DOWNLOADS]
        with ProcessPoolExecutor(32) as pool:
            rows = [r for found in pool.map(_tile, paths) for r in found]
        kept.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(kept, name=np.array([r[0] for r in rows]), numbers=np.array([r[1:4] for r in rows], float),
                            roof=np.array([r[4] for r in rows]))
    with np.load(kept) as data:
        return {str(n): Measured(*v.tolist(), str(r)) for n, v, r in zip(data["name"], data["numbers"], data["roof"], strict=True)}
