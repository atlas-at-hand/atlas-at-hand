"""Repository locations. ATLAS_DATA_DIR moves the data directory elsewhere."""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SOURCES_DIR = REPO / "sources"
CONTENT_DIR = REPO / "content"
MIGRATIONS_DIR = REPO / "db" / "migrations"


def data_dir() -> Path:
    """Local stand-in for object storage: raw/, derived/ and web/.

    It holds unlicensed model data, so it is gitignored and never published.
    """
    return Path(os.environ.get("ATLAS_DATA_DIR", REPO / "data"))
