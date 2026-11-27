# GAPSLIP: identity, access and licence

Research date: 2026-11-27. All Zenodo facts come from the Zenodo REST API (`https://zenodo.org/api/records/<id>`), and all GitHub facts come from the GitHub REST API and raw files on the named tags and branches.

## Does a database called GAPSLIP exist, who publishes it, and in which paper?

### Takeaway
Yes. GAPSLIP is the "Global Archive of Paleo Sea Level Indicators and Proxies", a single-author database and script collection by Evan James Gowan (Kumamoto University), kept in the GitHub repository `evangowan/paleo_sea_level`. Its descriptor paper is Gowan (2023) in GEUS Bulletin vol. 53, doi:10.34194/geusb.v53.8355. The spec's name is correct, but the expansion guessed in the brief ("Global Archive of Paleo Sea-Level Index Points") is wrong: the "I" and "P" stand for "Indicators and Proxies".

### Cited Findings
- The GitHub repository description reads verbatim: "Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP)". [GitHub repo](https://github.com/evangowan/paleo_sea_level)
- The readme says: "From version 2.0, released in May 2023, I decided to call this repository the Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP)." [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The V2.0 and V2.0.1 release notes say: "This version gives this database a name: Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP)". [GitHub release V2.0.1](https://github.com/evangowan/paleo_sea_level/releases/tag/V2.0.1)
- The Zenodo creator is "Evan James Gowan", affiliation "Kumamoto University". [Zenodo 10121689](https://zenodo.org/records/10121689)
- The descriptor paper is Gowan, E.J. (2023), "Paleo sea-level indicators and proxies from Greenland in the GAPSLIP database and comparison with modelled sea level from the PaleoMIST ice-sheet reconstruction", GEUS Bulletin 53, published 13 November 2023, doi:10.34194/geusb.v53.8355, sole author. Its references cite Zenodo 10.5281/zenodo.8036475 (GAPSLIP), 10.5281/zenodo.8036551 (Greenland sea-level proxies) and 10.5281/zenodo.7923553 (PaleoMIST comparison). [GEUS Bulletin article page](https://geusbulletin.org/index.php/geusb/article/view/8355)
- The paper covers the Greenland part only. The article page says the work compiles Greenland data into GAPSLIP and uses it to test PaleoMIST 1.0. [GEUS Bulletin article page](https://geusbulletin.org/index.php/geusb/article/view/8355)
- Scope, verbatim from the readme: "As of version 2.0, the archive contains data for the last 15,000 years for eastern North America, Greenland, the Baltic and North Seas in Europe, northern Russia, southeastern Asia, Australia and Antarctica. I have also included data in select locations outside of these areas that provide sea level proxies for Marine Isotope Stage 4 and 3 and the Last Glacial Maximum (i.e. 80,000-15,000 years ago)." [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- Relation to HOLSEA and PALSEA, verbatim: "This project was made possible through the wide efforts of the paleo sea level community, through the PALSEA group. Much of the data here was compiled by the HOLSEA project." [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The repository started before the GAPSLIP name. The readme dates Version 1.0 to "initial release (February 23, 2021)", and the database supported the PaleoMIST reconstruction in Gowan et al. (2021), Nature Communications 12, 1199. [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- A web search for "GAPSLIP" turned up only Gowan's repository, its Zenodo records, the GEUS Bulletin paper, a Ghub mirror of the Greenland subset ([Ghub resource 5262](https://theghub.org/resources/5262/about)), and a JpGU 2024 abstract. It found no other database with this name.
- WALIS is a different database. Search results describe WALIS (World Atlas of Last Interglacial Shorelines) as covering the Last Interglacial. The October 2026 ESSD paper "A review of Last Interglacial sea-level proxies in South Asia and the Indian Ocean" (Ali, Cerrone and Rovere, doi:10.5194/essd-18-7627-2026), which turned up in a GAPSLIP search, is a WALIS-format database and does not mention GAPSLIP. I checked the article page and grepped the preprint PDF. [ESSD 18, 7627](https://essd.copernicus.org/articles/18/7627/2026/); [ESSD preprint essd-2026-153](https://essd.copernicus.org/preprints/essd-2026-153/essd-2026-153.pdf)

### Inferences
- The spec's "GAPSLIP" means Gowan's archive. None of the brief's alternatives (HOLSEA, Khan et al. 2019, WALIS, PALSEA) needs to stand in for it, but a large share of GAPSLIP's Holocene records are recompiled from HOLSEA regional databases, according to the readme.
- GAPSLIP is not a peer-reviewed global data descriptor. The only paper about it covers Greenland. The global archive is a research repository maintained by one person, which matters for long-term stability and for how far the atlas can rely on it.
- GAPSLIP mixes record types: sea-level index points, marine limiting points and terrestrial limiting points. Only index points constrain RSL from both sides. Limiting points constrain it from one side only. Any shoreline check must treat the types differently.

### Gaps
- No global GAPSLIP data descriptor in ESSD, Scientific Data or a similar journal turned up for 2024 to 2026. A search for "Gowan GAPSLIP 2025 database paper version 3" returned nothing relevant. A paper still in review could exist without being indexed.

## Exact current version, release date, and earlier versions

### Takeaway
The latest tagged and archived release is V2.1, released 14 November 2023 on GitHub and Zenodo. Development continued on an untagged `v2.2` branch, with commits as recent as 26 November 2026. Both the master and `v2.2` readmes still say "Current version: 2.1".

### Cited Findings
- The Zenodo concept record 10.5281/zenodo.8036474 has exactly two versions: V2.1 (record 10121689, published 2023-11-14, doi:10.5281/zenodo.10121689) and V2.0.1 (record 8036475, published 2023-06-14, doi:10.5281/zenodo.8036475). [Zenodo versions API](https://zenodo.org/api/records/10121689/versions); [Zenodo 10121689](https://zenodo.org/records/10121689); [Zenodo 8036475](https://zenodo.org/records/8036475)
- The GitHub tags are V2.1, V2.0.1, V2.0, V1.3, V1.2 and V1.1. No V2.2 tag or release exists. [GitHub releases](https://github.com/evangowan/paleo_sea_level/releases)
- The GitHub releases and dates are V2.1 2023-11-14, V2.0.1 2023-06-14, V2.0 2023-05-11, V1.3 2022-07-04, V1.2 2022-03-15 and V1.1 2021-11-05. [GitHub releases](https://github.com/evangowan/paleo_sea_level/releases)
- Version history, verbatim from the readme:
  - "Version 2.1: I added a separate folder that contains proxy based sea level records. For now, I am keeping this separate from the main sea level database. I have also fixed a number of bugs and corrections to the database following the publication of the paper describing the Greenland dataset (November 14, 2023)."
  - "Version 2.0: The entire code base for the archive has been rewritten, and now uses a lot of Python instead of the old Fortran programs. [...] All of the data have been recalibrated using new reservoir corrections and the 2020 updates of the calibration curves. New datasets have been added for Greenland and Australia. (May 11, 2023)"
  - "Version 1.3: Added Antarctica data for the Holocene and MIS 3 [...] (July 4, 2022)"
  - "Version 1.2: Updated the database with an update of the Baltic Sea dataset, and added sites from the North Sea. (March 15, 2022)"
  - "Version 1.1: Added some new LGM sites (including alternate Bonaparte Gulf interpretations) [...] (November 5, 2021)"
  - "Version 1.0: initial release (February 23, 2021)"
  [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The V2.0.1 release note says: "Version 2.0.1 fixes a minor issue with one of the python scripts." [GitHub release V2.0.1](https://github.com/evangowan/paleo_sea_level/releases/tag/V2.0.1)
- Master's last commit (1c72e2f7, 2023-11-14) is "added references to Gowan 2023". An earlier commit on the same day reads "started adding British and Irish region references, which will be for version 2.2". [GitHub commits](https://github.com/evangowan/paleo_sea_level/commits/master)
- The `v2.2` branch (head de808990) has recent commits, including "Added Pleistocene Barbados data" (2026-11-10), "added some new options for time ranges" (2026-11-17) and "added new Earth structures and fixed typos" (2026-11-26). [GitHub v2.2 branch](https://github.com/evangowan/paleo_sea_level/commits/v2.2)
- Radiocarbon calibration in V2.0 and later, verbatim: "the data have been calibrated with OxCal version 4.4.4, using IntCal20 for Northern Hemisphere terrestrial material, SHCal20 for Southern Hemisphere terrestrial material, and Marine20 for marine material." Also: "All of the 'calibrated.txt' dates have 2-sigma uncertainty ranges." [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)

### Inferences
- Pin V2.1 (Zenodo doi:10.5281/zenodo.10121689) as the source version. The `v2.2` branch is a moving target with no DOI, so a source record cannot reference it reproducibly.
- V2.2 will probably add British, Irish and Barbados data, judging by the branch commits. When it appears on Zenodo it will most likely share concept DOI 10.5281/zenodo.8036474, so watch that DOI.

### Gaps
- No release date for V2.2 is announced anywhere I found.
- V1.0 to V2.0 are not on Zenodo. They exist only as GitHub tags.

## Data DOI, download URLs, files, formats, sizes and checksums

### Takeaway
The data and scripts ship as one GitHub snapshot zip on Zenodo. For V2.1 this is `evangowan/paleo_sea_level-V2.1.zip`, 15,935,866 bytes, md5 30ac2ae6e3c508c6ac6708a6e1877286. Inside, the records sit in one folder per location under `sea_level_data/<Region>/<Location>/`, as `data.ods` (an OpenDocument spreadsheet) plus `calibrated.txt` (tab-delimited). No single consolidated CSV is published.

### Cited Findings
- V2.1 data DOI: 10.5281/zenodo.10121689. Concept DOI (all versions): 10.5281/zenodo.8036474. Zenodo resource type: "Software". The related identifier is `https://github.com/evangowan/paleo_sea_level/tree/V2.1` ("isSupplementTo"). [Zenodo API 10121689](https://zenodo.org/api/records/10121689)
- V2.1 file: `evangowan/paleo_sea_level-V2.1.zip`, size 15935866 bytes, checksum `md5:30ac2ae6e3c508c6ac6708a6e1877286`. API download link: `https://zenodo.org/api/records/10121689/files/evangowan/paleo_sea_level-V2.1.zip/content`. [Zenodo API 10121689](https://zenodo.org/api/records/10121689)
- V2.0.1 file: `evangowan/paleo_sea_level-V2.0.1.zip`, size 14072683 bytes, checksum `md5:26b1526348965358e20714842ae7a6dc`. [Zenodo API 8036475](https://zenodo.org/api/records/8036475)
- The same snapshot is also on GitHub at tag V2.1 (`https://github.com/evangowan/paleo_sea_level/tree/V2.1`). GitHub's standard tag archive is `https://github.com/evangowan/paleo_sea_level/archive/refs/tags/V2.1.zip`. That URL follows GitHub's usual pattern, and I did not download it. [GitHub release V2.1](https://github.com/evangowan/paleo_sea_level/releases/tag/V2.1)
- The V2.1 tree holds 293 `calibrated.txt` files and 293 `.ods` files under `sea_level_data/`. Its top-level regions on master are Antarctica, Australia, Caribbean, East_Asia, Eurasian_Arctic, Europe, Greenland, North_America_Arctic, North_America_Atlantic, Pacific_Islands, Proxy_Based_Sea_Level, South_Asia and Southeast_Asia. [GitHub tree API V2.1](https://api.github.com/repos/evangowan/paleo_sea_level/git/trees/V2.1?recursive=1); [sea_level_data](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data)
- The `data.ods` header row, read from `sea_level_data/Greenland/Ammassalik/data.ods` at V2.1, has these columns: Region, Dating_Method, LAB_ID, Latitude, Longitude, age, error, Material, Curve, Reservoir_age, Reservoir_error, type, RSL, RSL_2sigma_upper, RSL_2sigma_lower, Reference. [data.ods](https://github.com/evangowan/paleo_sea_level/blob/V2.1/sea_level_data/Greenland/Ammassalik/data.ods)
- A sample `calibrated.txt` row (no header): `SUERC-9421  65.728  -37.285  8053  114  0.0  5.65  0.34  0.34  LongEtal2008,LongEtal2011`. The columns appear to be lab ID, latitude, longitude, calibrated age, age uncertainty, type code, RSL, and upper and lower RSL errors, followed by BibTeX reference keys. The column meanings are my reading and are not documented in the readme. [calibrated.txt](https://github.com/evangowan/paleo_sea_level/blob/V2.1/sea_level_data/Greenland/Ammassalik/calibrated.txt)
- The readme says: "The main database is located in the sea_level_data directory. All of the files are generated automatically using the scripts in the scratch datasets folder and the calibration folder". [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- `GIS/grab_points.sh` builds an all-points file, `GIS/sl_points.txt`. Its header is `latitude longitude region gia_region location lab_id indicator_type`, and sample indicator types are `terrestrial_limiting` and `marine_limiting`. The GIS readme says: "you need to run the script 'grab_points.sh' in order to create the file 'sl_points.txt' that is loaded by QGIS project." [GIS/readme.txt](https://github.com/evangowan/paleo_sea_level/blob/V2.1/GIS/readme.txt); [GIS/sl_points.txt](https://github.com/evangowan/paleo_sea_level/blob/V2.1/GIS/sl_points.txt)
- References are BibTeX files: `latex/references.bib`, `GIS/delta_r_references.bib` and `proxy_based_sea_level/proxy_references.bib`. [GitHub tree API V2.1](https://api.github.com/repos/evangowan/paleo_sea_level/git/trees/V2.1?recursive=1)
- The zip also bundles GSHHG coastlines and WDBII borders as shapefiles under `GIS/coastlines/`, licensed separately (see the licence section), plus `GIS/region_bounds.shp` and `GIS/delta_r.shp`. [GitHub tree API V2.1](https://api.github.com/repos/evangowan/paleo_sea_level/git/trees/V2.1?recursive=1)
- A separate Greenland-only dataset exists: "Paleo Sea Level Proxies and Indicators for Greenland", version 1.0.1, published 2023-10-27, doi:10.5281/zenodo.10046154 (concept doi:10.5281/zenodo.8036551), licence cc-by-4.0. Its file is `Greenland_Sea_Level_spreadsheets.zip`, 126443 bytes, `md5:ef9ac412c18b72697f9db7e6c61e3c97`. The description reads verbatim: "This repository contains the spreadsheets containing the paleo sea level data in ODS spreadsheet and tab delimited text formats. I also included the bibtex file that has all of the references used in the spreadsheet. For updates, please go to the main GAPSLIP database on Github". [Zenodo 10046154](https://zenodo.org/records/10046154)
- A PDF report plots every record: "Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP) Report", version 2.0, 2023-05-11, doi:10.5281/zenodo.7923608, cc-by-4.0. Its file is `GAPSLIP_report.pdf`, 24378003 bytes, `md5:cd73c38a6c1bfac369090d5d11a44c22`. [Zenodo 7923608](https://zenodo.org/records/7923608)

### Inferences
- An importer has to walk the 293 per-location folders, or run `grab_points.sh`, to build one table. The `.ods` files hold the richest fields (dating method, material, reservoir correction and the `type` column). The importer can read them with Python `pandas` plus `odfpy`, which the readme lists as dependencies.
- The tidy schema (latitude, longitude, age, RSL, 2-sigma errors, type and reference keys) maps cleanly onto point features for a GeoJSON or GeoParquet layer.

### Gaps
- Zenodo gives no checksums for individual files inside the zip, and no consolidated data file exists.
- I did not download the 16 MB zip, so I have not confirmed that it matches the V2.1 tag tree byte for byte. Zenodo's GitHub integration normally archives the tag snapshot.
- No NOAA NCEI, PANGAEA or figshare copy of GAPSLIP turned up.

## Citation the provider asks for

### Takeaway
The readme asks users to cite three papers: Gowan 2023 (GEUS Bulletin), Gowan et al. 2022 (Nature Communications reply) and Gowan et al. 2021 (Nature Communications). Good practice adds the Zenodo dataset DOI for the version used. Each record also carries reference keys to its original source paper.

### Cited Findings
- Verbatim from the readme: "If you use the GAPSLIP archive, please acknowledge using the following references.
  Gowan, E.J., 2023. Paleo sea-level indicators and proxies from Greenland in the GAPSLIP database and comparison with modelled sea level from the PaleoMIST ice-sheet reconstruction. GEUS Bulletin, 53, 17p. https://doi.org/10.34194/geusb.v53.8355
  Gowan, E.J., Zhang, X., Khosravi, S., Rovere, A., Stocchi, P., Hughes, A.L., Gyllencreutz, R., Mangerud, J., Svendsen, J.I. and Lohmann, G., 2022. Reply to: Towards solving the missing ice problem and the importance of rigorous model data comparisons. Nature communications, 13(1), pp.1-5. https://doi.org/10.1038/s41467-022-33954-x
  Gowan, E.J., Zhang, X., Khosravi, S., Rovere, A., Stocchi, P., Hughes, A.L.C., Gyllencreutz, R., Mangerud, J., Svendsen, J.-I., and Lohmann, G., 2021. A new global ice sheet reconstruction for the past 80000 years. Nature Communications, 12, 1199. https://doi.org/10.1038/s41467-021-21469-w" [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- Zenodo lists the dataset as "evangowan/paleo_sea_level: Version 2.1", creator Evan James Gowan, 2023, doi:10.5281/zenodo.10121689. [Zenodo 10121689](https://zenodo.org/records/10121689)
- The readme asks users of the IMCalc port to cite Lorscheid, T. and Rovere, A., 2019, Open Geospatial Data, Software and Standards 4, doi:10.1186/s40965-019-0069-8. [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)

### Inferences
- A suitable attribution line for the atlas: "Relative sea-level observations: GAPSLIP V2.1 (Gowan 2023, doi:10.5281/zenodo.10121689; Gowan 2023 GEUS Bulletin 53, doi:10.34194/geusb.v53.8355), licensed CC BY-SA 4.0." The per-point `Reference` keys can link each feature in an inspector to its original study.

### Gaps
- The provider gives no preformatted citation for the Zenodo dataset itself beyond the Zenodo record metadata.

## Licence: name, URL, and what it permits

### Takeaway
The licences conflict. The `LICENSE.txt` that ships in the repository and in every snapshot since October 2022 is CC BY-SA 4.0 (Attribution-ShareAlike), but the Zenodo metadata says CC BY 4.0 for V2.1 and "other-open" for V2.0.1. Plan for CC BY-SA 4.0, the stricter reading, unless the author confirms CC BY. Both licences allow redistribution, derived products, format conversion and commercial use. Under BY-SA, a published GeoJSON or GeoParquet copy, or a derived points database, must also carry CC BY-SA 4.0.

### Cited Findings
- `LICENSE.txt` opens with "Attribution-ShareAlike 4.0 International" at tag V2.0.1, at tag V2.1, on master and on the `v2.2` branch. The file was added in commit fdaec98d ("added license", 2022-10-05). [LICENSE.txt at V2.1](https://github.com/evangowan/paleo_sea_level/blob/V2.1/LICENSE.txt); [commit history of LICENSE.txt](https://github.com/evangowan/paleo_sea_level/commits/master/LICENSE.txt)
- GitHub's licence detection reports `cc-by-sa-4.0`, "Creative Commons Attribution Share Alike 4.0 International". [GitHub API repo](https://api.github.com/repos/evangowan/paleo_sea_level)
- The Zenodo V2.1 record metadata gives the licence as `cc-by-4.0` (Creative Commons Attribution 4.0 International). [Zenodo API 10121689](https://zenodo.org/api/records/10121689)
- The Zenodo V2.0.1 record metadata gives the licence as `other-open`. [Zenodo API 8036475](https://zenodo.org/api/records/8036475)
- The Greenland subset (Zenodo 10046154), the GAPSLIP report (Zenodo 7923608) and the PaleoMIST comparison reports (Zenodo 7923553) are all `cc-by-4.0` on Zenodo. [Zenodo 10046154](https://zenodo.org/records/10046154); [Zenodo 7923608](https://zenodo.org/records/7923608); [Zenodo 7923553](https://zenodo.org/records/7923553)
- The GEUS Bulletin article says: "This work is licensed under a Creative Commons Attribution 4.0 International License." [GEUS Bulletin article page](https://geusbulletin.org/index.php/geusb/article/view/8355)
- Licence URL: https://creativecommons.org/licenses/by-sa/4.0/ (CC BY-SA 4.0); for CC BY, https://creativecommons.org/licenses/by/4.0/.
- CC BY-SA 4.0 Section 3(b), verbatim from the shipped LICENSE.txt: "ShareAlike. In addition to the conditions in Section 3(a), if You Share Adapted Material You produce, the following conditions also apply. 1. The Adapter's License You apply must be a Creative Commons license with the same License Elements, this version or later, or a BY-SA Compatible License. 2. You must include the text of, or the URI or hyperlink to, the Adapter's License You apply. [...] 3. You may not offer or impose any additional or different terms or conditions on, or apply any Effective Technological Measures to, Adapted Material that restrict exercise of the rights granted under the Adapter's License You apply." [LICENSE.txt at V2.1](https://github.com/evangowan/paleo_sea_level/blob/V2.1/LICENSE.txt)
- Section 4 (Sui Generis Database Rights), verbatim: "a. for the avoidance of doubt, Section 2(a)(1) grants You the right to extract, reuse, reproduce, and Share all or a substantial portion of the contents of the database; b. if You include all or a substantial portion of the database contents in a database in which You have Sui Generis Database Rights, then the database in which You have Sui Generis Database Rights (but not its individual contents) is Adapted Material, including for purposes of Section 3(b); and c. You must comply with the conditions in Section 3(a) if You Share all or a substantial portion of the contents of the database." [LICENSE.txt at V2.1](https://github.com/evangowan/paleo_sea_level/blob/V2.1/LICENSE.txt)
- Section 3(a) attribution, verbatim excerpt: "If You Share the Licensed Material (including in modified form), You must: a. retain [...] identification of the creator(s) [...] a copyright notice; a notice that refers to this Public License; a notice that refers to the disclaimer of warranties; a URI or hyperlink to the Licensed Material to the extent reasonably practicable; b. indicate if You modified the Licensed Material and retain an indication of any previous modifications; and c. indicate the Licensed Material is licensed under this Public License, and include the text of, or the URI or hyperlink to, this Public License." Section 3(a)(2) adds: "it may be reasonable to satisfy the conditions by providing a URI or hyperlink to a resource that includes the required information." [LICENSE.txt at V2.1](https://github.com/evangowan/paleo_sea_level/blob/V2.1/LICENSE.txt)
- Bundled third-party material, verbatim from the readme: "The GIS folder contains global coastlines and borders from GSHHG, which is licensed under GNU Lesser General Public License version 3." The tree contains `GIS/coastlines/COPYING.LESSERv3` and `GIS/coastlines/LICENSE.TXT`. [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md); [GitHub tree API V2.1](https://api.github.com/repos/evangowan/paleo_sea_level/git/trees/V2.1?recursive=1)
- The IMCalc Coastal Points Database is not bundled. The readme says it "needs to be downloaded from the IMCalc Sourceforge page". [readme.md](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)

### Inferences
- Redistribution is permitted under either licence, with attribution and a licence link.
- Derived products are permitted. Under BY-SA, the share-alike condition applies to "Adapted Material" that the atlas shares. A GeoJSON or GeoParquet re-export of GAPSLIP points, a filtered subset, or a points layer served as tiles is adapted or copied GAPSLIP material, so publish it under CC BY-SA 4.0 and mark it as modified.
- A model-data misfit statistic or a validation report that only uses GAPSLIP as a check probably does not itself contain GAPSLIP material, so share-alike would not reach it. That judgement depends on how much of the data the output reproduces, and it is not legal advice.
- Under Section 4(b), if the atlas puts all or a substantial part of GAPSLIP into its own feature database and publishes it, the BY-SA terms apply to that database as a whole but not to its individual non-GAPSLIP contents. Keep GAPSLIP points in a separate layer and separate export files with their own licence tag, so the CC BY-SA terms do not spread to other atlas layers.
- Neither licence has a non-commercial clause.
- The atlas does not need the bundled GSHHG coastlines. The importer should ignore `GIS/coastlines/` so that no LGPL-3.0 material ends up in published outputs.
- The original studies: GAPSLIP re-expresses published measurements (coordinates, ages, elevations) with citations. Facts themselves are generally not copyrightable, and GAPSLIP's licence covers its compilation. The upstream HOLSEA regional databases may carry their own licences, but GAPSLIP re-entered and recalibrated the data, so the atlas's direct obligation runs to GAPSLIP's licence. Per-record citation of the source studies is still scholarly good practice.
- Before release, record the Zenodo/GitHub licence conflict in the source record and ask the author which licence governs. The brief forbids contacting anyone, so that step is for the project owner.

### Gaps
- Which licence the author intends is unresolved. The primary documents disagree (repository LICENSE.txt CC BY-SA 4.0; Zenodo V2.1 CC BY 4.0; Zenodo V2.0.1 "other-open"), and nothing I found explains the difference.
- I did not check the licences of the upstream HOLSEA regional databases and other source compilations. They are scattered across many journal supplements, and no single primary statement covers them.

## Number of records

### Takeaway
No official total for V2.1 appears in the readme or on Zenodo. My count of non-blank rows across the V2.1 `calibrated.txt` files is 11,924 records in 293 location folders. A JpGU 2024 abstract by the author reportedly gives "over 14,700 data points from over 1600 studies" as of 1 February 2024, which presumably includes unreleased data from the development branch. The Greenland subset has 1,019 records.

### Cited Findings
- Greenland subset, from Ghub's description of the GAPSLIP-derived Greenland dataset: "The dataset includes 1019 data points, with 647 marine limiting points, 276 index points, and 96 terrestrial limiting points." [Ghub resource 5262](https://theghub.org/resources/5262/about)
- JpGU 2024 session MIS12-22, "The Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP) and application to assess past ice sheets", by Evan James Gowan (Kumamoto University). The search-engine extract of the abstract reads "over 14,700 data points from over 1600 studies" as of 1 February 2024. The page itself redirected to a JavaScript-only portal, so I could not read the abstract directly. [JpGU 2024 MIS12-22](https://confit.atlas.jp/guide/event/jpgu2024/subject/MIS12-22/date)
- My own count: the V2.1 tag tree has 293 `calibrated.txt` files under `sea_level_data/`, and their non-blank lines total 11,924. This figure comes from the GitHub raw files and is not a provider statement. Two of the 293 paths are under `Proxy_Based_Sea_Level`. [GitHub tree API V2.1](https://api.github.com/repos/evangowan/paleo_sea_level/git/trees/V2.1?recursive=1)

### Inferences
- The gap between about 11,900 rows in V2.1 and the 14,700 cited at JpGU in February 2024 suggests the unreleased `v2.2` branch holds about 2,800 or more extra records. This depends on both counts using the same unit, which I could not confirm.
- The atlas should count records itself at import time and store that number, plus counts by `type` (index, marine limiting, terrestrial limiting), in the source record.

### Gaps
- The provider gives no official record count for V2.1 or for any type breakdown beyond Greenland.
- I could not verify the JpGU figure against the abstract page because of the redirect.
