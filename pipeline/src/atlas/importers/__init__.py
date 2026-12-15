"""One module per source: what to download and how to read it.

Quirks of each source are in .claude/skills/source-import/SKILL.md.
"""

from atlas.importers import beyer, blue_marble, gapslip, gebco, glac1d, glomap, ice6g_c, ice6g_c_1deg, sea_ice_index, world_at_war

DOWNLOADS = {
    beyer.SOURCE_ID: beyer.DOWNLOADS,
    blue_marble.SOURCE_ID: blue_marble.DOWNLOADS,
    gapslip.SOURCE_ID: gapslip.DOWNLOADS,
    gebco.SOURCE_ID: gebco.DOWNLOADS,
    ice6g_c.SOURCE_ID: ice6g_c.DOWNLOADS,
    ice6g_c_1deg.SOURCE_ID: ice6g_c_1deg.DOWNLOADS,
    glac1d.SOURCE_ID: glac1d.DOWNLOADS,
    glomap.SOURCE_ID: glomap.DOWNLOADS,
    sea_ice_index.SOURCE_ID: sea_ice_index.DOWNLOADS,
}

# Sources this repository holds itself. Each function builds their files and returns the folder.
IN_REPOSITORY = {world_at_war.SOURCE_ID: world_at_war.build}

# Files fetched at the same time, where not the default. The Wayback Machine answers
# several connections at once with 429.
WORKERS = {ice6g_c_1deg.SOURCE_ID: 1}
