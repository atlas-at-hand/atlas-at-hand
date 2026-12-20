"""Check a derived release, write its manifest, and publish it. The skill `release` says when and why.

`atlas release <release>` runs the gates on <data>/web/<release>/ and writes manifest.json there. `atlas publish
<release>` uploads the files the manifest names to R2, under releases/<release>/, and checks each file against its
checksum first. A published release is never written again: the web build names the live one (VITE_RELEASE).

Releases share their files. The first published release with a file under a path keeps it, and a later one with the same
file there only says where it lies, in its shared.json, which web/src/data/shared.ts reads. So no release may be deleted
by hand. `atlas thin <release>` takes the copies out of a release that was published whole.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from atlas.catalogue import Catalogue
from atlas.paths import REPO
from atlas.sources import load_sources, publication_blockers

# Folders that hold the parts of the catalogue, not data of their own.
PARTS = {"products", "observations", "vectors"}
# Years outside this span are a mistake, not a date: the atlas begins 26,000 years ago.
YEARS = (-30_000, 2_100)
CONTENT_TYPES = {".json": "application/json", ".webp": "image/webp", ".png": "image/png", ".tif": "image/tiff",
                 ".geojson": "application/geo+json", ".bin": "application/octet-stream",
                 # Compressed tiles for the GPU (atlas.compressed), gzipped by the pipeline, not by the server.
                 ".gz": "application/gzip"}


def referenced(catalogue: Catalogue) -> set[str]:
    """Every path the catalogue names, relative to the release."""
    paths: set[str] = set()
    for product in catalogue.products:
        for snapshot in product.snapshots:
            paths.update(p for p in (snapshot.grid, snapshot.wild, snapshot.values, snapshot.classes) if p)
        paths.update(p for p in (product.terrain, product.picture) if p)
        if product.values:
            paths.update(product.values.base)
    paths.update(o.path for o in catalogue.observations)
    paths.update(v.index for v in catalogue.vectors)
    return paths


def check(release_dir: Path, records: dict | None = None) -> list[str]:
    """What keeps the release from being published, or nothing. `records` are the source records by id, for tests."""
    problems: list[str] = []
    catalogue_path = release_dir / "catalogue.json"
    if not catalogue_path.is_file():
        return [f"{release_dir} has no catalogue.json"]
    catalogue = Catalogue.model_validate_json(catalogue_path.read_text())
    records = records if records is not None else {record.id: record for record in load_sources()}

    entries = [*catalogue.products, *catalogue.observations, *catalogue.vectors]
    for entry in entries:
        name = f"{type(entry).__name__} {entry.id}"
        # Publication: every entry may be published, from a source that has a reviewed record and no blockers.
        if not entry.publishable:
            problems.append(f"{name} is not publishable")
        record = records.get(entry.source_id)
        if record is None:
            problems.append(f"{name} names source {entry.source_id}, which has no record in sources/")
        elif blockers := publication_blockers(record):
            problems.append(f"{name} comes from {entry.source_id}, which is blocked: {'; '.join(blockers)}")
        # Citations: the credit and the citation are there to show.
        if not entry.attribution.strip() or not entry.citation.strip():
            problems.append(f"{name} has no attribution or citation")
    # Dates: astronomical years in the atlas's span, snapshots in order without repeats.
    for product in catalogue.products:
        years = [s.year for s in product.snapshots]
        if years != sorted(set(years)):
            problems.append(f"product {product.id} has snapshots out of order or twice")
        problems += [f"product {product.id} has a snapshot in {y}" for y in years if not YEARS[0] <= y <= YEARS[1]]
    for vectors in catalogue.vectors:
        if not YEARS[0] <= vectors.first_year <= YEARS[1]:
            problems.append(f"vectors {vectors.id} begin in {vectors.first_year}")

    # Every file the catalogue names exists, and every folder of the release belongs to something in the catalogue,
    # so that nothing left over from an earlier derivation is published unseen.
    paths = referenced(catalogue)
    problems += [f"the catalogue names {p}, which is missing" for p in sorted(paths) if not (release_dir / p).is_file()]
    claimed = {p.split("/", 1)[0] for p in paths} | PARTS | {"catalogue.json", "manifest.json"}
    problems += [f"{entry.name} belongs to nothing in the catalogue" for entry in sorted(release_dir.iterdir())
                 if entry.name not in claimed]
    # A link could carry a file from elsewhere on this computer into the release.
    problems += [f"{p.relative_to(release_dir)} is a link" for p in release_dir.rglob("*") if p.is_symlink()]
    return problems


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _commit() -> str:
    """The commit of the code, which must hold every change: a release from uncommitted code cannot be rebuilt."""
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO, capture_output=True,
                           text=True, check=True).stdout.strip()
    if dirty:
        raise SystemExit(f"commit the changes first; a release must name the code that made it:\n{dirty}")
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


def write_manifest(release_dir: Path, previous: str | None) -> dict:
    """Name every file of the release with its size and checksum, the sources and their versions, and the code."""
    catalogue = Catalogue.model_validate_json((release_dir / "catalogue.json").read_text())
    files = sorted(p for p in release_dir.rglob("*") if p.is_file() and p.name != "manifest.json")
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        sums = list(pool.map(_sha256, files))
    records = {record.id: record for record in load_sources()}
    used = sorted({e.source_id for e in (*catalogue.products, *catalogue.observations, *catalogue.vectors)})
    locks = {s: REPO / "sources" / f"{s}.lock.json" for s in used}
    manifest = {
        "release": release_dir.name,
        "previous": previous,
        "created": dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
        "commit": _commit(),
        # The pipeline runs in uv's locked environment, not a Docker image, so the lock file stands for the image.
        "environment": {"uv.lock": _sha256(REPO / "pipeline" / "uv.lock")},
        "sources": {s: {"version": records[s].version, "lock": _sha256(locks[s]) if locks[s].is_file() else None}
                    for s in used},
        "files": {str(p.relative_to(release_dir)): {"size": p.stat().st_size, "sha256": h} for p, h in zip(files, sums)},
    }
    (release_dir / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest


def _bucket():
    """An S3 client for R2. An API token is also an S3 key: its id is the key's id, the SHA-256 of its value the secret."""
    import boto3
    import requests

    token, account = os.environ["CLOUDFLARE_API_TOKEN"], os.environ["CLOUDFLARE_ACCOUNT_ID"]
    verified = requests.get("https://api.cloudflare.com/client/v4/user/tokens/verify",
                            headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
    if not verified.get("success"):
        raise SystemExit(f"Cloudflare does not accept the token: {verified.get('errors')}")
    return boto3.client("s3", endpoint_url=f"https://{account}.r2.cloudflarestorage.com", region_name="auto",
                        aws_access_key_id=verified["result"]["id"],
                        aws_secret_access_key=hashlib.sha256(token.encode()).hexdigest())


# Where a release says which release holds each of its files.
SHARED = "shared.json"
# Read before shared.json is known, so every release has its own.
NEVER_SHARED = {"catalogue.json"}
# A release never changes, so browsers and the CDN may keep its files for a year.
FOREVER = "public, max-age=31536000, immutable"
# Browsers remember for four hours that a release had no shared.json. Its copies stay for a day after it gets one.
WAIT = dt.timedelta(days=1)


def _key(release: str, path: str) -> str:
    return f"releases/{release}/{path}"


def _published(s3, bucket: str) -> tuple[dict[str, int], dict[str, dict]]:
    """Every object of the releases with its size, and the files of each whole release, the first published first."""
    objects: dict[str, int] = {}
    sent: dict[str, dt.datetime] = {}
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="releases/"):
        for o in page.get("Contents", []):
            objects[o["Key"]] = o["Size"]
            parts = o["Key"].split("/")
            if len(parts) == 3 and parts[2] == "manifest.json":
                sent[parts[1]] = o["LastModified"]
    files = {release: json.loads(s3.get_object(Bucket=bucket, Key=_key(release, "manifest.json"))["Body"].read())["files"]
             for release in sorted(sent, key=sent.__getitem__)}
    return objects, files


