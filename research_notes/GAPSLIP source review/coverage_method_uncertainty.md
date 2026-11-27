# GAPSLIP: coverage, compilation method and published uncertainty

Identity note. "GAPSLIP" is an exact match. It is the Global Archive of Paleo Sea Level Indicators and Proxies, compiled and maintained by one researcher, Evan J. Gowan (Kumamoto University). It is not HOLSEA, WALIS or a multi-author consortium product. The only peer-reviewed description is a Greenland-focused paper in GEUS Bulletin (Gowan 2023). There is no global data descriptor paper (ESSD, Scientific Data or similar) for GAPSLIP; a search for one found nothing. [GitHub README](https://github.com/evangowan/paleo_sea_level); [Gowan 2023, GEUS Bulletin 53, 8355](https://doi.org/10.34194/geusb.v53.8355)

Method note on counts. The README and papers give no global record count for the current release. I counted the records myself in a shallow clone of the public repository (latest commit 2023-11-14, tag V2.1), using the `calibrated.txt` file in each subregion folder under `sea_level_data/`. The column layout (sample, lat, lon, median age, age uncertainty, indicator type, RSL, upper, lower, references) and the type codes (-1 marine limiting, 0 index point, 1 terrestrial limiting) come from `calibrate/calibrate.sh` and `latex/python/sea_level_indicator_types.py` in that repository. These counts are my own derivation, not published figures. Where the notes say "repo count", this is what they mean. [Repository](https://github.com/evangowan/paleo_sea_level)

## Spatial coverage: regions, sites, records, gaps

### Takeaway
GAPSLIP covers 12 regions plus a separate proxy folder. It is dense in formerly glaciated North America, Greenland, northern Europe, the Russian Arctic and Australia. It has no data at all for Africa, South America, the Mediterranean, western North America, the Indian Ocean coast outside the Ganges delta, or the Pacific coast of Asia south of Japan except a few sites. The public V2.1 data hold about 9,981 geological records in 291 subregions. That falls to about 8,875 after removing duplicate copies of the same samples (see below). A 2024 conference abstract claims more than 14,700 data points, which the public repository does not show.

### Cited Findings
- README coverage statement. "As of version 2.0, the archive contains data for the last 15,000 years for eastern North America, Greenland, the Baltic and North Seas in Europe, northern Russia, southeastern Asia, Australia and Antarctica. I have also included data in select locations outside of these areas that provide sea level proxies for Marine Isotope Stage 4 and 3 and the Last Glacial Maximum (i.e. 80,000-15,000 years ago)". [GitHub README](https://github.com/evangowan/paleo_sea_level)
- The Zenodo report for version 2.0 describes the same scope as "late deglacial (< 13,000 years before present) and Holocene data from" eastern North America, Greenland, Baltic Sea, North Sea, northern Russia, southeastern Asia, Australia and Antarctica, plus "MIS 2-4 data from locations around the world". It is licensed CC BY 4.0. Note the README says 15,000 years and the report says 13,000 years. [Zenodo GAPSLIP Report v2.0](https://zenodo.org/records/7923608)
- The GEUS paper says version 2.0 has "data derived from over 1000 studies". Besides Greenland, it incorporates "HOLSEA and HOLSEA-compatible databases for eastern Canada (Vacchi et al. 2018), eastern United States (Engelhart & Horton 2012), the Baltic Sea (Rosentau et al. 2021), North Sea (Vink et al. 2007), northern Russia (Baranskaya et al. 2018), Southeast Asia (Mann et al. 2019), Australia (Larcombe et al. 1995; Belperio et al. 2002; Sloss et al. 2007; Lewis et al. 2013), and Antarctica (Briggs & Tarasov 2013; Ishiwa et al. 2021). Data from the LGM and Marine Isotope Stages 3 and 4 (70 000–27 000 yr BP) are also included (Gowan et al. 2022)". [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Greenland: "In total, there are 1019 data points, which were split into 47 subregions to minimise a possible gradient in the GIA signal and to ensure that data cluster geographically". The repo count for Greenland matches exactly (1,019 records, 47 subregions). [Gowan 2023, section 2.2](https://doi.org/10.34194/geusb.v53.8355)
- A JpGU 2024 abstract by Gowan, as shown in a search-result snippet, says that as of 1 February 2024 GAPSLIP held "over 14,700 data points from over 1600 studies". I could not open the abstract page itself; the fetch was blocked, so this figure is unverified. [JpGU 2024 session MIS12 listing](https://confit.atlas.jp/guide/event/jpgu2024/subject/MIS12-22/date)
- Regions are defined by a polygon shapefile, `GIS/region_bounds.shp`, "the regions I use to group the paleo sea level proxies". Region and reservoir correction are assigned to each point with a QGIS tool. [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Per-region breakdown. Repo count at V2.1, excluding the `Proxy_Based_Sea_Level` folder. "Sub" is the number of subregions and "≤10 m" is index points whose vertical range is 10 m or less. [Repository](https://github.com/evangowan/paleo_sea_level)

  | Region | Sub | Records | Index | ≤10 m | Marine lim. | Terr. lim. |
  |---|---|---|---|---|---|---|
  | Australia | 45 | 2,095 | 1,731 | 1,117 | 351 | 13 |
  | Europe (Baltic, North Sea) | 72 | 1,636 | 718 | 718 | 370 | 548 |
  | North America Atlantic | 38 | 1,617 | 832 | 831 | 387 | 398 |
  | East Asia | 10 | 1,229 | 27 | 1 | 1,200 | 2 |
  | Greenland | 47 | 1,019 | 276 | 211 | 647 | 96 |
  | Southeast Asia | 18 | 611 | 330 | 244 | 155 | 126 |
  | Eurasian Arctic | 33 | 605 | 370 | 357 | 151 | 84 |
  | Antarctica | 12 | 331 | 47 | 47 | 169 | 115 |
  | North America Arctic (Hudson Bay, Ungava) | 11 | 329 | 64 | 59 | 179 | 86 |
  | Pacific Islands (Tahiti, Vanuatu, Mururoa) | 3 | 298 | 287 | 0 | 11 | 0 |
  | Caribbean (Barbados only) | 1 | 204 | 204 | 151 | 0 | 0 |
  | South Asia (Ganges Delta only) | 1 | 7 | 2 | 2 | 5 | 0 |
  | Total | 291 | 9,981 | 4,888 | 3,738 | 3,625 | 1,468 |

- Duplicates inside the count. East Asia holds six folders for Kikaijima, each with the same 199 samples: `Kikaijima` plus `Kikaijima_1.7_mm` to `Kikaijima_2.3_mm`, which are alternative uplift-rate corrections. Australia holds alternative interpretations of the same cores, `Bonaparte_Gulf_SLI_Ishiwa2019`, `Bonaparte_Gulf_SLI_Yokoyama2000` and two Sahul Shelf equivalents. Removing these alternatives leaves about 8,875 records. The README's version 1.1 note confirms that the Bonaparte Gulf alternates are deliberate: "Added some new LGM sites (including alternate Bonaparte Gulf interpretations)". [Repository](https://github.com/evangowan/paleo_sea_level); [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Separate proxy folder. `sea_level_data/Proxy_Based_Sea_Level` (1,943 rows, Karimata Strait and Bab-el-Mandeb) and the top-level `proxy_based_sea_level` folder hold proxy reconstructions, not geological indicators. The README says "The proxy records are generally based on oxygen isotope measurements of foraminifera taken from deep sea sediment curves" and "For now, I am keeping this separate from the main sea level database". [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Latitude split (repo count, 9,981 records): 2,581 tropical (|lat| < 23.5°), 5,209 mid-latitude, 2,191 polar (≥ 60°). 2,926 are in the southern hemisphere. Most tropical records come from northern Australia (Cairns, Townsville, Hydrographers Passage, Bonaparte Gulf), Southeast Asia, Barbados, Tahiti and Vanuatu. [Repository](https://github.com/evangowan/paleo_sea_level)
- Gaps (repo count): zero records in bounding boxes for Africa, South America, the Mediterranean and the North American Pacific coast. There is no folder for the British Isles. The final commit note reads "started adding British and Irish region references, which will be for version 2.2", and no version 2.2 was published. [Repository commit log](https://github.com/evangowan/paleo_sea_level)

### Inferences
- In GIA terms, near-field coverage (Laurentide, Fennoscandian, Barents-Kara and Greenland margins) is good. Intermediate-field coverage is good on the US Atlantic coast and the North Sea. Far-field coverage is good only in Australia and Southeast Asia. There is no far-field Holocene data from Africa, South America, the Indian Ocean or most Pacific islands. These are the regions where ICE-6G_C and GLAC-1D differ through ocean loading and equatorial ocean siphoning, so an atlas cannot test model shorelines there with GAPSLIP.
- Users should treat "records" and "sites" with care. Duplicated alternatives inflate raw counts by about 11 percent, and in East Asia about 80 percent of the records are copies of one site.
- The 14,700 figure probably reflects an unpublished working copy, a different counting method, or both. The public archive should be taken as about 9,000 to 10,000 geological records unless a newer release appears.

### Gaps
- No published per-region table exists for the whole database. The breakdown above is my own count from the repository, not an author figure.
- The number of distinct "sites" in the HOLSEA sense is unknown. GAPSLIP groups data into subregions, not sites, and I did not cluster coordinates.
- Whether a version newer than 2.1 exists anywhere is unknown. Zenodo and GitHub show nothing after 14 November 2023, and the 2024 abstract implies more data than the public archive holds.

## Temporal coverage: oldest and youngest records, LGM and deglaciation sampling

### Takeaway
The archive is mainly Holocene. About 78 percent of geological records are 12 ka or younger. LGM and early deglacial (15 to 26 ka) records number about 610, nearly all far-field: Australia, Barbados, Sunda Shelf, Vanuatu. In formerly glaciated regions the record effectively starts with deglaciation, after about 14 to 12 ka. Ages run from 0 to about 440 ka, but everything older than about 30 ka comes from a handful of uplifted coral or tectonic sites.

### Cited Findings
- Age convention. The GEUS paper reports ages "as kyr BP (thousands of years before present, where present is defined as the year 1950)". [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Age counts. Repo count of calibrated median ages, 9,981 geological records, with the count after removing duplicates in brackets. [Repository](https://github.com/evangowan/paleo_sea_level)
  - Older than 12 ka: 2,199 (1,613 deduplicated), of which index points 1,180 (1,076).
  - Older than 15 ka: 1,647 (1,072), of which index points 791 (696).
  - Older than 20 ka: 1,233 (716), of which index points 467 (416).
  - Older than 26 ka: 944 (462).
  - 12 ka or younger: 7,782.
- 2 kyr bins, all 9,981 records: 0-2 ka 1,265; 2-4 ka 1,264; 4-6 ka 1,399; 6-8 ka 1,877; 8-10 ka 1,205; 10-12 ka 772; 12-14 ka 369; 14-16 ka 259; 16-18 ka 129; 18-20 ka 209; 20-22 ka 146; 22-24 ka 78; 24-26 ka 65; 26-30 ka 100; 30-50 ka 342; older than 50 ka 502. [Repository](https://github.com/evangowan/paleo_sea_level)
- The 18 to 26 ka records come mostly from Hydrographers Passage (117) and Cairns (116) on the Great Barrier Reef, Bonaparte Gulf (68, plus 66 in the Ishiwa 2019 alternate), Barbados (48), Sunda Shelf (26) and Vanuatu (13). The Eurasian Arctic, Japan and the Ganges Delta each contribute fewer than 10. [Repository](https://github.com/evangowan/paleo_sea_level)
- Youngest and oldest: minimum median age 0 yr BP (290 records younger than 500 yr BP). The maximum is about 439 ka (Kikaijima), and Australia reaches 83 ka. The oldest record in North America Arctic is 11.9 ka, in Europe 17.5 ka and in Greenland mostly after 12 ka. [Repository](https://github.com/evangowan/paleo_sea_level)
- The Greenland paper compares data only from about 12 ka onward. All its plots span 12 to 0 kyr BP. [Gowan 2023, Figs. 5 and 6](https://doi.org/10.34194/geusb.v53.8355)
- Authors' own statement about the LGM: "No standardised database exists for the LGM". [Gowan et al. 2022, reply in Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC9592598/)

### Inferences
- An atlas spanning 20,000 BCE (about 22 ka BP) to today can use GAPSLIP for a reasonable check of Holocene shorelines in the covered regions. Near-field shorelines between 22 and 14 ka have almost no GAPSLIP support, because the land was under ice or the record is missing. LGM checks would rest on about a dozen far-field locations.
- Records older than 30 ka exceed the atlas time range and can be filtered out.

### Gaps
- No published author statistics exist on age distribution. All numbers above are my own repo counts.

## Compilation method

### Takeaway
GAPSLIP is a single-author compilation built for GIA model-data comparison. For most regions it imports published HOLSEA or HOLSEA-compatible regional databases. For Greenland and the LGM/MIS 3 sites, the author compiled data himself. The author says plainly that the Greenland part is "not done with the same level of rigour as a HOLSEA-style database". GAPSLIP keeps fewer fields than HOLSEA. All radiocarbon ages were recalibrated uniformly with OxCal 4.4.4 using IntCal20, SHCal20 and Marine20, with reservoir corrections from the Calib database. Records are classified as index points, marine limiting or terrestrial limiting. Indicative ranges come from the original studies, or from IMCalc for beach deposits.

### Cited Findings
- Purpose and format: "The database format contains fewer fields than the HOLSEA data sets, as it is intended to be used in conjunction with comparisons with modelled sea level from GIA. The initial construction of this database structure began during previous GIA assessment studies (Gowan et al. 2016b, 2021)". [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Rigour compared with HOLSEA: "This compilation is not done with the same level of rigour as a HOLSEA-style database, but rather is an interim product that will be replaced when such a study becomes available". This refers to the Greenland compilation. [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Origin of the data: "Much of the data here was compiled by the HOLSEA project." [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Author and contributions: "E.J.G compiled the sea level proxy data, performed the analysis and wrote the paper." [Gowan 2023, Author contributions](https://doi.org/10.34194/geusb.v53.8355)
- Greenland literature search: "a comprehensive list of studies that have sea-level data is contained in Lecavalier et al. (2014). All of the references listed in that paper were checked and the relevant data were included. Radiocarbon date lists from laboratories that frequently published data from Greenland were also checked. I conducted a literature search to find papers published after Lecavalier et al. (2014)." [Gowan 2023, section 2.2](https://doi.org/10.34194/geusb.v53.8355)
- Classification: "marine-limiting points (where sea level was located above the elevation of the sample), terrestrial-limiting points (where sea level was located below the elevation of the sample), and sea-level indicators (also called index points) that provide an estimate of past sea-level position within a certain elevation range". [Gowan 2023, section 2.2](https://doi.org/10.34194/geusb.v53.8355)
- Rules for assigning indicative meaning in Greenland, quoted from section 2.3 of [Gowan 2023](https://doi.org/10.34194/geusb.v53.8355):
  - "In cases where samples are in littoral deposits, they can only be judged as marine limiting".
  - "archaeological and terrestrial deposits can only indicate that sea level was below the elevation of the sample".
  - "Redeposited shells in diamicton and glacial till generally cannot be used as proxies because the geological context cannot be determined".
  - Shells with little context "are included as marine-limiting indicators". "Where the shells are reported from beach or beach ridge deposits, it is possible to infer a sea-level index point. In these cases, the programme IMCalc was used to produce the uncertainty range (Lorscheid & Rovere 2019). This programme uses models of tidal range and wave heights to infer the uncertainty of the indicative meaning of the deposits".
  - Driftwood from Funder et al. (2011a) was "conservatively" included "as marine limiting, after subtracting 2 m from the reported elevation".
- IMCalc is bundled. The author ported it from Java to Python and says it is used "In some cases ... to calculate the indicative meaning of sea level indicators". The Coastal Points Database it needs must be downloaded separately. [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Location estimation: "In some cases, the locations of the data were not explicitly stated ... I used Google Earth™ to estimate the location in these cases. The location provided by Google Earth may have uncertainties in the order of 10s of km in places", because of inaccurate GSHHG coastlines in Greenland. [Gowan 2023, section 2.2](https://doi.org/10.34194/geusb.v53.8355)
- Uniform recalibration: "All radiocarbon dates have been recalibrated using OxCal (Bronk Ramsey 2009) using the latest calibration curves (Heaton et al. 2020; Hogg et al. 2020; Reimer et al. 2020)". [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Version 2.0 used "OxCal version 4.4.4, using IntCal20 for Northern Hemisphere terrestrial material, SHCal20 for Southern Hemisphere terrestrial material, and Marine20 for marine material." On reservoir corrections: "Because of major changes to the marine reservoir corrections with Marine20, it was necessary to change the reservoir correction for all of the datasets" and "The reservoir age data are derived from the Calib archive." [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Fractionation: early laboratories often did not normalise to δ13C = −25‰, which for marine carbonates "equates to a roughly 400 year offset if not corrected". Where a correction was needed the author "used the estimated values of δ13C listed in Stuiver & Polach (1977)". Laboratory procedures are documented in a separate repository, `evangowan/radiocarbon_labs`. [Gowan 2023, section 2.4](https://doi.org/10.34194/geusb.v53.8355)
- Greenland reservoir ages: ΔR = 39 ± 107 yr (western Greenland, Baffin Bay, Davis and Nares Straits) and −51 ± 71 yr (eastern and northern Greenland), from Calib map numbers listed in Table 2. [Gowan 2023, Table 2](https://doi.org/10.34194/geusb.v53.8355)
- Dating methods for Greenland: radiocarbon 990 points, OSL 11, cosmogenic 10Be 15, age models 2. [Gowan 2023, section 2.4](https://doi.org/10.34194/geusb.v53.8355)
- Pipeline: version 2.0.1 added "a workflow to automatically move the data from scratch files into the main database, adding the information on the regions and reservoir corrections". [Zenodo v2.0.1 release](https://zenodo.org/records/8036475)
- Exclusions: "The GAPSLIP database also excludes marine limit-data that may not be possible to directly date using radiocarbon." [Gowan 2023, section 4.3](https://doi.org/10.34194/geusb.v53.8355)
- No tectonic correction in Greenland: "this compilation does not take into account the possibility of tectonically-induced elevation changes, such as the suspected magnitude >8 earthquake that happened in the Early Holocene in southern Greenland". [Gowan 2023, section 2.2](https://doi.org/10.34194/geusb.v53.8355)
- Version history (README): 1.0 on 23 February 2021; 1.1 on 5 November 2021 (new LGM sites, Bonaparte Gulf alternates, some large-uncertainty LGM/MIS 3 points restored from marine limiting to index ranges); 1.2 on 15 March 2022 (Baltic update, North Sea); 1.3 on 4 July 2022 (Antarctic Holocene and MIS 3); 2.0 on 11 May 2023 (code rewrite, all data recalibrated, Greenland and Australia added); 2.1 (proxy folder, Greenland fixes). [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Version 2.1 on Zenodo, published 14 November 2023: DOI 10.5281/zenodo.10121689. It is the latest record reachable from the 2.0.1 record's "latest" link. [Zenodo v2.1](https://zenodo.org/records/8036475/latest)
- A later Greenland spreadsheet note says new reservoir ages had not been incorporated into GAPSLIP as of 1 October 2024. This comes from a search snippet; I did not open the record. [Zenodo Greenland spreadsheet](https://zenodo.org/records/10046154)

### Inferences
- For regions imported from HOLSEA-style databases, indicative meanings and screening presumably follow those source databases. GAPSLIP discards many of their fields, so the original HOLSEA record is the better source when full metadata matter.
- The archive has no documented screening rules for the whole database, such as rejection lists, outlier flags or quality scores. Quality control consists of the classification rules above, applied by one person.

### Gaps
- For imported regional databases, it is not documented whether indicative meanings were kept as published or reinterpreted. The paper says these databases were "incorporated" without detail.
- How the LGM and MIS 3 far-field sites were interpreted is not documented in a descriptor. It is spread across Gowan et al. 2021 and 2022 and the Zenodo reports.
- No list of rejected or excluded records was found.

## Published uncertainty and known systematic issues

### Takeaway
GAPSLIP reports age uncertainty at 2σ: calibrated ranges for radiocarbon, and 1σ values doubled for other dating methods. Vertical uncertainty is the published value when the method is described. Otherwise the author applies a fallback: ±1 m below 5 m elevation, and ±20 percent of elevation above that, capped at ±10 m. In the public data the median 2σ age uncertainty is about 350 yr, and the median vertical range of index points is about 6.4 m. The author flags undated or legacy elevations, location errors of tens of kilometres, tectonics, unmodelled sediment loading before 12 ka, and missing GIA processes. Sediment compaction and palaeotidal change are not discussed at all.

### Cited Findings
- Age uncertainty: "All of the data, including calibrated radiocarbon dates, are displayed at 2σ limits." [Gowan 2023, section 2.4](https://doi.org/10.34194/geusb.v53.8355)
- "The calibrated radiocarbon dates are recorded with 2-sigma uncertainties. In order to make the comparisons the same, the calibration script also takes other dates (which are recorded with 1-sigma uncertainties in the database) and converts them to use 2-sigma limits. All of the 'calibrated.txt' dates have 2-sigma uncertainty ranges." [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Vertical uncertainty rule: "In studies where the method used to determine elevation is clearly described, I have used the reported elevation uncertainty. However, the vast majority of the studies incorporated into the database do not report uncertainties, the datum used for the elevation, the tidal range or details on how the elevation was measured. In these cases, I have applied an uncertainty based on the recommendations in Rovere et al. (2016). For reported elevations less than 5 m, an uncertainty of ±1 m is applied. For reported elevations above 5 m, ±20% of the reported elevation is applied, up to a maximum of ±10 m. This level of uncertainty is justified, as it has been reported that some of the reported elevations of legacy Greenland data have errors in the order of 10 m (Woodroffe et al. 2014)." [Gowan 2023, section 2.3](https://doi.org/10.34194/geusb.v53.8355)
- IMCalc default: "in the absence of an input vertical uncertainty, my script will set the uncertainty to 20% of the measurement elevation, to a maximum of 10 m." [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Elevation measurement precision ranges from "differential GPS can achieve a precision of less than 10 cm" to "topographic maps can be in the order of metres". [Gowan 2023, section 2.3](https://doi.org/10.34194/geusb.v53.8355)
- Confidence level for vertical uncertainty: figure captions state "Data uncertainties are displayed at 2σ". Plots shade index points by whether their range is 10 m or less, and use darker green for ranges under 10 m "to emphasise their quality". [Gowan 2023, Figs. 2 and 5](https://doi.org/10.34194/geusb.v53.8355)
- Repo medians: 2σ age uncertainty 356 yr for index points, 372 yr for marine limiting and 225 yr for terrestrial limiting. The median vertical range (upper + lower) of index points is 6.4 m. 3,738 of the 4,888 index points have ranges of 10 m or less. [Repository](https://github.com/evangowan/paleo_sea_level)
- Location uncertainty: tens of kilometres in places. "This issue may introduce errors in the model-data comparison, depending on the gradient of the GIA response." [Gowan 2023, section 2.2](https://doi.org/10.34194/geusb.v53.8355)
- GIA gradient within a subregion: "Some of the locations contain data from a broad area where the gradient in the GIA signal is large. Therefore, the calculated sea level after deglaciation within a single location might have a large variations depending on the proximity to the centre of the ice load." [Gowan 2023, section 3.2](https://doi.org/10.34194/geusb.v53.8355)
- Pre-12 ka data: far-field proxies before about 12 kyr BP are "subject to uncertainties due to tectonics and sediment loading". Sources other than ice sheets and GIA add "an inherent uncertainty on sea level of several metres". [Gowan et al. 2022 reply](https://pmc.ncbi.nlm.nih.gov/articles/PMC9592598/)
- Large-uncertainty LGM data: "Such large uncertainties reduce the utility of these data to precisely define paleo sea level". [Gowan et al. 2022 reply](https://pmc.ncbi.nlm.nih.gov/articles/PMC9592598/)
- Reservoir effects: marine dates use regional ΔR from Calib. The README warns that "new reservoir ages will require that the radiocarbon dates be re-calibrated". Driftwood ages are treated as maximum ages because "the trees grew for an unknown time before deposition". [GitHub README](https://github.com/evangowan/paleo_sea_level); [Gowan 2023, section 2.3](https://doi.org/10.34194/geusb.v53.8355)
- Datum: data must be "reported relative to a known datum, usually mean sea level", but most legacy studies do not state the datum or tidal range. [Gowan 2023, section 2.3](https://doi.org/10.34194/geusb.v53.8355)
- Author's own improvement list: vertical uncertainties could be reduced "if more details on the survey techniques were found", or with "modern high-resolution topography data sets". Marine molluscs now classed as marine limiting might yield index ranges. Because the Greenland compilation relied on Lecavalier et al. (2014) for pre-2014 data, "it is possible that key studies containing additional proxies were omitted". [Gowan 2023, section 4.3](https://doi.org/10.34194/geusb.v53.8355)

### Inferences
- The fallback rule assigns ±10 m to any legacy sample above 50 m and ±1 m to low samples regardless of method, so stated uncertainties for legacy data are conventions, not measurements. An atlas should show these index points with their full range and not imply sub-metre precision.
- GIA model dependence enters the data only through the uplift-rate variants at Kikaijima (tectonic correction) and through grouping into subregions. The indicators themselves are not GIA-corrected. That is correct for testing ICE-6G_C and GLAC-1D.

### Gaps
- Sediment compaction is not mentioned in the GEUS paper, the README or the Zenodo descriptions. Its treatment for imported HOLSEA data presumably follows the source databases, but GAPSLIP does not say.
- Palaeotidal range change is not discussed. IMCalc uses modern tidal and wave models.
- No uncertainty budget breaks the vertical range into its parts (levelling, indicative range, sampling).

## Author comparisons with ICE-6G_C, GLAC-1D or other GIA models, and validation guidance

### Takeaway
The author uses GAPSLIP to test his own PaleoMIST 1.0 reconstruction run with the SELEN GIA code. I found no published comparison of GAPSLIP against ICE-6G_C ice or GLAC-1D. The closest is a PaleoMIST run using VM5a, the Earth model of ICE-6G_C. The author's guidance: compare calculated sea level at each indicator's location, treat limiting data as one-sided bounds, use far-field LGM data qualitatively, and do not let far-field data override near-field and glacial-geological evidence.

### Cited Findings
- Stated purpose: "This archive makes it possible to easily assess calculated sea level from GIA models." [Gowan 2023, Conclusions](https://doi.org/10.34194/geusb.v53.8355)
- The repository includes GMT scripts that plot modelled sea level against the data and build a LaTeX report. "More detailed model-data comparisons using the PaleoMIST reconstruction, as well as the calculated sea level" are on Zenodo. [GitHub README](https://github.com/evangowan/paleo_sea_level)
- The Zenodo report includes calculated sea level from PaleoMIST 1.0 "for the scenario where Hudson Bay remains ice free through Marine Isotope Stage 3", calculated "at 500 year time steps where the ice load was linearly interpolated between the original 2500 year time steps". [Zenodo GAPSLIP Report v2.0](https://zenodo.org/records/7923608)
- In the GEUS paper, PaleoMIST runs with three Earth models: default (120 km lithosphere, upper mantle 4 × 10^20 Pa s, lower mantle 4 × 10^22 Pa s), 60 km lithosphere, and "the VM5a viscosity model that is used by Peltier et al. (2015)". There is also a thicker-ice variant. Finding: "PaleoMIST requires a larger pre-Holocene ice volume than it currently has to match the sea-level highstands observed around Greenland, especially in southern Greenland." [Gowan 2023](https://doi.org/10.34194/geusb.v53.8355)
- ICE-6G_C appears in the GEUS paper only as background: the Tarasov and Peltier (2002) Greenland reconstruction "is also used in the global ICE-5G (Peltier 2004) and ICE-6G (Peltier et al. 2015) reconstructions". GLAC-1D is not mentioned. [Gowan 2023, section 1](https://doi.org/10.34194/geusb.v53.8355)
- The 2021 PaleoMIST paper tuned against "postglacial sea-level constraints from recent compilations": Vacchi et al. 2018, Baranskaya et al. 2018, Khan et al. 2019, Engelhart & Horton 2012, Hibbert et al. 2016, Mann et al. 2019, Hijma & Cohen 2019. It used "the sea level was calculated at the location of the indicator". It defined no numerical misfit statistic and adjusted shear stress "until a generally satisfactory fit was achieved". ICE-6G_C appears only as a reference; GLAC-1D is not mentioned. [Gowan et al. 2021, Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC7902671/)
- Far-field guidance from the 2022 reply to Yokoyama et al.: "This is why we used these proxies qualitatively to test our ice sheet reconstruction". Far-field records "should not be used in exclusion of glacial-geological and near-field sea level observations". "the solution to global ice volume at the LGM may be non-unique given the current constraints". The reply also admits a conversion error that had placed Cairns index points below rather than above the sample depth. [Gowan et al. 2022 reply](https://pmc.ncbi.nlm.nih.gov/articles/PMC9592598/)
- Model resolution warning: SELEN disc elements of about 34 km radius and spherical harmonic degree 256. Deep fjords may make the code treat ice as floating. [Gowan 2023, section 4.1](https://doi.org/10.34194/geusb.v53.8355)

### Inferences
- Atlas use differs from the author's. The author tests ice histories; the atlas would check shoreline positions derived from ICE-6G_C and GLAC-1D topography. The relevant check is the same comparison at a point: model RSL at the indicator's coordinates and age against the index range, with limiting points as one-sided bounds. No published GAPSLIP-based benchmark exists for either model, so the atlas would produce its own comparison.
- Subregions span strong GIA gradients and some locations are uncertain by tens of kilometres. Point comparisons in near-field fjords such as Greenland and Hudson Bay should therefore allow for horizontal position error, and the misfit should not be read as metre-scale.

### Gaps
- I found no quantitative misfit of ICE-6G_C or GLAC-1D against GAPSLIP from the author or anyone else.
- The PaleoMIST model-comparison reports on Zenodo (record 7923553) were not opened. They may hold more Earth-model variants but not ICE-6G_C or GLAC-1D ice, as far as the descriptions indicate.

## Relationship to other databases and versioning

### Takeaway
GAPSLIP draws on HOLSEA and HOLSEA-compatible regional databases and on PALSEA community work. The author calls his own Greenland compilation an interim product, to be replaced by a HOLSEA-standard one. It does not cover the Last Interglacial, which is WALIS's scope. Version 2.1 (November 2023) is the latest public release. The repository has had no commits since 14 November 2023, and a planned version 2.2 (British Isles) never appeared.

### Cited Findings
- PALSEA and HOLSEA context: "For the period after the LGM, there has been an effort by PALSEA to compile sea-level indicators and proxies in a standardised way through the associated HOLSEA (HOLocene relative SEA level) project (Khan et al. 2019). A standardised database for all of Greenland has yet to be published. The only data set currently available for Greenland that is considered to be compatible with the HOLSEA standards is that for isolation basins (Long et al. 2011)." [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Regional sources incorporated: Vacchi et al. 2018 (eastern Canada), Engelhart & Horton 2012 (US Atlantic), Rosentau et al. 2021 (Baltic), Vink et al. 2007 (North Sea), Baranskaya et al. 2018 (northern Russia), Mann et al. 2019 (Southeast Asia), several Australian compilations, and Briggs & Tarasov 2013 and Ishiwa et al. 2021 (Antarctica). [Gowan 2023, section 2.1](https://doi.org/10.34194/geusb.v53.8355)
- Acknowledgment: "This project was made possible through the wide efforts of the paleo sea level community, through the PALSEA group." The README links to the HOLSEA and PALSEA websites. [GitHub README](https://github.com/evangowan/paleo_sea_level)
- Supersession. Version 2.0.1 "gives this database a name" and is a rewrite. Version 2.1 is the newest Zenodo release. The repository's last commit (14 November 2023) reads "started adding British and Irish region references, which will be for version 2.2". [Zenodo v2.0.1](https://zenodo.org/records/8036475); [Zenodo v2.1](https://zenodo.org/records/8036475/latest); [Repository](https://github.com/evangowan/paleo_sea_level)
- Citation request: "If you use the GAPSLIP archive, please acknowledge using the following references": Gowan 2023 (GEUS Bulletin), Gowan et al. 2021 and Gowan et al. 2022 (Nature Communications). [GitHub README](https://github.com/evangowan/paleo_sea_level)
- WALIS is separate and covers the Last Interglacial. A 2026 ESSD paper in the WALIS line (South Asia and Indian Ocean LIG, 54 index points from 17 studies) does not mention GAPSLIP. [Ali, Cerrone and Rovere 2026, ESSD 18, 7627](https://essd.copernicus.org/articles/18/7627/2026/)

### Inferences
- For regions GAPSLIP imports, the original HOLSEA-format regional databases are the authoritative versions and carry more fields. Some have been updated since GAPSLIP imported them. For Greenland, the LGM and MIS 3, GAPSLIP is the only compilation of its kind found, with the caveats above.
- The repository has been inactive for three years and the 2024 abstract mentions unreleased data, so the public archive may lag the author's working copy. An atlas pinning a source version should pin V2.1 (DOI 10.5281/zenodo.10121689) or a specific commit.

### Gaps
- I did not check whether a newer global HOLSEA-standard compilation published in 2024 to 2026 has superseded GAPSLIP's regional imports.
- Whether GAPSLIP is still maintained is unknown. No public statement exists either way.
