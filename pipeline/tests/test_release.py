"""The gates a release passes before it is published, run on a copy of the small GL case."""

import json
import shutil
from pathlib import Path

import pytest

from atlas.paths import REPO
from atlas.release import check
from atlas.sources import load_sources

CASE = REPO / "shared" / "gl-case"


@pytest.fixture
def release(tmp_path: Path) -> Path:
    copy = tmp_path / "2026-12-17"
    shutil.copytree(CASE, copy)
    (copy / "expected.json").unlink()  # What the GL check expects, not part of a release.
    return copy


@pytest.fixture
def records() -> dict:
    """The sources' records, with the case's made-up sources as reviewed records that may be published."""
    real = {r.id: r for r in load_sources()}
    return real | {s: real["gebco-2026"].model_copy(update={"id": s}) for s in ("test", "made-up-world")}


def test_a_whole_release_passes(release, records):
    assert check(release, records) == []


def test_sources_without_a_record_stop_it(release):
    assert any("made-up-world, which has no record" in p for p in check(release, {}))


def test_an_entry_that_may_not_be_published_stops_it(release, records):
    path = next((release / "products").glob("*.json"))
    product = json.loads(path.read_text())
    product["publishable"] = False
    path.write_text(json.dumps(product))
    catalogue = json.loads((release / "catalogue.json").read_text())
    catalogue["products"] = [product if p["id"] == product["id"] else p for p in catalogue["products"]]
    (release / "catalogue.json").write_text(json.dumps(catalogue))
    assert check(release, records) == [f"Product {product['id']} is not publishable"]


def test_leftovers_links_and_missing_files_stop_it(release, records):
    (release / "old-model").mkdir()
    (release / "rome" / "secret.json").symlink_to(REPO / "README.md")
    catalogue = json.loads((release / "catalogue.json").read_text())
    missing = catalogue["products"][0]["snapshots"][0]["grid"]
    (release / missing).unlink()
    assert sorted(check(release, records)) == sorted([
        "old-model belongs to nothing in the catalogue",
        "rome/secret.json is a link",
        f"the catalogue names {missing}, which is missing",
    ])
