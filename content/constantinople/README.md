# Constantinople

The city of Constantinople: `uv run atlas derive constantinople` (3 minutes, more the first time), after fetching `openstreetmap-turkey-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`. `content/constantinople/` is like Rome's, with `fills` (land won from the sea, each with the year by which it was land) and quarters with the share of them that was built in each century. In `derivations/constantinople/`, `fabric.py` makes the Byzantine houses, `modern.py` today's and the wooden ones before them, and `mosques.py` the lesser mosques.