def holders(files: dict[str, dict], published: dict[str, dict], objects: dict[str, int]) -> dict[str, str]:
    """The first published release that holds each file, of those that one does hold.

    Going by the first that holds it keeps that one safe: `thin` never takes a file from its holder.
    """
    held: dict[str, str] = {}
    for release, theirs in published.items():
        for path, meta in files.items():
            if (path not in held and path not in NEVER_SHARED and theirs.get(path, {}).get("sha256") == meta["sha256"]
                    and objects.get(_key(release, path)) == meta["size"]):
                held[path] = release
    return held


def shared_index(release: str, files: dict[str, dict], held: dict[str, str]) -> dict:
    """What shared.json says: the release that holds most of each folder, by its number, and the files that differ."""
    folders: dict[str, dict[str, str]] = defaultdict(dict)
    for path in files:
        folders[path.rpartition("/")[0]][path] = held.get(path, release)
    releases = sorted({release, *held.values()})
    number = {name: i for i, name in enumerate(releases)}
    most = {folder: Counter(inside.values()).most_common(1)[0][0] for folder, inside in folders.items()}
    return {
        "releases": releases,
        "folders": {folder: number[name] for folder, name in most.items()},
        "files": {path: number[name] for folder, inside in folders.items() for path, name in inside.items()
                  if name != most[folder]},
    }


