# Permission requests for ICE-6G_C, GLAC-1D and GAPSLIP

Drafts for the project owner to send. ICE-6G_C and GLAC-1D state no licence, so the atlas keeps both internal until a written answer is recorded in the source records (`licence`, `redistribution`, `derived_products`, `exports`). Background is in `reports/Source review GEBCO ICE6GC GLAC1D.md`.

Fill in the bracketed parts before sending. Each email also asks the technical questions the documentation leaves open, because the same people can answer them.

## ICE-6G_C (VM5a)

To: W. R. Peltier, peltier@atmosp.physics.utoronto.ca (listed on his data page)

Subject: Permission to show ICE-6G_C (VM5a) in a free public atlas

Dear Professor Peltier,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. The code is licensed under GPL-3.0, the atlas needs no account, and it carries no advertising. [Link to the project, once public.]

I would like to use ICE-6G_C (VM5a) as one of its global reconstructions. I use the PMIP4 10-arc-minute files and your 1-degree files (copies of your `I6_C.VM5a_1deg.*.nc.gz` files from the Internet Archive, because your site's TLS certificate fails verification). From them the atlas derives, for each time slice:

- coastlines and land-sea extent, from `Topo` and `sftlf`
- grounded and floating ice extent, from `sftgif`
- terrain, as GEBCO_2026 plus `Topo(t) - Topo(0)`
- bedrock and ice thickness, from `stgit`

Every view credits ICE-6G_C and cites Argus et al. (2014) and Peltier, Argus and Drummond (2015), and labels the layers as a published reconstruction with unquantified uncertainty.

I could not find a licence for the data, so I would like to ask for written permission to:

1. Show these derived products publicly on the atlas website, as maps and as values at clicked points. The browser draws the map itself, so the site would send it small data files for each time slice: the change in height since present on your grid, and the land and ice masks. A visitor could save those files.
2. Let users download the derived rasters (Cloud Optimized GeoTIFF) and derived vector features (GeoJSON and GeoParquet), with attribution. If you agree, I would publish the derived products under CC BY-SA 4.0. Please say if you prefer other terms.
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

To: Lev Tarasov, Memorial University of Newfoundland (address given on his page as "lev At mun D0t ca"). If he does not reply, the PMIP4 technical contact is Jean-Yves Peterschmitt (LSCE).

Subject: Permission to show GLAC-1D in a free public atlas

Dear Dr Tarasov,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. The code is licensed under GPL-3.0, the atlas needs no account, and it carries no advertising. [Link to the project, once public.]

I would like to show GLAC-1D next to ICE-6G_C as an alternative global reconstruction, so that users can see where the two disagree. I use the PMIP4 distribution of GLAC-1D from the LSCE ShareBox. From it the atlas derives, for each time slice, coastlines and land-sea extent, grounded and floating ice extent, ice thickness, and terrain as GEBCO_2026 plus the model's change since present. Every view credits GLAC-1D and cites the papers PMIP4 lists for it, and labels the layers as a published reconstruction with unquantified uncertainty.

I could not find a licence for the data, so I would like to ask for written permission to:

1. Show these derived products publicly on the atlas website, as maps and as values at clicked points. The browser draws the map itself, so the site would send it small data files for each time slice: the change in height since present on your grid, and the land and ice masks. A visitor could save those files.
2. Let users download the derived rasters (Cloud Optimized GeoTIFF) and derived vector features (GeoJSON and GeoParquet), with attribution. If you agree, I would publish the derived products under CC BY-SA 4.0. Please say if you prefer other terms.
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

To: Evan J. Gowan, the archive's author. The repository is github.com/evangowan/paleo_sea_level. Use the contact address in his recent papers, or open an issue on the repository if he prefers public questions.

Subject: Which licence applies to GAPSLIP V2.1?

Dear Dr Gowan,

I am building Atlas at hand, a free, public, open-source atlas of 20,000 years of history of the Earth and its inhabitants. Its base is how coastlines, ice and terrain changed from 20,000 BCE to today. [Link to the project, once public.] I would like to show GAPSLIP V2.1 records as dated sea-level observations and compare global ice-sheet reconstructions with them.

The licence statements disagree. `LICENSE.txt` in the V2.1 release (and on GitHub) is CC BY-SA 4.0, while the Zenodo record (10.5281/zenodo.10121689) lists CC BY 4.0. Which one applies to the data? If it is CC BY-SA, I would publish the points and anything derived from them under CC BY-SA 4.0, kept separate from the other layers.

Two questions about the data, if you have time:

1. For ages not from radiocarbon (U-Th, OSL, varves and others), is "present" 1950, as for the calibrated radiocarbon ages?
2. `calibrated.txt` and `data.ods` differ by 62 rows across the archive. Which should an importer treat as authoritative for V2.1?

Thank you for compiling and sharing the archive.

Best regards,
[Name]
[Role, contact address]

## After a reply

Record the answer in the source record: set `licence`, `licence_url`, `redistribution`, `derived_products` and `exports` from the written terms, and keep a copy of the email with the record date. Answers to the technical questions replace the matching `Unknown` or `Assumed` values. `atlas sources` then shows whether the source is still blocked.
