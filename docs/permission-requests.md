# Permission requests for ICE-7G_NA, GAPSLIP and the green Sahara

Drafts for the project owner to send. The two NOAA data sets behind the green Sahara state no licence, so the atlas keeps them internal until a written answer is recorded in the source records (`licence`, `redistribution`, `derived_products`, `exports`). Background is in `reports/Source review GEBCO ICE6GC GLAC1D.md`.

Checked against what the atlas does on 2026-12-15. The repository is still private, so a link to it would not open for the reader: make it public first, or leave out the bracketed sentence about the link.

Fill in the bracketed parts before sending. Each email also asks the technical questions the documentation leaves open, because the same people can answer them.

## ICE-7G_NA (VM7)

The Borealis record of ICE-7G_NA (doi:10.5683/SP2/ZCDLY1) says CC0 1.0, so the atlas publishes what it derives from it. CC0 is Borealis's default and the Peltier data page states no licence, so this short note asks the group to confirm. It replaces the earlier request about ICE-6G_C, which the atlas no longer uses.

To: W. R. Peltier, peltier@atmosp.physics.utoronto.ca (listed on the data page). Copy: Jesse Velay-Vitow, the contact on the Borealis record.

Subject: ICE-7G_NA (VM7) on Borealis: is CC0 the intended licence?

Dear Professor Peltier,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. [Link to the project, once public.] It shows coastlines, terrain and ice from 26,000 years ago to today as GEBCO_2026 plus the change in ICE-7G_NA's `Topo` since present, with grounded and floating ice and ice thickness from `stgit`. The map credits ICE-7G_NA with the Borealis record and Roy and Peltier (2015, 2017, 2018).

The Borealis record of the 1-degree files gives the licence CC0 1.0. Your data page states no licence. Could you confirm that CC0 is what you intend, so that the atlas may publish maps and data files derived from the model? If you would prefer attribution terms such as CC BY 4.0, the atlas will follow them.

Two technical questions, if you have time:

1. What year counts as "present" for the ages in the file names? The atlas assumes 1950 and labels that as an assumption.
2. Is there a 10-arc-minute version, or land and ice fractions, as for ICE-6G_C? The atlas now derives the masks from `Topo` and `stgit` at 1 degree.

Thank you for making the model available.

Best regards,
[Name]
[Role, contact address]

## GLAC-1D: no longer needed

PaleoMIST 1.0 (Gowan et al. 2021, CC BY 4.0) replaced GLAC-1D as the alternative reconstruction on 2026-12-17, so this request was not sent. GLAC-1D states no licence, and its author's newer data are CC BY-NC, which the atlas's CC BY-SA products cannot take in, so even a yes would likely come with terms the atlas cannot use. The draft is in the git history if GLAC-1D is ever wanted back.

## GAPSLIP V2.1

To: Evan J. Gowan, the archive's author. The repository is github.com/evangowan/paleo_sea_level. Use the contact address in the author's recent papers, or open an issue on the repository.

Subject: Which licence applies to GAPSLIP V2.1?

Dear Dr Gowan,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. On top of that it shows states, peoples and wars from 3000 BCE on. [Link to the project, once public.] The code is licensed under GPL-3.0 or later, the atlas needs no account, and it carries no advertising.

I would like to use GAPSLIP V2.1 as dated sea-level observations. With the coastline layer on, a visitor who clicks the map sees up to five of the nearest records within 100 km and 500 years, each next to the sea level that a global ice-sheet reconstruction (ICE-7G_NA or PaleoMIST 1.0) gives there. The records are credited to GAPSLIP V2.1.

The licence statements disagree. `LICENSE.txt` in the V2.1 release (and on GitHub) is CC BY-SA 4.0, while the Zenodo record (10.5281/zenodo.10121689) lists CC BY 4.0. Which one applies to the data? If it is CC BY-SA, I would publish the points and anything derived from them under CC BY-SA 4.0, kept separate from the other layers.

Two questions about the data, if you have time:

1. For ages not from radiocarbon (U-Th, OSL, varves and others), is "present" 1950, as for the calibrated radiocarbon ages?
2. `calibrated.txt` and `data.ods` differ by 62 rows across the archive. Which should an importer treat as authoritative for V2.1?

Thank you for compiling and sharing the archive.

Best regards,
[Name]
[Role, contact address]

## The green Sahara (two data sets at NOAA)

To: NOAA's World Data Service for Paleoclimatology, paleo@noaa.gov (check the address on their contact page before sending)

Subject: Terms of use for two data sets on the African Humid Period

Dear colleagues,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. The code is licensed under GPL-3.0 or later, the atlas needs no account, and it carries no advertising. [Link to the project, once public.]

Its map shows what the land may have looked like at each date. For northern Africa and Arabia between about 15,000 years ago and today I use two data sets from your archive:

- Hoelzmann et al. 1998, African 6K Land Surface Conditions (study 6311, doi:10.25921/8gmv-qj25)
- Lézine et al. 2011, Sahara-Sahel Holocene Paleohydrological Database (study 11928, doi:10.25921/qg69-f575)

From the first the atlas takes where steppe, savanna and forest grew 6,000 years ago. From the second it counts the places with a lake in each thousand years, to know when. The result is a small image per date with the change in colour since then, and a GeoTIFF with the plant cover. A visitor's browser loads both, so a visitor could save them. The credits name both data sets, and a text page gives the full citations.

The licence field of both entries is empty, and the metadata asks only for citation. So I would like to ask:

1. May these two data sets be used in this way on a public website, and the derived files be published under CC BY-SA 4.0 with attribution?
2. If the contributors have to decide that, could you tell me whom to ask?

Thank you for keeping these data available.

Best regards,
[Name]
[Role, contact address]

## After a reply

Record the answer in the source record: set `licence`, `licence_url`, `redistribution`, `derived_products` and `exports` from the written terms, and keep a copy of the email with the record date. Answers to the technical questions replace the matching `Unknown` or `Assumed` values. `atlas sources` then shows whether the source is still blocked.
