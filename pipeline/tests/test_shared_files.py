"""Releases share their files: what publishing sends, where shared.json says the rest lies, and what thinning deletes."""

import datetime as dt
import hashlib
import io
import json
from pathlib import Path

import pytest

from atlas import release as releases
from atlas.release import publish, thin


class Bucket:
    """The few calls of an S3 client that releases use, kept in memory."""

    def __init__(self):
        self.objects: dict[str, tuple[bytes, dt.datetime]] = {}
        self.now = dt.datetime.now(dt.UTC) - dt.timedelta(days=30)

    def put_object(self, Bucket, Key, Body, **_):
        self.now += dt.timedelta(seconds=1)
        self.objects[Key] = (Body, self.now)

    def upload_file(self, path, bucket, key, ExtraArgs):
        self.put_object(bucket, key, Path(path).read_bytes())

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self.objects[Key][0])}

    def head_object(self, Bucket, Key):
        return {"LastModified": self.objects[Key][1]}

    def delete_objects(self, Bucket, Delete):
        assert len(Delete["Objects"]) <= 1000
        for one in Delete["Objects"]:
            del self.objects[one["Key"]]
        return {}

    def get_paginator(self, _):
        return self

    def paginate(self, Bucket, Prefix):
        return [{"Contents": [{"Key": k, "Size": len(body), "LastModified": at}
                              for k, (body, at) in self.objects.items() if k.startswith(Prefix)]}, {}]

    def of(self, release: str) -> set[str]:
        start = f"releases/{release}/"
        return {k.removeprefix(start) for k in self.objects if k.startswith(start)}

    def read(self, release: str, path: str) -> str:
        """A file as the site finds it (web/src/data/shared.ts)."""
        if f"releases/{release}/shared.json" in self.objects:
            shared = json.loads(self.objects[f"releases/{release}/shared.json"][0])
            release = shared["releases"][shared["files"].get(path, shared["folders"][path.rpartition("/")[0]])]
        return self.objects[f"releases/{release}/{path}"][0].decode()


OURS = {"manifest.json", "shared.json"}
FIRST = {"catalogue.json": "same", "rome/index.json": "a", "rome/tiles/1.bin": "1", "rome/tiles/2.bin": "2", "rome/tiles/3.bin": "3"}
SECOND = FIRST | {"rome/tiles/2.bin": "two", "paris/index.json": "p"}
# Back to the first one's tile, and one that moved.
THIRD = SECOND | {"rome/tiles/2.bin": "2", "rome/tiles/4.bin": "3"}


@pytest.fixture
def bucket() -> Bucket:
    return Bucket()


def make(folder: Path, name: str, files: dict[str, str]) -> Path:
    for path, text in files.items():
        (folder / name / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / name / path).write_text(text)
    (folder / name / "manifest.json").write_text(json.dumps({"release": name, "files": {
        path: {"size": len(text), "sha256": hashlib.sha256(text.encode()).hexdigest()} for path, text in files.items()}}))
    return folder / name


def whole(bucket: Bucket, folder: Path, name: str, files: dict[str, str]) -> None:
    """A release from before releases shared files."""
    made = make(folder, name, files)
    for path in [*files, "manifest.json"]:
        bucket.put_object("b", f"releases/{name}/{path}", (made / path).read_bytes())


def test_a_release_sends_only_what_no_earlier_one_holds(bucket, tmp_path):
    for name, files in (("c", FIRST), ("b", SECOND), ("a", THIRD)):
        publish(make(tmp_path, name, files), "b", s3=bucket)
        assert {path: bucket.read(name, path) for path in files} == files
    assert bucket.of("c") == {*FIRST, *OURS}
    assert bucket.of("b") == {"catalogue.json", "rome/tiles/2.bin", "paris/index.json", *OURS}
    assert bucket.of("a") == {"catalogue.json", "rome/tiles/4.bin", *OURS}


def test_a_release_is_never_published_twice(bucket, tmp_path):
    made = make(tmp_path, "a", FIRST)
    publish(made, "b", s3=bucket)
    with pytest.raises(SystemExit, match="published already"):
        publish(made, "b", s3=bucket)


def test_a_file_missing_from_the_bucket_is_sent_again(bucket, tmp_path):
    whole(bucket, tmp_path, "a", FIRST)
    del bucket.objects["releases/a/rome/tiles/1.bin"]
    publish(make(tmp_path, "b", SECOND), "b", s3=bucket)
    assert bucket.read("b", "rome/tiles/1.bin") == "1"


def test_thinning_keeps_every_file_of_every_release_readable(bucket, tmp_path, monkeypatch):
    contents = {"a": FIRST, "b": SECOND, "c": THIRD}
    for name, files in contents.items():
        whole(bucket, tmp_path, name, files)
    publish(make(tmp_path, "d", THIRD), "b", s3=bucket)
    contents["d"] = THIRD

    def all_there():
        return all(bucket.read(name, path) == text for name, files in contents.items() for path, text in files.items())

    # The first run says where the files lie, and deletes none.
    before = set(bucket.objects)
    assert thin("b", "d", "b", delete=True, s3=bucket) == (3, 3, "indexed")
    assert set(bucket.objects) == {*before, "releases/b/shared.json"}
    assert thin("b", "d", "b", s3=bucket)[2] == "found"
    bucket.now = dt.datetime.now(dt.UTC)
    assert thin("c", "d", "b", s3=bucket)[2] == "indexed"
    with pytest.raises(SystemExit, match="a day later"):
        thin("c", "d", "b", delete=True, s3=bucket)

    monkeypatch.setattr(releases, "WAIT", dt.timedelta(days=-1))  # A day has passed.
    for name in ("c", "b", "a"):
        while thin(name, "d", "b", delete=True, s3=bucket)[2] != "deleted":
            pass
        assert all_there()
    assert bucket.of("a") == {*FIRST, *OURS}
    assert bucket.of("b") == {"catalogue.json", "rome/tiles/2.bin", "paris/index.json", *OURS}
    assert bucket.of("c") == {"catalogue.json", "rome/tiles/4.bin", *OURS}


def test_the_live_release_is_not_thinned(bucket, tmp_path):
    whole(bucket, tmp_path, "a", FIRST)
    with pytest.raises(SystemExit, match="is live"):
        thin("a", "a", "b", delete=True, s3=bucket)
    with pytest.raises(SystemExit, match="not published"):
        thin("x", "a", "b", s3=bucket)
