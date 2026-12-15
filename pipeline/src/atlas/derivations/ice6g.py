"""ICE-6G_C (VM5a) products: ice extent, terrain, coastline, bedrock and ice thickness.

Steps run from `atlas derive ice-6g_c-vm5a-pmip4-10min [--step ...]`. Each slice is a
small grid on the model's own cells. The renderer adds the change since present to
the modern terrain of atlas.terrain_tiles (the anomaly method, see atlas.terrain). Bedrock and thickness need the 1-degree files, the only
ICE-6G_C files with ice thickness.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas import terrain
from atlas.catalogue import LegendEntry, Product, Snapshot, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations.common import (
    COASTLINE_COLOUR,
    DRAWN_METHOD,
    RELIEF_RAMP,
    SHARED,
    THICKNESS_RAMP,
    ka_snapshot,
    product_common,
    publish,
    relief_legend,
    resolution_m,
    run_parallel,
    slice_dir,
    slice_label,
    thickness_legend,
    write_change,
    write_grid,
)
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import ice6g_c, ice6g_c_1deg
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source
from atlas.surface import (
    FLOATING_ICE_COLOUR,
    GROUNDED_ICE_COLOUR,
    SurfaceClass,
    classify,
    to_north_up,
    write_cog,
)
from atlas.terrain_tiles import ICE6G, SUB_ICE, base_paths, index_path

RECONSTRUCTION = "ICE-6G_C (VM5a)"
RECONSTRUCTION_ID = "ice-6g_c"
ATTRIBUTION = "ICE-6G_C (VM5a): Argus et al. 2014; Peltier, Argus and Drummond 2015"
GEBCO_ATTRIBUTION = "GEBCO Compilation Group (2026) GEBCO 2026 Grid"
PLACEMENT = (
    "Longitude values are placed as cell west edges and latitude values as cell centres, as the "
    "file coordinates suggest. The registration is undocumented, so positions are uncertain by up "
    "to half a cell (5 arc-minutes)."
)
SURFACE_CLASSES = (
    ValueClass(value=SurfaceClass.OCEAN, label="Ocean"),
    ValueClass(value=SurfaceClass.LAND, label="Ice-free land"),
    ValueClass(value=SurfaceClass.GROUNDED_ICE, label="Grounded ice"),
    ValueClass(value=SurfaceClass.FLOATING_ICE, label="Floating ice"),
)
EXTENT_METHOD = (
    "Grounded ice where the ice fraction sftgif and the land fraction sftlf are both 100. "
    f"Floating ice where sftgif is 100 and sftlf is 0. Shown at the native 10-arc-minute grid. {PLACEMENT}"
)
EXTENT_LEGEND = (
    LegendEntry(label="Grounded ice", colour=GROUNDED_ICE_COLOUR),
    LegendEntry(label="Floating ice", colour=FLOATING_ICE_COLOUR),
)
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus "
    "ICE-6G_C's Topo at the slice minus Topo at present, interpolated bilinearly from the 10-arc-minute grid. Topo is the "
    "ice surface on grounded ice and the sea floor under floating ice, so the base is GEBCO's "
    "ice-surface grid, except under the model's present-day floating ice, where it is GEBCO's "
    "sub-ice grid. Heights are relative to the slice's sea level. Ice margins and changes "
    "smaller than about 20 km are smoothed by the interpolation, and the model grid's "
    "undocumented registration leaves up to 5 arc-minutes of positional uncertainty in the change. "
    f"Rectangular steps in Antarctica come from the model's own change field. {DRAWN_METHOD}"
)
BEDROCK_METHOD = (
    "Anomaly method: GEBCO_2026's sub-ice grid averaged to 30 arc-seconds (2 arc-minutes in the "
    "inspector), plus the change in ICE-6G_C bedrock since present, interpolated bilinearly from the 1-degree grid. Model "
    "bedrock is Topo minus ice thickness (stgit) where the 1-degree land fraction is at least "
    "50 percent and ice is present, and Topo elsewhere, since Topo is the sea floor under "
    "floating ice. Heights are relative to the slice's sea level. The 1-degree change is "
    "smoother than the terrain layer's 10-arc-minute change, so coastlines on the two layers "
    f"can differ by a few kilometres. {DRAWN_METHOD}"
)
THICKNESS_METHOD = (
    "ICE-6G_C ice thickness (stgit) from the 1-degree files, interpolated bilinearly to the "
    "10-arc-minute grid and shown only where the 10-arc-minute ice mask has ice, so the extent "
    f"matches the ice layer. {PLACEMENT}"
)


def _records(*ids: str) -> list[SourceRecord]:
    return [get_source(i) for i in ids]


def _lock(source_id: str) -> SourceLock:
    lock = load_lock(SOURCES_DIR, source_id)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {source_id} first")
    return lock


def _by_age(lock: SourceLock, slice_age) -> dict[float, object]:
    return {slice_age(f.name): f for f in lock.files}


def _classes(data_dir: Path, sha256: str) -> tuple[np.ndarray, ice6g_c.Slice]:
    data = ice6g_c.read_slice(raw_path(data_dir, sha256))
    classes, _ = to_north_up(classify(data.sftlf, data.sftgif), data.lat, data.lon)
    return classes, data


def _model_bedrock(data: ice6g_c_1deg.Slice) -> np.ndarray:
    grounded = (data.stgit > 0) & (data.sftlf >= 50)
    return np.where(grounded, data.topo - data.stgit, data.topo)


def _surface_grids(sha256: str, label: str, release_dir: Path, tags: dict) -> None:
    out = release_dir / slice_dir(label)
    classes, data = _classes(SHARED["data_dir"], sha256)
    delta, transform = to_north_up(data.topo - SHARED["present"].topo, data.lat, data.lon)
    write_grid(out / "surface.webp", delta, classes)
    write_change(out / "surface-change.tif", delta, transform, tags)
    write_cog(out / "surface-classes.tif", classes, transform, tags)


def _bedrock_grids(one_sha256: str, ten_sha256: str, label: str, release_dir: Path, tags: dict) -> None:
    data_dir, out = SHARED["data_dir"], release_dir / slice_dir(label)
    one = ice6g_c_1deg.read_slice(raw_path(data_dir, one_sha256))
    # These files give longitudes as cell centres; to_north_up takes west edges.
    delta, transform = to_north_up(
        _model_bedrock(one) - SHARED["present_bedrock"], one.lat, one.lon - 180 / len(one.lon))
    write_grid(out / "bedrock.webp", delta, np.zeros_like(delta))
    write_change(out / "bedrock-change.tif", delta, transform, tags)

    classes, data = _classes(data_dir, ten_sha256)
    _, transform = to_north_up(classes, data.lat, data.lon)
    ice = np.isin(classes, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))
    stgit = terrain.interpolate_to_grid(one.stgit, one.lat, one.lon, classes.shape)
    thickness = np.where(ice, np.maximum(stgit, 1.0), 0)
    write_grid(out / "ice-thickness.webp", thickness, classes)
    terrain.write_float_cog(out / "ice-thickness.tif", np.where(ice, thickness, np.nan), transform,
                            tags | {"units": "m"}, "int16")


def _grid_snapshots(record: SourceRecord, ages: list[float], **files: str) -> tuple[Snapshot, ...]:
    epoch = record.conversion_epoch()
    return tuple(
        ka_snapshot(bp_to_astronomical(age, epoch=epoch, unit="ka"), slice_label(age),
                    **{kind: f"{record.id}/{slice_dir(slice_label(age))}/{name}" for kind, name in files.items()})
        for age in ages)


def _grid_tags(record: SourceRecord, age: float, file, **more: str) -> dict:
    return {"source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
            "age": f"{slice_label(age)} ka BP",
            "astronomical_year": str(bp_to_astronomical(age, epoch=record.conversion_epoch(), unit="ka")), **more}


def derive_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Terrain, coastline and ice extent."""
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    files = _by_age(lock, ice6g_c.slice_age)
    release_root = data_dir / "web" / release
    present = ice6g_c.read_slice(raw_path(data_dir, files[0].sha256))
    jobs = [(file.sha256, slice_label(age), release_root / record.id, _grid_tags(record, age, file))
            for age, file in sorted(files.items())]
    run_parallel(_surface_grids, {"data_dir": data_dir, "present": present}, jobs,
                 lambda job: f"grids for {job[1]} ka")

    ages = sorted(files)
    relief = product_common([record, gebco], RECONSTRUCTION, RECONSTRUCTION_ID, f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}",
                            resolution_m(1 / 120))
    relief |= {
        "terrain": index_path(ICE6G),
        "values": Values(quantity="elevation", units="m", base=base_paths(ICE6G), change=True),
        "snapshots": _grid_snapshots(record, ages, grid="surface.webp", values="surface-change.tif"),
    }
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=f"Where the terrain layer crosses 0 m, the sea level of the slice. {TERRAIN_METHOD}",
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),), **relief),
        Product(id=f"{record.id}.ice", layer="ice", variant="extent", method=EXTENT_METHOD, legend=EXTENT_LEGEND,
                values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
                snapshots=_grid_snapshots(record, ages, grid="surface.webp", values="surface-classes.tif"),
                **product_common([record], RECONSTRUCTION, RECONSTRUCTION_ID, ATTRIBUTION, resolution_m(1 / 6),
                                 "reconstruction")),
    ])


