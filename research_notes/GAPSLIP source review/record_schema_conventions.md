# GAPSLIP record structure and conventions

Scope: what one GAPSLIP record holds and how its age, elevation and position are encoded. Licence and download are covered by another researcher. Checked on 2026-11-27 against the GitHub repository (tagged release V2.1 on `master`, and the development branch `v2.2`), the repository README and code, and the GEUS Bulletin paper that describes the Greenland part of the database.

How these notes were built: I read the README, downloaded every `data.ods` on `master` (293 files, 1.4 MB in total) and every `calibrated.txt` on `v2.2` (523 files, 1.7 MB), and parsed their headers and code values. I read the calibration scripts and the plotting and misfit scripts because the README does not define the columns. Counts below come from that parsing and are marked as my own tabulation.

## Which database "GAPSLIP" is, and what documents it

### Takeaway
GAPSLIP exists under that exact name. It is the Global Archive of Paleo Sea Level Indicators and Proxies, maintained by one author (E. J. Gowan) on GitHub. It is not HOLSEA, WALIS or a "Global Archive of Paleo Sea-Level Index Points". It has no data descriptor paper or data dictionary. The column definitions live in the code, and the GEUS Bulletin 2023 paper describes the conventions.

### Cited findings
- The README title is "Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP)" and states "Current version: 2.1". [README on master](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The name dates from version 2.0: "From version 2.0, released in May 2023, I decided to call this repository the Global Archive of Paleo Sea Level Indicators and Proxies (GAPSLIP)." [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- Much of the data comes from HOLSEA compilations: "Much of the data here was compiled by the HOLSEA project." [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- Tagged releases are V1.1 (2021-11-05), V1.2, V1.3, V2.0 (2023-05-11), V2.0.1 (2023-06-14) and V2.1 (2023-11-14). The last commit on `master` is 2023-11-14. [GitHub releases API](https://api.github.com/repos/evangowan/paleo_sea_level/releases)
- A `v2.2` branch is in active development. Its recent commits include "Added Pleistocene Barbados data" (2026-11-10) and "added new Earth structures and fixed typos" (2026-11-26). [v2.2 commit history](https://github.com/evangowan/paleo_sea_level/commits/v2.2)
- Zenodo archives the releases, for example "evangowan/paleo_sea_level: GAPSLIP Version 2.0.1". [Zenodo 8036475](https://zenodo.org/record/8036475)
- The GEUS Bulletin paper is the closest thing to a methods description. Its sections "2.3 Vertical interpretation and elevation uncertainties" and "2.4 Age control" apply to the whole database. [Gowan 2023, GEUS Bulletin 53, 8355, PDF](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- A JpGU 2024 abstract reports "over 14,700 data points from over 1600 studies" as of 1 February 2024. [JpGU 2024 MIS12 session](https://confit.atlas.jp/guide/event/jpgu2024/subject/MIS12-22/date)
- The GitHub API reports the repository licence as CC-BY-SA-4.0. [GitHub repository API](https://api.github.com/repos/evangowan/paleo_sea_level)

### Inferences
- The tagged release (V2.1) and the live `v2.2` branch differ in content and in file layout (see the next section). An import should pin a commit SHA, not a branch name.
- Because one person maintains it and no data dictionary exists, the code is the specification. A change to the scripts can change a column's meaning without notice.

### Gaps
- No data descriptor paper, README field table or Zenodo data dictionary exists. I searched the repository README, the GEUS paper and the Zenodo records, and none defines the columns. The definitions below come from reading the code.
- `v2.2` has no release date or changelog entry.

## File layout and the column list

### Takeaway
Each location is a folder `sea_level_data/<Region>/<Location>/` with two files. `data.ods` is the 16-column input spreadsheet that holds raw ages. `calibrated.txt` is a 10-column tab-separated file with no header, generated from it, which holds calibrated ages. On `v2.2` the `.ods` files are gitignored, so only `calibrated.txt` is published there.

### Cited findings
- "The main database is located in the *sea_level_data* directory. All of the files are generated automatically using the scripts in the scratch datasets folder and the calibration folder, with the exception of *region_list.txt*." [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The `data.ods` header, as stated in the calibration script: "the data spreadsheet should have the following headers: Region Dating_Method LAB_ID Latitude Longitude age error Material Curve Reservoir_age Reservoir_error type RSL RSL_2sigma_upper RSL_2sigma_lower Reference". [calibrate/python/read_data_file.py](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/python/read_data_file.py)
- My tabulation: all 293 `data.ods` files on `master` have exactly that 16-column header, in that order, on a sheet named `Sheet1`. [master tree](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data)
- The `calibrated.txt` columns, as named by the code that reads them: `sample_code, latitude, longitude, median_age, age_uncertainty, indicator_type, rsl, rsl_upper, rsl_lower, references`. The file has no header row and is tab-separated. [latex/python/sea_level_indicator_types.py](https://github.com/evangowan/paleo_sea_level/blob/master/latex/python/sea_level_indicator_types.py)
- The calibration script writes each output line as `${sample_code}\t${latitude}\t${longitude}\t${median_age}\t${age_uncertainty}\t${indicator_type}\t${rsl}\t${rsl_upper}\t${rsl_lower}\t${references}`. Here `sample_code` is `LAB_ID`, `rsl_upper` is `RSL_2sigma_upper` and `rsl_lower` is `RSL_2sigma_lower`. [calibrate/calibrate.sh](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/calibrate.sh)
- Example row from `sea_level_data/Greenland/Akulliit/data.ods`: `Akulliit | radiocarbon | Hel-438 | 68.55 | -51.483 | 6865.0 | 213.0 | Hiatella arctica | marine | 39.0 | 107.0 | 0 | 39.0 | 8.0 | 8.0 | Weidick1976,Jungner1979`. The same sample in `calibrated.txt`: `Hel-438 68.55 -51.483 7100 515 0.0 39.0 8.0 8.0 Weidick1976,Jungner1979`. [Akulliit folder](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Greenland/Akulliit)
- On `v2.2`, `sea_level_data/.gitignore` contains `*.ods`, and the tree holds 523 `calibrated.txt` files and no `data.ods`. Source spreadsheets are still in `scatch_datasets/` (sic), which holds 131 `.ods` and 6 `.xls` files. [v2.2 tree](https://github.com/evangowan/paleo_sea_level/tree/v2.2/sea_level_data)
- Each region folder has a `location_list.txt`. Example lines: `Akulliit	Southwest_Greenland	Akulliit` and `Traill_Oe	Northeast_Greenland	Traill_Oe	Traill Ø	Traill \330`. [Greenland location_list.txt](https://github.com/evangowan/paleo_sea_level/blob/master/sea_level_data/Greenland/location_list.txt)
- `region_list.txt` on `master` lists 13 regions: North_America_Arctic, North_America_Atlantic, Caribbean, Greenland, Eurasian_Arctic, Europe, East_Asia, Southeast_Asia, South_Asia, Australia, Pacific_Islands, Antarctica, Proxy_Based_Sea_Level. `v2.2` adds Mediterranean. [region_list.txt](https://github.com/evangowan/paleo_sea_level/blob/master/sea_level_data/region_list.txt)
- My counts. `master`: 11,986 rows in `data.ods`, of which 1,943 are in `Proxy_Based_Sea_Level`, leaving 10,043 geological records in 292 locations. `v2.2`: 18,673 rows in `calibrated.txt`, of which 1,943 are in `Proxy_Based_Sea_Level`, leaving 16,730 records in 520 locations. On `v2.2`, ages run from 0 to 439,400 years, and 15,591 records have a midpoint age of 25,000 years or less.

### Inferences
- The `data.ods` column `Region` holds the location (folder) name, for example `Akulliit`, not the region. The region is the parent folder (`Greenland`). The subregion used for grouping is column 2 of `location_list.txt` (`Southwest_Greenland`). Columns 4 and 5 of `location_list.txt` look like display names with diacritics, judging by the values.
- On `v2.2`, the uncalibrated radiocarbon age, its lab error, the material, the curve and ΔR are not published per record. Only the derived calibrated age is. To recalibrate or audit ages, the import would need `master` (V2.1) `data.ods` files or the `scatch_datasets` spreadsheets, which have their own column layouts.
- The `Proxy_Based_Sea_Level` rows, for example `Bab-el-Mandeb_proxy` with 1,928 rows, are global sea-level estimates from deep-sea proxy records and not local geological indicators. Exclude them from local residuals.

### Gaps
- I did not check the column layouts of the `scatch_datasets` spreadsheets, because they vary by source compilation.
- No document defines the meaning of `location_list.txt` columns 3 to 5. My reading comes from the values.

## Record types: index points, limiting points and marine limits

### Takeaway
A single numeric column flags the record type, `type` in `data.ods` and `indicator_type` in `calibrated.txt`. 0 means sea-level index point, -1 means marine-limiting, and 1 means terrestrial-limiting. `v2.2` adds -2, meaning marine limit, which the misfit code ignores. The ≤10 m and >10 m split of index points applies only in the plots.

### Cited findings
- The GEUS paper gives the definitions: "marine-limiting points (where sea level was located above the elevation of the sample), terrestrial-limiting points (where sea level was located below the elevation of the sample), and sea-level indicators (also called index points) that provide an estimate of past sea-level position within a certain elevation range." [Gowan 2023, p. 4](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The code mapping is `if row['indicator_type'] == -1:` for marine-limiting, `== 1` for terrestrial-limiting, and `== 0` for index points. Index points split into "small" and "large" by whether `rsl_upper + rsl_lower <= index_limit`. [sea_level_indicator_types.py](https://github.com/evangowan/paleo_sea_level/blob/master/latex/python/sea_level_indicator_types.py)
- The plot legend reads "Index point (≤10m)" and "Index point (>10m)", "which has different shades depending on whether or not the uncertainty is less or greater than 10 m." [Gowan 2023, Fig. 2](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- On `v2.2`, the misfit code adds `# marine limit` / `elif data_point['indicator_type'] == -2:` with the comment `# marine limit points do not contribute to the score`. Any other value prints "invalid indicator type". [v2.2 latex/python/extract_calc_sea_level.py](https://github.com/evangowan/paleo_sea_level/blob/v2.2/latex/python/extract_calc_sea_level.py)
- In my tabulation the -2 rows come from Iceland locations (Borgarfjordur, Djupivogur, Melrakkasletta, Vopnafjordur), for example `Iceland_ML_1 64.448781 -21.896202 13700 1000 -2 125.0 2.0 4.0 IngolfssonNorddahl2001`. [v2.2 Europe/Borgarfjordur](https://github.com/evangowan/paleo_sea_level/tree/v2.2/sea_level_data/Europe/Borgarfjordur)
- My counts of type values on `v2.2`, geological records only: 0 = 8,612, -1 = 4,636, 1 = 3,398, -2 = 84. The values are written inconsistently as `0`/`0.0`, `1`/`1.0` and `-1`/`-1.0`.
- How the paper classifies records: shells without geological context count as marine-limiting. Shells in beach or beach-ridge deposits count as index points, with the range from IMCalc. "archaeological and terrestrial deposits can only indicate that sea level was below the elevation of the sample". "Redeposited shells in diamicton and glacial till generally cannot be used". Greenland driftwood counts as marine-limiting "after subtracting 2 m from the reported elevation". [Gowan 2023, p. 5](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The changelog for version 1.1 shows that the type can be a judgement call: "modified some of the LGM and MIS 3 sites that I original set to have marine limiting points (due to large uncertainties) to have the originally interpreted sea level index ranges." [README version history](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)

### Inferences
- The import should parse `type` as a float and cast it to an integer, and should reject any value other than -2, -1, 0 and 1.
- Records with type -2 have no documented meaning beyond "marine limit". Until it is documented, treat them as display-only or skip them.

### Gaps
- No document defines type -2 beyond the code comment. I did not find out whether it means the highest postglacial shoreline, though the `ML` sample IDs suggest so.

## Indicative meaning, reference water level and tidal datums

### Takeaway
GAPSLIP does not store indicative meaning, indicative range, reference water level or tidal datum per record. It stores only the final RSL and its 2-sigma bounds. The indicative meaning was applied before entry, from the source compilation or from IMCalc, and the record does not say which.

### Cited findings
- The 16 `data.ods` columns and 10 `calibrated.txt` columns listed above include no sample elevation, indicative meaning, indicative range, reference water level, tidal range or datum field. [read_data_file.py header comment](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/python/read_data_file.py)
- On the method: "Geomorphic-based indicators provide an 'indicative meaning', in which the relative position of past sea level can be determined based on a modern analogue and within a range of uncertainty (Rovere et al. 2016)." For beach deposits "the programme IMCalc was used to produce the uncertainty range (Lorscheid & Rovere 2019). This programme uses models of tidal range and wave heights to infer the uncertainty of the indicative meaning of the deposits." [Gowan 2023, p. 5](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The repository has a Python port of IMCalc: "In some cases, I have used the program IMCalc ... to calculate the indicative meaning of sea level indicators." [README, IMCalc section](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The paper states that "the vast majority of the studies incorporated into the database do not report uncertainties, the datum used for the elevation, the tidal range or details on how the elevation was measured." [Gowan 2023, pp. 5 and 6](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)

### Inferences
- The atlas cannot recompute RSL from sample elevation and RWL with GAPSLIP alone. For HOLSEA-derived regions, the original HOLSEA files (Khan et al. 2019 and the regional papers) hold sample elevation, RWL and indicative range. GAPSLIP's `Reference` keys point to those sources.
- Tidal datums such as MHHW, MTL or HAT do not appear anywhere in the record.

### Gaps
- For each region I could not tell whether RSL came from a source compilation's own indicative meaning or from GAPSLIP's IMCalc run. Nothing in the record or README flags this.

## Elevation, RSL and their uncertainties

### Takeaway
`RSL` is in metres, positive up, relative to present sea level. `RSL_2sigma_upper` and `RSL_2sigma_lower` are positive distances above and below `RSL`, and they may differ. The column names say 2-sigma. Error terms are not itemized. Where a source gives no uncertainty, a default applies: ±1 m below 5 m elevation, and ±20% of elevation, capped at ±10 m, above 5 m.

### Cited findings
- The code treats the bounds as offsets from RSL. Index point bounds are `rsl + rsl_upper` and `rsl - rsl_lower`. The plotted centre is `y = ((rsl + rsl_upper) + (rsl - rsl_lower)) / 2.0`. [sea_level_indicator_types.py](https://github.com/evangowan/paleo_sea_level/blob/master/latex/python/sea_level_indicator_types.py)
- For limiting points the misfit uses one bound. Marine-limiting uses `check_elevation = data_point['rsl'] - data_point['rsl_lower']`, and terrestrial-limiting uses `check_elevation = data_point['rsl'] + data_point['rsl_upper']`. [v2.2 extract_calc_sea_level.py](https://github.com/evangowan/paleo_sea_level/blob/v2.2/latex/python/extract_calc_sea_level.py)
- "Data uncertainties are displayed at 2σ." [Gowan 2023, Fig. 2 caption](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The default uncertainty rule: "For reported elevations less than 5 m, an uncertainty of ±1 m is applied. For reported elevations above 5 m, ±20% of the reported elevation is applied, up to a maximum of ±10 m." Where a study describes its method, "I have used the reported elevation uncertainty." The paper also notes: "elevation measurements from differential GPS can achieve a precision of less than 10 cm, while elevations derived from topographic maps can be in the order of metres". [Gowan 2023, pp. 5 and 6](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The README gives the IMCalc default: "in the absence of an input vertical uncertainty, my script will set the uncertainty to 20% of the measurement elevation, to a maximum of 10 m." [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- The paper says tectonics are not handled: "this compilation does not take into account the possibility of tectonically-induced elevation changes". [Gowan 2023, p. 4](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- My tabulation found 2,180 of 11,986 `master` rows with `RSL_2sigma_upper` ≠ `RSL_2sigma_lower`. Example: Cairns coral `325-M0056A-01R-1W_91-93` has `RSL -85.77`, upper 21.21 and lower 1.21. Sign examples: drowned corals off Cairns are negative, and raised Greenland marine deposits are positive (`Hel-438`, RSL 39.0). [Australia/Cairns](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Australia/Cairns)
- Some rows carry long float artefacts, for example `RSL_2sigma_upper 2.5046406927940783`, which suggests values computed upstream by root-sum-square or IMCalc. [Eurasian_Arctic/Rugozerskiy_Peninsula](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Eurasian_Arctic/Rugozerskiy_Peninsula)

### Inferences
- `RSL` appears to be already corrected for indicative meaning (sample elevation minus RWL). The paper's driftwood rule ("subtracting 2 m from the reported elevation") is one stated case.
- The terms that make up the 2-sigma bound (levelling, tidal, indicative range, compaction, core shortening) are not stored. Where GAPSLIP took a HOLSEA value, the bound probably follows HOLSEA's combination, but nothing in the record says so.
- Sources that report 1-sigma vertical errors may have been entered without doubling. The code doubles only age errors, not RSL errors.

### Gaps
- Whether every upstream vertical error was converted to 2-sigma before entry is not stated.
- No compaction or core-shortening correction is documented.

## Vertical reference for elevations

### Takeaway
GAPSLIP does not harmonize the vertical datum. Elevations are relative to whatever datum each source used, "usually mean sea level", and most sources do not state it. The database stores no datum field.

### Cited findings
- "it is necessary to ensure the elevation of the data is reported relative to a known datum, usually mean sea level." [Gowan 2023, p. 5](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- "the vast majority of the studies incorporated into the database do not report uncertainties, the datum used for the elevation, the tidal range or details on how the elevation was measured." [Gowan 2023, pp. 5 and 6](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The README frames values relative to present sea level: "sea level in some areas can drop as low as -130 m below present sea level". [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)

### Inferences
- The atlas should record the vertical reference as "present local mean sea level, source datum not harmonized". The datum offset belongs in the uncertainty budget, especially where national datums such as NAP or OD differ from local MSL by decimetres. The 2-sigma bounds may already absorb this partly through the default ±1 m or ±20% rule, but this is not stated.

### Gaps
- No per-record datum exists, so the atlas cannot convert to a common geodetic datum without going back to each source.

## Age conventions

### Takeaway
In `data.ods`, `age` and `error` for radiocarbon rows are the conventional 14C age and its 1-sigma lab error in 14C years BP. `Curve` selects IntCal20, SHCal20, Marine20 or a mixed curve, and `Reservoir_age` with `Reservoir_error` is ΔR relative to Marine20. OxCal 4.4.4 calibrates the age. `calibrated.txt` stores the midpoint of the 2-sigma calibrated range as `median_age`, despite the name, and the half-width of that range as `age_uncertainty`. Both are calendar years BP with present = 1950. Non-radiocarbon ages are copied unchanged with their error doubled, and their epoch is not converted.

### Cited findings
- Software and curves: "In version 2.0, the data have been calibrated with OxCal version 4.4.4, using IntCal20 for Northern Hemisphere terrestrial material, SHCal20 for Southern Hemisphere terrestrial material, and Marine20 for marine material." [README, calibration section](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- "The calibrated radiocarbon dates are recorded with 2-sigma uncertainties. In order to make the comparisons the same, the calibration script also takes other dates (which are recorded with 1-sigma uncertainties in the database) and converts them to use 2-sigma limits. All of the "calibrated.txt" dates have 2-sigma uncertainty ranges." [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- Epoch: "The ages in this paper are reported as kyr BP (thousands of years before present, where present is defined as the year 1950)." [Gowan 2023, p. 4](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- The summary statistic comes from the code. `radiocarbon_statistics.py` sets `zero_age = 1950.5` and converts each OxCal probability-distribution age as `current_age = zero_age - row['age']`. It computes median, mode and 1- and 2-sigma limits, but it prints only `middle_age = (two_sigma_upper + two_sigma_lower) / 2.` and `two_sigma_lower - middle_age`. [calibrate/python/radiocarbon_statistics.py](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/python/radiocarbon_statistics.py)
- `calibrate.sh` takes those two numbers into `median_age` and `age_uncertainty` and writes them to `calibrated.txt`. [calibrate/calibrate.sh](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/calibrate.sh)
- Curve codes accepted: `curve_types = ["marine", "marine_custom", "terrestrial", "terrestrial_sh", "corr_terrestrial", "corr_terrestrial_sh", "mixed"]`. `marine` and `marine_custom` write `Curve("Marine20")`, `Delta_R("correction", Reservoir_age, Reservoir_error)` and `R_Date(LAB_ID, age, error)`. `terrestrial` uses IntCal20 and `terrestrial_sh` uses SHCal20 with no ΔR. `corr_terrestrial` and `corr_terrestrial_sh` apply a `Delta_R` to IntCal20 or SHCal20 for terrestrial reservoir effects. `mixed` is written `mixed,<terrestrial curve>,<fraction terrestrial>[,<fraction uncertainty>]` and uses OxCal `Mix_Curves`. [read_data_file.py](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/python/read_data_file.py)
- `v2.2` adds `curve_normarine="Normarine18"` and the curve code `"normarine"`, and reads the spreadsheet with `pd.read_excel(filename, engine="odf")`. [v2.2 read_data_file.py](https://github.com/evangowan/paleo_sea_level/blob/v2.2/calibrate/python/read_data_file.py)
- Non-radiocarbon rows: `age_uncertainty=float(row['error']) * 2.0 # age will be in 1-sigma, change to two sigma to be the same as radiocarbon`. The age is written unchanged as `median_age=int(median_age)`. [read_data_file.py](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/python/read_data_file.py)
- ΔR source: "The reservoir corrections are derived from the Calib reservoir age database (Reimer & Reimer 2001)." For Greenland, the paper's Table 2 "Reservoir age used to correct marine carbonates" gives 39 ± 107 for western Greenland and −51 ± 71 for eastern and northern Greenland. These values match the `Reservoir_age` and `Reservoir_error` cells for `Hel-438` (39.0, 107.0). [Gowan 2023, p. 6](https://geusbulletin.org/index.php/geusb/article/view/8355/14393); [README, GIS section](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- Fractionation: dates from labs that did not normalise to δ13C = −25‰ were corrected using δ13C values from Stuiver & Polach (1977), and "All the laboratory procedures are documented at https://github.com/evangowan/radiocarbon_labs". [Gowan 2023, p. 6](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- `Dating_Method` values on `master` in my tabulation, with counts: radiocarbon 8014, age_model 1975, U/Th 1126, U-Th 462, OSL 95, AAR 77, radiocarbon_calibrated 49, archeology 42, modelled 25, radiocarbon_calbrated 23, age-depth model 21, calibrated_radiocarbon 16, cosmogenic 10Be 15, cosmogenic 8, pollen 7, varves 4, hydrology 4, modern 3, U-series 3, thermoluminescence 2, 10Be 2, archeology_14C 2, other 2, interval 1, stratrigraphy 1. Only the exact string `radiocarbon` triggers calibration. [read_data_file.py](https://github.com/evangowan/paleo_sea_level/blob/master/calibrate/python/read_data_file.py)
- Sample records that show the conventions:
  - `Hel-438`, radiocarbon, marine, ΔR 39 ± 107: `data.ods` age 6865 ± 213 becomes `calibrated.txt` 7100 ± 515.
  - `Angermanland-05`, `radiocarbon_calibrated`: age 7100, error 75.
  - `Vink-09`, archeology: age 1975, error 25.
  - `GIN-15054`, modern: age 28, error 27.
  - Cairns coral, U-Th: age 13366, error 111.

  [Greenland/Akulliit](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Greenland/Akulliit); [Europe/Angermanland](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Europe/Angermanland); [Europe/Bremerhaven](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Europe/Bremerhaven)
- `Curve` values on `master` in my tabulation: marine 4041, `-` 3818, terrestrial 3640, terrestrial_sh 203, corr_terrestrial_sh 135, OSL 42, corr_terrestrial 32, marine_custom 24, U/Th 14, empty 12, other 11, mixed 6, U-series 6, n/a 2. `Reservoir_age` is `-` for terrestrial and non-radiocarbon rows. `marine_custom` rows for penguin remains on King George Island carry `Reservoir_age 980`, `Reservoir_error 134`.

### Inferences
- `median_age` is not a median. It is the centre of the 2-sigma calibrated range, a symmetric approximation to a skewed or multimodal distribution. The column name is misleading.
- The 1950.5 constant converts OxCal's calendar-year axis to BP relative to 1950. The atlas's approved assumption of 1950 holds for the radiocarbon rows. In astronomical years, year = 1950 − BP.
- For non-radiocarbon rows (U-Th, OSL, cosmogenic, varves, archaeology), the age is whatever the source reported. U-Th ages are often given relative to the year of measurement or to 2000 CE, so the epoch for these rows is unknown and may be off by up to about 50 to 70 years. That is small compared with typical errors, but it should go in the record.
- Pre-calibrated rows (`radiocarbon_calibrated`, `calibrated_radiocarbon`, `radiocarbon_calbrated`) get their error doubled on the assumption that it is 1-sigma. If a source already gave a 2-sigma half-range, the result is a 4-sigma interval. The record cannot tell the two apart.
- Despite its column name, `Reservoir_age` holds ΔR relative to Marine20, because the code passes it to OxCal's `Delta_R`. It is not a total reservoir age R(t).
- An import should normalise the spelling variants of `Dating_Method` (U/Th vs U-Th vs U-series, and the three spellings of pre-calibrated radiocarbon).

### Gaps
- The README does not say whether `age` in `data.ods` is always a conventional 14C age with a 1-sigma error. The code and the Hel-438 example imply it, but there is no explicit statement.
- The epoch and error level of non-radiocarbon ages are not documented beyond "recorded with 1-sigma uncertainties in the database".
- The calibration uses per-sample `Delta_R` only. No reservoir age is recorded as varying in time.

## Horizontal position

### Takeaway
`Latitude` and `Longitude` are signed decimal degrees, with west and south negative. No horizontal datum is stated, and the database has no location-precision field. Some locations were estimated from maps or Google Earth, with errors "in the order of 10s of km" in places.

### Cited findings
- Example coordinates: `68.55, -51.483` for western Greenland and `-62.167, -58.95` for King George Island. [Greenland/Akulliit](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Greenland/Akulliit); [Antarctica/King_George_Island](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Antarctica/King_George_Island)
- "In some cases, the locations of the data were not explicitly stated, and it had to be estimated based on maps and descriptions in the original studies. I used Google Earth™ to estimate the location in these cases. The location provided by Google Earth may have uncertainties in the order of 10s of km in places". [Gowan 2023, p. 4](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)
- My tabulation of decimal places in `Latitude` on `master`: 1 place 1,144 rows, 2 places 5,357, 3 places 4,310, 4 places 490, 5 places 425, 14 or 15 places 260 (float artefacts).
- Data points are assigned to regions by polygon: `GIS/region_bounds.shp` holds "the regions I use to group the paleo sea level proxies", and `GIS/delta_r.shp` holds the reservoir corrections. [README, GIS section](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- For model comparison, the code takes the nearest model grid point by haversine distance, with `threshold_distance=5000`. [v2.2 extract_calc_sea_level.py](https://github.com/evangowan/paleo_sea_level/blob/v2.2/latex/python/extract_calc_sea_level.py)

### Inferences
- The atlas should assume WGS84 as a convention but record it as unstated. The number of decimal places gives a rough guide to precision. One or two decimal places means a site-level location, about 1 to 10 km.

### Gaps
- No horizontal datum is stated in the README, the code or the GEUS paper.
- The units of `threshold_distance` are not commented. Kilometres is likely given the haversine formula, but I did not verify it.

## Quality flags, identifiers and references

### Takeaway
No record has a quality-flag column. A record has an ID (`LAB_ID`), which is a real lab code where one exists and otherwise a made-up `<Location>-NN` style ID. It also has the location (folder) name, the region (parent folder), the subregion (from `location_list.txt`) and `Reference`, a comma-separated list of BibTeX keys.

### Cited findings
- Example `LAB_ID` values: lab codes such as `Hel-438`, `AA39665`, `SUERC-18066` and `GIN-15054`, and made-up IDs such as `Angermanland-05`, `Jones-001`, `I2_isolation` and `Iceland_ML_1`. Some IDs carry trailing spaces, for example `'LD-19-C1   '`. My tabulation found no empty `LAB_ID`. [Antarctica/Pine_Island_Bay](https://github.com/evangowan/paleo_sea_level/tree/master/sea_level_data/Antarctica/Pine_Island_Bay)
- `Reference` holds keys such as `LongRoberts2002,LongEtal2011` and `BriggsTarasov2013,BentleyEtal2005,DelValleEtal2002`. The plotting script splits them with `row['references'].split(",")`. [sea_level_indicator_types.py](https://github.com/evangowan/paleo_sea_level/blob/master/latex/python/sea_level_indicator_types.py)
- "The bibtex database is maintained using JabRef." [README](https://github.com/evangowan/paleo_sea_level/blob/master/readme.md)
- "Each entry is referenced" (JpGU 2024 abstract, via the search snippet). [JpGU 2024](https://confit.atlas.jp/guide/event/jpgu2024/subject/MIS12-22/date)
- `Material` is free text, for example `Hiatella arctica`, `gyttja`, `bulk matrix` or `nd`.
- The only quality signal in the code is the index-point split at 10 m: "A darker shade of green is used for sea-level indicators that have an uncertainty range less than 10 m to emphasise their quality." [Gowan 2023, Fig. 5 caption](https://geusbulletin.org/index.php/geusb/article/view/8355/14393)

### Inferences
- `LAB_ID` is not guaranteed unique across the database. Duplicates are likely where one sample appears in several compilations, and made-up IDs follow no shared scheme. A stable atlas key could be `<region>/<location>/<LAB_ID stripped>`, with a duplicate check at import.
- The atlas must derive quality from the type, the 2-sigma width and the dating method. GAPSLIP holds no HOLSEA-style quality score.
- How the misfit logic works matters for residuals:
  - The age window is `median_age ± age_uncertainty`.
  - For marine-limiting points, the residual is how far the bound `rsl - rsl_lower` sits above the modelled sea level, at the closest point inside the window, with a floor of 0.
  - For terrestrial-limiting points, the same applies in the other direction.
  - For index points, the residual is the distance from the band `[rsl - rsl_lower, rsl + rsl_upper]` at the closest point in the window, and 0 inside the band.
  - Marine limits score nothing.

  [v2.2 extract_calc_sea_level.py](https://github.com/evangowan/paleo_sea_level/blob/v2.2/latex/python/extract_calc_sea_level.py)

### Gaps
- I did not locate or read the `.bib` file, so I did not check whether every `Reference` key resolves to an entry.
- No screening criteria, such as rejecting dates or excluding outliers, are documented per record beyond the classification rules in the GEUS paper.
