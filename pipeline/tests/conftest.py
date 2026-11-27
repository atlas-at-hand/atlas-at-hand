import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def chronology_cases():
    return json.loads((REPO / "shared" / "chronology-cases.json").read_text())
