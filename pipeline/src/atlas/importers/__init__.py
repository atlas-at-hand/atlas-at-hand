"""One module per source: what to download and how to read it.

Quirks of each source are in .claude/skills/source-import/SKILL.md.
"""

from atlas.importers import (
    africa_6k,
    beyer,
    biome6000,
    blue_marble,
    dams,
    gapslip,
    gebco,
    glac1d,
    glacial_pollen,
    glomap,
    hyde,
    ice6g_c,
    ice6g_c_1deg,
    legacy_vegetation,
    sahara_edge,
    sahara_hydrology,
    sea_ice_index,
    world_at_war,
)

DOWNLOADS = {
    africa_6k.SOURCE_ID: africa_6k.DOWNLOADS,
    beyer.SOURCE_ID: beyer.DOWNLOADS,
    biome6000.SOURCE_ID: biome6000.DOWNLOADS,
    blue_marble.SOURCE_ID: blue_marble.DOWNLOADS,
    dams.SOURCE_ID: dams.DOWNLOADS,
    gapslip.SOURCE_ID: gapslip.DOWNLOADS,
    gebco.SOURCE_ID: gebco.DOWNLOADS,
    ice6g_c.SOURCE_ID: ice6g_c.DOWNLOADS,
    ice6g_c_1deg.SOURCE_ID: ice6g_c_1deg.DOWNLOADS,
    glac1d.SOURCE_ID: glac1d.DOWNLOADS,
    glacial_pollen.SOURCE_ID: glacial_pollen.DOWNLOADS,
    glomap.SOURCE_ID: glomap.DOWNLOADS,
    hyde.SOURCE_ID: hyde.DOWNLOADS,
    legacy_vegetation.SOURCE_ID: legacy_vegetation.DOWNLOADS,
    sahara_edge.SOURCE_ID: sahara_edge.DOWNLOADS,
    sahara_hydrology.SOURCE_ID: sahara_hydrology.DOWNLOADS,
    sea_ice_index.SOURCE_ID: sea_ice_index.DOWNLOADS,
}

# Sources this repository holds itself. Each function builds their files and returns the folder.
IN_REPOSITORY = {world_at_war.SOURCE_ID: world_at_war.build}

# Files fetched at the same time, where not the default. The Wayback Machine answers
# several connections at once with 429.
WORKERS = {ice6g_c_1deg.SOURCE_ID: 1}
