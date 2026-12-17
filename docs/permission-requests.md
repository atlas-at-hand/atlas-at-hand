# Letters to confirm the licences of ICE-7G_NA and GAPSLIP

The atlas needs no permission to publish anything it uses. Every source has an open licence in its official archive, and `atlas sources` shows none as blocked. These two letters are optional. They ask the authors to confirm what the archives say and to answer technical questions that the documentation leaves open.

- ICE-7G_NA is CC0 on Borealis. The letter asks the group to confirm that CC0 is what they intend, because CC0 is Borealis's default and Peltier's data page states no licence.
- GAPSLIP's documents give two licences, CC BY 4.0 and CC BY-SA 4.0. The atlas follows the stricter one, CC BY-SA 4.0, which meets both. It leaves out the rows of two regional sets that are non-commercial. The letter asks which licence governs, whether those rows may be passed on, and how the journal supplements in the archive are covered.

Record any answer in the source record (`licence`, `redistribution`, `derived_products`, `exports`). Background is in `reports/Source review GEBCO ICE6GC GLAC1D.md`.

The repository is public at https://github.com/matsakelarsson/atlas-at-hand, so the letters link to it. Fill in the name and contact at the end of each before sending.

## ICE-7G_NA (VM7)

The Borealis record of ICE-7G_NA (doi:10.5683/SP2/ZCDLY1) says CC0 1.0, so the atlas publishes what it derives from it. CC0 is Borealis's default and the Peltier data page states no licence, so this short note asks the group to confirm. It replaces the earlier request about ICE-6G_C, which the atlas no longer uses.

To: W. R. Peltier, peltier@atmosp.physics.utoronto.ca (listed on the data page). Copy: Jesse Velay-Vitow, the contact on the Borealis record.

Subject: ICE-7G_NA (VM7) on Borealis: is CC0 the intended licence?

Dear Professor Peltier,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. The project is at https://github.com/matsakelarsson/atlas-at-hand. It shows coastlines, terrain and ice from 26,000 years ago to today as GEBCO_2026 plus the change in ICE-7G_NA's `Topo` since present, with grounded and floating ice and ice thickness from `stgit`. The map credits ICE-7G_NA with the Borealis record and Roy and Peltier (2015, 2017, 2018).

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

Subject: The licence of GAPSLIP V2.1, and two regional sets in it

Dear Dr Gowan,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. On top of that it shows states, peoples and wars from 3000 BCE on. The project is at https://github.com/matsakelarsson/atlas-at-hand. The code is licensed under GPL-3.0 or later, the atlas needs no account, and it carries no advertising.

I use GAPSLIP V2.1 as dated sea-level observations. A visitor who clicks the map sees up to five of the nearest records within 100 km and 500 years, each next to the sea level that a global ice-sheet reconstruction (ICE-7G_NA or PaleoMIST 1.0) gives there. The records are credited to you with the papers your readme asks users to cite and the DOI 10.5281/zenodo.10121689. The atlas publishes them under CC BY-SA 4.0, as a file of their own, with a note of what it changed: only records 26,000 years old or younger, without the proxy estimates, 1950 assumed as present for ages not from radiocarbon, and the model's sea level added.

Three questions about the terms:

1. `LICENSE.txt` in the V2.1 release (and on GitHub) is CC BY-SA 4.0, while the Zenodo record lists CC BY 4.0. Which one governs the data? Until I hear from you, I follow CC BY-SA 4.0.
2. The Russian Arctic rows come from Baranskaya et al. 2018, whose data set on Mendeley Data (10.17632/9878ptjg5m) is CC BY-NC 3.0. The Southeast Asian rows that cite Mann et al. 2019 come from SEAMIS, which is CC BY-NC 3.0 on Mendeley Data (10.17632/mr247yy42x) but CC BY 4.0 in the HOLSEA copy on Zenodo (14999749). For now the atlas leaves out every row that cites either set. Do you know whether those authors allow the rows to be passed on under GAPSLIP's licence?
3. Several regions came from journal supplements that state no licence of their own, such as Engelhart and Horton 2012, Vink et al. 2007, Lewis et al. 2013 and Briggs and Tarasov 2013. Did you agree any terms with their authors, or are they covered by GAPSLIP's licence as a whole?

Two questions about the data, if you have time:

4. For ages not from radiocarbon (U-Th, OSL, varves and others), is "present" 1950, as for the calibrated radiocarbon ages?
5. `calibrated.txt` and `data.ods` differ by 62 rows across the archive. Which should an importer treat as authoritative for V2.1?

Thank you for compiling and sharing the archive.

Best regards,
[Name]
[Role, contact address]

## After a reply

Record the answer in the source record: set `licence`, `licence_url`, `redistribution`, `derived_products` and `exports` from the written terms, and keep a copy of the email with the record date. Answers to the technical questions replace the matching `Unknown` or `Assumed` values. `atlas sources` then shows the recorded terms.

For GAPSLIP, an answer that the non-commercial rows may be passed on means removing their keys from `NON_COMMERCIAL` in `pipeline/src/atlas/importers/gapslip.py` and from the record's `licence` text, then deriving again. The GAPSLIP letter was rewritten on 2026-12-17.
