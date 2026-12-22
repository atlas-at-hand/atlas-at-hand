# Thebes in Egypt

Thebes, the Waset of the Egyptians and today's Luxor: `uv run atlas derive thebes`, after fetching `openstreetmap-egypt-2026`, `overture-thebes-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It is not the Thebes of Greece, so the city is shown as "Thebes (Luxor)", and as "Waset" before Alexander.

The middle of the square lies in the fields of the west bank opposite Karnak, so that the ground drawn finely, within 3.2 kilometres of it, holds Karnak, Luxor, the Valley of the Kings and the Valley of the Queens, Medinet Habu and Malkata. Medamud and Armant are inside the outer square.

Dates before 664 BCE follow the reigns of the [Digital Karnak](https://digitalkarnak.ucsc.edu/) project of UCLA and UC Santa Cruz, in which Ramesses II becomes king in 1279 BCE. Keep to them in every new entry.

`landmarks.yaml` gives each temple in parts, such as pylons, courts, halls and inner rooms, set along its axis from the outline of the ruin on OpenStreetMap by published measures. That lets each part have its own years. As ruins, halls keep the share `standing` of their columns and `walls` of their walls, and a pylon the share `left` and `right` of its towers. A tomb is drawn as its door in the hillside; its `turn` is the way that the hillside slopes.

`geography.yaml` has the `river` in `ages`: its bed near Karnak until each year, after which it runs in today's. South and north of the points it always runs in today's. `canals` are arms and channels that are gone, `basins` are lakes that are gone, such as Birket Habu, and `dug` are the two sacred lakes, which are still there. All old beds and arms are estimates. The walls are cut open at their gates. `towns` and `villages` have the share of their lots built on in each year; where two overlap, the ground is the first one's. `plain` is the height above the sea below which land counts as watered by the flood. `bay` is where the cliff of Deir el-Bahari is moved back from the temples.

In `derivations/thebes/`, `river.py` makes the water of each age, `fabric.py` lays out the houses before ours, `modern.py` takes today's from Overture Maps and `trees.py` plants the palms. Among the ruins (`site`) programs took walls for houses, so no outline of today counts there.

The shapes made for Thebes are in `web/src/city/thebes.ts`: pylons (`bekhen`), halls and courts of columns (`papyrus`), chapels and gateways (`naos`), temples on terraces (`djeser`), giants (`colossi`), avenues of sphinxes (`sphinxes`), doors of tombs (`hypogeum`) and vaulted storerooms (`vaults`).

Not drawn: the summer flood, the rise of the plain by several metres since the temples were built, the rooms of the tombs under the ground, and most of the more than a thousand tombs.