def _put_index(s3, bucket: str, release: str, files: dict[str, dict], held: dict[str, str]) -> None:
    body = json.dumps(shared_index(release, files, held), separators=(",", ":")).encode()
    s3.put_object(Bucket=bucket, Key=_key(release, SHARED), Body=body, ContentType="application/json", CacheControl=FOREVER)


def publish(release_dir: Path, bucket: str, workers: int = 32, s3=None) -> int:
    """Upload the release under releases/<release>/, but not the files that a published release holds already."""
    manifest = json.loads((release_dir / "manifest.json").read_text())
    release, files = manifest["release"], manifest["files"]
    s3 = s3 or _bucket()
    objects, published = _published(s3, bucket)
    if release in published:
        raise SystemExit(f"{release} is published already; a release is never written again")
    held = holders(files, published, objects)

    def put(item: tuple[str, dict]) -> int:
        relative, meta = item
        path = release_dir / relative
        # Sent already, by a publish that was interrupted.
        if objects.get(_key(release, relative)) == meta["size"]:
            return 0
        if _sha256(path) != meta["sha256"]:
            raise SystemExit(f"{relative} changed after the manifest was written")
        s3.upload_file(str(path), bucket, _key(release, relative), ExtraArgs={
            "ContentType": CONTENT_TYPES.get(path.suffix, "application/octet-stream"), "CacheControl": FOREVER})
        return meta["size"]

    with ThreadPoolExecutor(workers) as pool:
        sent = sum(pool.map(put, [item for item in files.items() if item[0] not in held]))
    _put_index(s3, bucket, release, files, held)
    # The manifest goes last, so that a release with a manifest in the bucket is a whole one.
    s3.upload_file(str(release_dir / "manifest.json"), bucket, _key(release, "manifest.json"),
                   ExtraArgs={"ContentType": "application/json", "CacheControl": FOREVER})
    return sent


def thin(release: str, live: str, bucket: str, delete: bool = False, s3=None) -> tuple[int, int, str]:
    """Take out of a published release the files that an earlier one holds. Gives their number, bytes and what was done.

    The first run writes shared.json and deletes nothing. A run with `delete` a day or more later deletes the copies.
    """
    if release == live:
        raise SystemExit(f"{release} is live; pages open now may read its copies")
    s3 = s3 or _bucket()
    objects, published = _published(s3, bucket)
    if release not in published:
        raise SystemExit(f"{release} is not published")
    files = published[release]
    held = {path: holder for path, holder in holders(files, published, objects).items() if holder != release}
    copies = [_key(release, path) for path in held if _key(release, path) in objects]
    size = sum(objects[key] for key in copies)
    if _key(release, SHARED) not in objects:
        _put_index(s3, bucket, release, files, held)
        return len(copies), size, "indexed"
    if not delete:
        return len(copies), size, "found"
    written = s3.head_object(Bucket=bucket, Key=_key(release, SHARED))["LastModified"]
    if dt.datetime.now(dt.UTC) - written < WAIT:
        raise SystemExit(f"{release} got its {SHARED} at {written:%Y-%m-%d %H:%M} UTC; delete its copies a day later")
    index = json.loads(s3.get_object(Bucket=bucket, Key=_key(release, SHARED))["Body"].read())
    if index != shared_index(release, files, held):
        raise SystemExit(f"{release}/{SHARED} does not say where the files lie now; nothing was deleted")
    for start in range(0, len(copies), 1000):
        answer = s3.delete_objects(Bucket=bucket, Delete={"Objects": [{"Key": key} for key in copies[start:start + 1000]],
                                                          "Quiet": True})
        if answer.get("Errors"):
            raise SystemExit(f"{len(answer['Errors'])} files were not deleted, such as {answer['Errors'][0]}; run it again")
    return len(copies), size, "deleted"
