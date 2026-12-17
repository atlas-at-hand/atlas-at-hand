# Permission requests for ICE-6G_C, GLAC-1D, GAPSLIP and the green Sahara

Drafts for the project owner to send. ICE-6G_C, GLAC-1D and the two NOAA data sets behind the green Sahara state no licence, so the atlas keeps both internal until a written answer is recorded in the source records (`licence`, `redistribution`, `derived_products`, `exports`). Background is in `reports/Source review GEBCO ICE6GC GLAC1D.md`.

Checked against what the atlas does on 2026-12-15. The repository is still private, so a link to it would not open for the reader: make it public first, or leave out the bracketed sentence about the link.

Fill in the bracketed parts before sending. Each email also asks the technical questions the documentation leaves open, because the same people can answer them.

## ICE-6G_C (VM5a)

To: W. R. Peltier, peltier@atmosp.physics.utoronto.ca (listed on the data page)

Subject: Permission to show ICE-6G_C (VM5a) in a free public atlas

Dear Professor Peltier,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. On top of that it shows states, peoples and wars from 3000 BCE on. The code is licensed under GPL-3.0 or later, the atlas needs no account, and it carries no advertising. [Link to the project, once public.]

I would like to use ICE-6G_C (VM5a) as one of its global reconstructions. I use the PMIP4 10-arc-minute files and your 1-degree files (copies of your `I6_C.VM5a_1deg.*.nc.gz` files from the Internet Archive, because your site's TLS certificate fails verification). From them the atlas derives, for each time slice:

- coastlines and land-sea extent, from `Topo` and `sftlf`
- grounded and floating ice extent, from `sftgif`
- terrain, as GEBCO_2026 plus `Topo(t) - Topo(0)`
- bedrock and ice thickness, from `stgit`
- the change in sea level at the sites of dated observations (the GAPSLIP archive), to compare the two

The map first shows a satellite picture of today's land, recoloured for the climate of the date, with the coasts, terrain and ice of ICE-6G_C. The corners of the model's grid cells are rounded off along the ice edge for display. Layers with the heights, coastlines and ice thickness can be switched on.

The map's credits name ICE-6G_C with Argus et al. (2014) and Peltier, Argus and Drummond (2015), and a text page gives both citations in full. The ice extent is labelled as a published reconstruction, and what the atlas works out from it as the atlas's own estimate. Both say that the uncertainty is unknown.

I could not find a licence for the data, so I would like to ask for written permission to:

1. Show these derived products publicly on the atlas website, as maps and as values at clicked points. The browser draws the map and reads the values itself, so the site would send it data files for each time slice: small images that hold the change in height since present, the ice thickness, and the land and ice masks, and GeoTIFF files with the same quantities. A visitor could save those files.
2. Offer the derived products for download, as rasters (Cloud Optimized GeoTIFF) and vector features (GeoJSON and GeoParquet), with attribution. If you agree, I would publish the derived products under CC BY-SA 4.0. Please say if you prefer other terms.
3. Optionally, mirror your original files in the atlas's archive so the derivations can be reproduced. I will not do this unless you agree.

Three technical questions, if you have time:

4. What year counts as "present" for the ages in the file names: 1950, the year of the model run, or another year? The atlas currently assumes 1950 and labels that as an assumption.
5. In the 10-minute files, do the longitude values mark cell centres or cell west edges? Latitudes appear to be centres.
6. How is `Topo_Diff` in the 1-degree files defined? Under ice it differs from `Topo(t) - Topo(0)` by up to about 2 km, so the atlas uses `Topo` directly for now.

Thank you for making the model available.

Best regards,
[Name]
[Role, contact address]

## GLAC-1D

To: Lev Tarasov, Memorial University of Newfoundland (address given on the GLAC-1D data page as "lev At mun D0t ca"). If there is no reply, the PMIP4 technical contact is Jean-Yves Peterschmitt (LSCE).

Subject: Permission to show GLAC-1D in a free public atlas

Dear Dr Tarasov,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. On top of that it shows states, peoples and wars from 3000 BCE on. The code is licensed under GPL-3.0 or later, the atlas needs no account, and it carries no advertising. [Link to the project, once public.]

I would like to show GLAC-1D next to ICE-6G_C as an alternative global reconstruction, so that users can see where the two disagree. I use the PMIP4 distribution of GLAC-1D from the LSCE ShareBox. From it the atlas derives, for each time slice, coastlines and land-sea extent, grounded and floating ice extent, ice thickness, and terrain as GEBCO_2026 plus the model's change since present. It also derives the change in sea level at the sites of dated observations (the GAPSLIP archive), to compare the two.

When a visitor chooses GLAC-1D, the map shows a satellite picture of today's land, recoloured for the climate of the date, with the coasts, terrain and ice of GLAC-1D. The corners of the model's grid cells are rounded off along the ice edge for display. Layers with the heights, coastlines and ice thickness can be switched on.

The map's credits name GLAC-1D, and a text page gives in full the papers PMIP4 asks users to cite. The layers are labelled as the atlas's own estimates made from GLAC-1D, with unknown uncertainty.

I could not find a licence for the data, so I would like to ask for written permission to:

1. Show these derived products publicly on the atlas website, as maps and as values at clicked points. The browser draws the map and reads the values itself, so the site would send it data files for each time slice: small images that hold the change in height since present, the ice thickness, and the land and ice masks, and GeoTIFF files with the same quantities. A visitor could save those files.
2. Offer the derived products for download, as rasters (Cloud Optimized GeoTIFF) and vector features (GeoJSON and GeoParquet), with attribution. If you agree, I would publish the derived products under CC BY-SA 4.0. Please say if you prefer other terms.
3. Optionally, mirror the original PMIP4 files in the atlas's archive so the derivations can be reproduced. I will not do this unless you agree.

Some technical questions, if you have time:

4. What year counts as "present" for the time axis: 1950, or another year? The atlas currently assumes 1950 and labels that as an assumption.
5. Which citation do you want for this distribution, and which run or version of GLAC-1D does it represent?
6. The file has no bedrock variable and no sea floor under ice shelves. Is the right bedrock under grounded ice `HDC` minus `HGLOBH`, and is there a sea-floor field for shelf areas?
7. `ICEM` is a fraction. Which threshold would you recommend for showing ice extent?

Thank you for making the reconstruction available.

Best regards,
[Name]
[Role, contact address]

## GAPSLIP V2.1

To: Evan J. Gowan, the archive's author. The repository is github.com/evangowan/paleo_sea_level. Use the contact address in the author's recent papers, or open an issue on the repository.

Subject: The licence of GAPSLIP V2.1, and two regional sets in it

Dear Dr Gowan,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. On top of that it shows states, peoples and wars from 3000 BCE on. [Link to the project, once public.] The code is licensed under GPL-3.0 or later, the atlas needs no account, and it carries no advertising.

I use GAPSLIP V2.1 as dated sea-level observations. A visitor who clicks the map sees up to five of the nearest records within 100 km and 500 years, each next to the sea level that a global ice-sheet reconstruction gives there. The records are credited to you with the papers your readme asks users to cite and the DOI 10.5281/zenodo.10121689. The atlas publishes them under CC BY-SA 4.0, as a file of their own, with a note of what it changed: only records 26,000 years old or younger, without the proxy estimates, 1950 assumed as present for ages not from radiocarbon, and the model's sea level added.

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

For GAPSLIP, an answer that the non-commercial rows may be passed on means removing their keys from `NON_COMMERCIAL` in `pipeline/src/atlas/importers/gapslip.py` and from the record's `licence` text, then deriving again. The GAPSLIP letter was rewritten on 2026-12-17.
