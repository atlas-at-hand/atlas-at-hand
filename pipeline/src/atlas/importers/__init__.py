"""One module per source: what to download and how to read it.

Quirks of each source are in .claude/skills/source-import/SKILL.md.
"""

from atlas.importers import (
    africa_6k,
    alpage,
    apur_buildings,
    beyer,
    biome6000,
    blue_marble,
    colouring_london,
    copernicus_dem,
    dams,
    gapslip,
    gebco,
    ghsl_built,
    ghsl_height,
    glac1d,
    glacial_pollen,
    glomap,
    hyde,
    ice6g_c,
    ice6g_c_1deg,
    ign_ground,
    istat_2011,
    legacy_vegetation,
    osm_greece,
    os_terrain50,
    osm_egypt,
    osm_idf,
    osm_london,
    osm_rome,
    osm_turkey,
    overture,
    sahara_edge,
    sahara_hydrology,
    sea_ice_index,
    tinitaly,
    voa_build_period,
    world_at_war,
)
from atlas.paths import REPO

DOWNLOADS = {
    africa_6k.SOURCE_ID: africa_6k.DOWNLOADS,
    alpage.SOURCE_ID: alpage.DOWNLOADS,
    apur_buildings.SOURCE_ID: apur_buildings.DOWNLOADS,
    beyer.SOURCE_ID: beyer.DOWNLOADS,
    biome6000.SOURCE_ID: biome6000.DOWNLOADS,
    blue_marble.SOURCE_ID: blue_marble.DOWNLOADS,
    colouring_london.SOURCE_ID: colouring_london.DOWNLOADS,
    copernicus_dem.SOURCE_ID: copernicus_dem.DOWNLOADS,
    dams.SOURCE_ID: dams.DOWNLOADS,
    gapslip.SOURCE_ID: gapslip.DOWNLOADS,
    gebco.SOURCE_ID: gebco.DOWNLOADS,
    ghsl_built.SOURCE_ID: ghsl_built.DOWNLOADS,
    ghsl_height.SOURCE_ID: ghsl_height.DOWNLOADS,
    ice6g_c.SOURCE_ID: ice6g_c.DOWNLOADS,
    ice6g_c_1deg.SOURCE_ID: ice6g_c_1deg.DOWNLOADS,
    ign_ground.SOURCE_ID: ign_ground.DOWNLOADS,
    glac1d.SOURCE_ID: glac1d.DOWNLOADS,
    glacial_pollen.SOURCE_ID: glacial_pollen.DOWNLOADS,
    glomap.SOURCE_ID: glomap.DOWNLOADS,
    hyde.SOURCE_ID: hyde.DOWNLOADS,
    istat_2011.SOURCE_ID: istat_2011.DOWNLOADS,
    legacy_vegetation.SOURCE_ID: legacy_vegetation.DOWNLOADS,
    osm_greece.SOURCE_ID: osm_greece.DOWNLOADS,
    os_terrain50.SOURCE_ID: os_terrain50.DOWNLOADS,
    osm_egypt.SOURCE_ID: osm_egypt.DOWNLOADS,
    osm_idf.SOURCE_ID: osm_idf.DOWNLOADS,
    osm_london.SOURCE_ID: osm_london.DOWNLOADS,
    osm_rome.SOURCE_ID: osm_rome.DOWNLOADS,
    osm_turkey.SOURCE_ID: osm_turkey.DOWNLOADS,
    **overture.DOWNLOADS,
    sahara_edge.SOURCE_ID: sahara_edge.DOWNLOADS,
    sahara_hydrology.SOURCE_ID: sahara_hydrology.DOWNLOADS,
    sea_ice_index.SOURCE_ID: sea_ice_index.DOWNLOADS,
    tinitaly.SOURCE_ID: tinitaly.DOWNLOADS,
    voa_build_period.SOURCE_ID: voa_build_period.DOWNLOADS,
}

# Sources this repository holds itself. Each function builds their files and returns the folder.
IN_REPOSITORY = {
    world_at_war.SOURCE_ID: world_at_war.build,
    "rome": lambda: REPO / "content" / "rome",
    "constantinople": lambda: REPO / "content" / "constantinople",
    "paris": lambda: REPO / "content" / "paris",
    "athens": lambda: REPO / "content" / "athens",
    "london": lambda: REPO / "content" / "london",
    "cairo": lambda: REPO / "content" / "cairo",
}

# Files fetched at the same time, where not the default. The Wayback Machine answers
# several connections at once with 429.
WORKERS = {ice6g_c_1deg.SOURCE_ID: 1, apur_buildings.SOURCE_ID: 2}
