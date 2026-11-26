"""GEBCO_2026 grid. Checksums are from the CEDA archive listing."""

from atlas.fetch import Download

SOURCE_ID = "gebco-2026"
_BASE = "https://dap.ceda.ac.uk/bodc/gebco/global/gebco_2026"

DOWNLOADS = [
    Download(
        "GEBCO_2026.nc",
        f"{_BASE}/ice_surface_elevation/netcdf/GEBCO_2026.nc",
        "7d24e99113651f5278b50e99bb9e92f9",
    ),
    Download(
        "GEBCO_2026_sub_ice.nc",
        f"{_BASE}/sub_ice_topography_bathymetry/netcdf/GEBCO_2026_sub_ice.nc",
        "e517925b1b3601f9608bae71661ec5e4",
    ),
    # The source review found no published md5 for the TID file.
    Download("gebco_2026_tid.nc", f"{_BASE}/type_identifier_grid/netcdf/gebco_2026_tid.nc", None),
]
