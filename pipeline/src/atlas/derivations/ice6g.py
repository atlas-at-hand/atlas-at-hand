"""ICE-6G_C (VM5a) products: ice extent, terrain, coastline, bedrock and ice thickness.

Steps run from `atlas derive ice-6g_c-vm5a-pmip4-10min [--step ...]`. Terrain and
bedrock add the model's change since present to GEBCO_2026 (the anomaly method,
see atlas.terrain). Bedrock and thickness need the 1-degree files, the only
ICE-6G_C files with ice thickness.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas import terrain
from atlas.catalogue import LegendEntry, Product, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations.common import (
    SHARED,
    ka_snapshot,
    link_into_release,
    product_common,
    publish,
    relief_legend,
    resolution_m,
    run_parallel,
    slice_dir,
    slice_label,
    thickness_legend,
    write_relief_tiles,
    write_thickness_tiles,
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
    write_ice_image,
)

RECONSTRUCTION = "ICE-6G_C (VM5a)"
RECONSTRUCTION_ID = "ice-6g_c"
ATTRIBUTION = "ICE-6G_C (VM5a): Argus et al. 2014; Peltier, Argus and Drummond 2015"
GEBCO_ATTRIBUTION = "GEBCO Compilation Group (2026) GEBCO 2026 Grid"
RELIEF_MAX_LEVEL = 4
THICKNESS_MAX_LEVEL = 3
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
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 2 arc-minutes, plus ICE-6G_C's Topo at the slice "
    "minus Topo at present, interpolated bilinearly from the 10-arc-minute grid. Topo is the "
    "ice surface on grounded ice and the sea floor under floating ice, so the base is GEBCO's "
    "ice-surface grid, except under the model's present-day floating ice, where it is GEBCO's "
    "sub-ice grid. Heights are relative to the slice's sea level. Ice margins and changes "
    "smaller than about 20 km are smoothed by the interpolation, and the model grid's "
    "undocumented registration leaves up to 5 arc-minutes of positional uncertainty in the change. "
    "Rectangular steps in Antarctica come from the model's own change field."
)
BEDROCK_METHOD = (
    "Anomaly method: GEBCO_2026's sub-ice grid averaged to 2 arc-minutes, plus the change in "
    "ICE-6G_C bedrock since present, interpolated bilinearly from the 1-degree grid. Model "
    "bedrock is Topo minus ice thickness (stgit) where the 1-degree land fraction is at least "
    "50 percent and ice is present, and Topo elsewhere, since Topo is the sea floor under "
    "floating ice. Heights are relative to the slice's sea level. The 1-degree change is "
    "smoother than the terrain layer's 10-arc-minute change, so coastlines on the two layers "
    "can differ by a few kilometres."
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


# Surface classes and the ice extent layer.

def derive_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    epoch = record.conversion_epoch()
    release_root = data_dir / "web" / release
    snapshots = []
    for age, file in sorted(_by_age(lock, ice6g_c.slice_age).items()):
        label = slice_label(age)
        year = bp_to_astronomical(age, epoch=epoch, unit="ka")
        data = ice6g_c.read_slice(raw_path(data_dir, file.sha256))
        classes, transform = to_north_up(classify(data.sftlf, data.sftgif), data.lat, data.lon)
        cog = data_dir / "derived" / record.id / f"surface-classes.{label}ka.tif"
        write_cog(cog, classes, transform, {
            "source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
            "age": f"{label} ka BP", "astronomical_year": str(year),
        })
        prefix = f"{record.id}/{slice_dir(label)}"
        link_into_release(cog, release_root / prefix / "surface-classes.tif")
        write_ice_image(classes, release_root / prefix / "ice.png")
        snapshots.append(ka_snapshot(year, label, image=f"{prefix}/ice.png", values=f"{prefix}/surface-classes.tif"))
        print(f"derived surface {file.name} -> {year}")

    product = Product(
        id=f"{record.id}.ice",
        layer="ice",
        variant="extent",
        method=(
            "Grounded ice where the ice fraction sftgif and the land fraction sftlf are both 100. "
            f"Floating ice where sftgif is 100 and sftlf is 0. Shown at the native 10-arc-minute grid. {PLACEMENT}"
        ),
        legend=(
            LegendEntry(label="Grounded ice", colour=GROUNDED_ICE_COLOUR),
            LegendEntry(label="Floating ice", colour=FLOATING_ICE_COLOUR),
        ),
        values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
        snapshots=tuple(snapshots),
        **product_common([record], RECONSTRUCTION, RECONSTRUCTION_ID, ATTRIBUTION, resolution_m(1 / 6),
                         evidence_class="reconstruction"),
    )
    return publish(release_root, [product])


# Terrain (top surface) and coastline.

def _terrain_slice(sha256: str, label: str, release_dir: Path, derived_dir: Path, tags: dict) -> None:
    data = ice6g_c.read_slice(raw_path(SHARED["data_dir"], sha256))
    base, transform = SHARED["base"], SHARED["transform"]
    present = SHARED["present"]
    delta = terrain.interpolate_to_grid(
        data.topo - present.topo, data.lat, terrain.west_edges_to_centres(data.lon), base.shape)
    elevation = (base + delta).astype(np.float32)
    cog = derived_dir / f"terrain.{label}ka.tif"
    terrain.write_float_cog(cog, elevation, transform, tags, "int16")
    out = release_dir / slice_dir(label)
    link_into_release(cog, out / "terrain.tif")
    write_relief_tiles(elevation, transform, out / "terrain", RELIEF_MAX_LEVEL, coastline_dir=out / "coastline")


def derive_terrain(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Terrain and coastline products: GEBCO_2026 plus ICE-6G_C's Topo change since present."""
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    bases = terrain.gebco_bases(_lock(gebco.id), data_dir)
    surface, transform = bases["surface"]
    sub_ice, _ = bases["sub_ice"]
    files = _by_age(lock, ice6g_c.slice_age)
    present_classes, present = _classes(data_dir, files[0].sha256)
    floating = terrain.upsample_nearest(present_classes == SurfaceClass.FLOATING_ICE, surface.shape)
    base = terrain.paleo_elevation(surface, sub_ice, floating, np.zeros_like(surface))

    release_root = data_dir / "web" / release
    release_dir = release_root / record.id
    derived_dir = data_dir / "derived" / record.id
    base_cog = derived_dir / "terrain-base.tif"
    terrain.write_float_cog(base_cog, base, transform, {
        "source_id": gebco.id, "method": "GEBCO_2026 ice surface, sub-ice under ICE-6G_C present-day floating ice",
        "units": "m above mean sea level",
    }, "int16")
    link_into_release(base_cog, release_dir / "terrain-base.tif")

    epoch = record.conversion_epoch()
    jobs, snapshots_terrain, snapshots_coast = [], [], []
    for age, file in sorted(files.items()):
        label = slice_label(age)
        year = bp_to_astronomical(age, epoch=epoch, unit="ka")
        tags = {
            "source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
            "base_source_id": gebco.id, "age": f"{label} ka BP", "astronomical_year": str(year),
            "units": "m above the slice's sea level",
        }
        jobs.append((file.sha256, label, release_dir, derived_dir, tags))
        prefix = f"{record.id}/{slice_dir(label)}"
        snapshots_terrain.append(ka_snapshot(year, label, tiles=f"{prefix}/terrain/{{z}}/{{x}}/{{y}}.webp",
                                             values=f"{prefix}/terrain.tif"))
        snapshots_coast.append(ka_snapshot(year, label, tiles=f"{prefix}/coastline/{{z}}/{{x}}/{{y}}.png",
                                           values=f"{prefix}/terrain.tif"))
    run_parallel(_terrain_slice, {"data_dir": data_dir, "base": base, "transform": transform, "present": present},
                 jobs, lambda job: f"derived terrain {job[1]} ka")

    common = product_common([record, gebco], RECONSTRUCTION, RECONSTRUCTION_ID,
                            f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(terrain.GEBCO_FACTOR / 240))
    common["max_level"] = RELIEF_MAX_LEVEL
    elevation = Values(quantity="elevation", units="m", base=f"{record.id}/terrain-base.tif")
    products = [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(), values=elevation, snapshots=tuple(snapshots_terrain), **common),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=f"Where the terrain layer crosses 0 m, the sea level of the slice. {TERRAIN_METHOD}",
                legend=(LegendEntry(label="Coastline", colour="#1e2a33"),),
                values=elevation, snapshots=tuple(snapshots_coast), **common),
    ]
    return publish(release_root, products, stale_ids=(f"{record.id}.land",))


