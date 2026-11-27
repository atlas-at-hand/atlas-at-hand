"""One module per source: what to download and how to read it.

Quirks of each source are in .claude/skills/source-import/SKILL.md.
"""

from atlas.importers import gebco, ice6g_c, ice6g_c_1deg

DOWNLOADS = {
    gebco.SOURCE_ID: gebco.DOWNLOADS,
    ice6g_c.SOURCE_ID: ice6g_c.DOWNLOADS,
    ice6g_c_1deg.SOURCE_ID: ice6g_c_1deg.DOWNLOADS,
}