def derive_bedrock(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Bedrock and ice thickness. Needs the 1-degree files."""
    one_degree, gebco = get_source(ice6g_c_1deg.SOURCE_ID), get_source(terrain.GEBCO_SOURCE_ID)
    ten, one = _by_age(lock, ice6g_c.slice_age), _by_age(_lock(one_degree.id), ice6g_c_1deg.slice_age)
    if set(one) != set(ten):
        raise RuntimeError("the 1-degree and 10-minute files must cover the same slices")
    release_root = data_dir / "web" / release
    present = ice6g_c_1deg.read_slice(raw_path(data_dir, one[0].sha256))
    jobs = [(one[age].sha256, ten[age].sha256, slice_label(age), release_root / record.id,
             _grid_tags(one_degree, age, one[age], mask_source_file=ten[age].name)) for age in sorted(one)]
    run_parallel(_bedrock_grids, {"data_dir": data_dir, "present_bedrock": _model_bedrock(present)}, jobs,
                 lambda job: f"bedrock and thickness grids for {job[2]} ka")

    ages = sorted(one)
    return publish(release_root, [
        Product(id=f"{record.id}.bedrock", layer="terrain", variant="bedrock", method=BEDROCK_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, terrain=index_path(SUB_ICE),
                values=Values(quantity="elevation", units="m", base=base_paths(SUB_ICE), change=True),
                snapshots=_grid_snapshots(record, ages, grid="bedrock.webp", values="bedrock-change.tif"),
                **product_common([one_degree, record, gebco], RECONSTRUCTION, RECONSTRUCTION_ID,
                                 f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m"),
                snapshots=_grid_snapshots(record, ages, grid="ice-thickness.webp", values="ice-thickness.tif"),
                **product_common([one_degree, record], RECONSTRUCTION, RECONSTRUCTION_ID, ATTRIBUTION, resolution_m(1.0))),
    ])


STEPS = {"surface": derive_surface, "bedrock": derive_bedrock}