# Bedrock beneath the ice, and ice thickness.

def _model_bedrock(data: ice6g_c_1deg.Slice) -> np.ndarray:
    grounded = (data.stgit > 0) & (data.sftlf >= 50)
    return np.where(grounded, data.topo - data.stgit, data.topo)


def _bedrock_slice(sha256: str, classes_sha256: str, label: str, release_dir: Path, derived_dir: Path,
                   tags: dict) -> None:
    data_dir = SHARED["data_dir"]
    data = ice6g_c_1deg.read_slice(raw_path(data_dir, sha256))
    base, transform = SHARED["base"], SHARED["transform"]
    delta = terrain.interpolate_to_grid(_model_bedrock(data) - SHARED["present_bedrock"], data.lat, data.lon, base.shape)
    bedrock = (base + delta).astype(np.float32)
    out = release_dir / slice_dir(label)
    cog = derived_dir / f"bedrock.{label}ka.tif"
    terrain.write_float_cog(cog, bedrock, transform, tags, "int16")
    link_into_release(cog, out / "bedrock.tif")
    write_relief_tiles(bedrock, transform, out / "bedrock", RELIEF_MAX_LEVEL)

    classes, class_data = _classes(data_dir, classes_sha256)
    ice = np.isin(classes, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))
    stgit = terrain.interpolate_to_grid(data.stgit, data.lat, data.lon, classes.shape)
    thickness = np.where(ice, np.maximum(stgit, 1.0), np.nan).astype(np.float32)
    _, class_transform = to_north_up(classes, class_data.lat, class_data.lon)
    cog = derived_dir / f"ice-thickness.{label}ka.tif"
    terrain.write_float_cog(cog, thickness, class_transform, tags | {"units": "m"}, "int16")
    link_into_release(cog, out / "ice-thickness.tif")
    write_thickness_tiles(thickness, class_transform, out / "ice-thickness", THICKNESS_MAX_LEVEL)


def derive_bedrock(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Bedrock and ice thickness products from the 1-degree files and GEBCO's sub-ice grid."""
    one_degree = get_source(ice6g_c_1deg.SOURCE_ID)
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    files = _by_age(_lock(one_degree.id), ice6g_c_1deg.slice_age)
    class_files = _by_age(lock, ice6g_c.slice_age)
    if set(files) != set(class_files):
        raise RuntimeError("the 1-degree and 10-minute files must cover the same slices")
    sub_ice, transform = terrain.gebco_bases(_lock(gebco.id), data_dir)["sub_ice"]
    present = ice6g_c_1deg.read_slice(raw_path(data_dir, files[0].sha256))

    release_root = data_dir / "web" / release
    release_dir = release_root / record.id
    derived_dir = data_dir / "derived" / record.id
    base_cog = derived_dir / "bedrock-base.tif"
    terrain.write_float_cog(base_cog, sub_ice, transform, {
        "source_id": gebco.id, "method": "GEBCO_2026 sub-ice grid", "units": "m above mean sea level",
    }, "int16")
    link_into_release(base_cog, release_dir / "bedrock-base.tif")

    epoch = record.conversion_epoch()
    jobs, snapshots_bed, snapshots_thick = [], [], []
    for age, file in sorted(files.items()):
        label = slice_label(age)
        year = bp_to_astronomical(age, epoch=epoch, unit="ka")
        tags = {
            "source_id": one_degree.id, "source_file": file.name, "source_sha256": file.sha256,
            "mask_source_file": class_files[age].name, "base_source_id": gebco.id,
            "age": f"{label} ka BP", "astronomical_year": str(year), "units": "m above the slice's sea level",
        }
        jobs.append((file.sha256, class_files[age].sha256, label, release_dir, derived_dir, tags))
        prefix = f"{record.id}/{slice_dir(label)}"
        snapshots_bed.append(ka_snapshot(year, label, tiles=f"{prefix}/bedrock/{{z}}/{{x}}/{{y}}.webp",
                                         values=f"{prefix}/bedrock.tif"))
        snapshots_thick.append(ka_snapshot(year, label, tiles=f"{prefix}/ice-thickness/{{z}}/{{x}}/{{y}}.png",
                                           values=f"{prefix}/ice-thickness.tif"))
    run_parallel(_bedrock_slice, {"data_dir": data_dir, "base": sub_ice, "transform": transform,
                                  "present_bedrock": _model_bedrock(present)},
                 jobs, lambda job: f"derived bedrock and thickness {job[2]} ka")

    attribution = f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}"
    bedrock_common = product_common([one_degree, record, gebco], RECONSTRUCTION, RECONSTRUCTION_ID,
                                    attribution, resolution_m(terrain.GEBCO_FACTOR / 240))
    thickness_common = product_common([one_degree, record], RECONSTRUCTION, RECONSTRUCTION_ID,
                                      ATTRIBUTION, resolution_m(1.0))
    products = [
        Product(id=f"{record.id}.bedrock", layer="terrain", variant="bedrock", method=BEDROCK_METHOD,
                legend=relief_legend(), max_level=RELIEF_MAX_LEVEL,
                values=Values(quantity="elevation", units="m", base=f"{record.id}/bedrock-base.tif"),
                snapshots=tuple(snapshots_bed), **bedrock_common),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), max_level=THICKNESS_MAX_LEVEL,
                values=Values(quantity="thickness", units="m"),
                snapshots=tuple(snapshots_thick), **thickness_common),
    ]
    return publish(release_root, products)


STEPS = {"surface": derive_surface, "terrain": derive_terrain, "bedrock": derive_bedrock}
