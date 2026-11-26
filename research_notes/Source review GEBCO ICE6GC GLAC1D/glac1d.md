# GLAC-1D deglacial ice sheet reconstruction (Tarasov et al., PMIP4 distribution): source review fact sheet

Research date: 2026-11-26. Method note: besides reading the provider pages and protocol papers, I downloaded the PMIP4 GLAC-1D files from the public LSCE ShareBox link and ran `ncdump -h` on them. Three files were downloaded whole and their md5sums match the PMIP4 table. For the 812 MB topography file I fetched the header and three time records (t = -26, -20, 0) with HTTP range requests and parsed them directly. Facts marked "file inspection" come from that work. The live Memorial University site (www.physics.mun.ca/~lev) refused connections on 2026-11-26, so Tarasov's pages are cited from Wayback Machine captures dated August 2025.

Quick reference table (each value is sourced in the sections below):

| Field | Value |
|---|---|
| Product | GLAC-1D, nominal combined global deglacial reconstruction (North America + Eurasia + Antarctica + Greenland) |
| Distributor | PMIP4 wiki page `data:ice_glac_1d`, files on LSCE ShareBox (ownCloud public link) |
| Main file | `TOPicemsk.GLACD26kN9894GE90227A6005GGrBgic.nc` (811,823,560 bytes, netCDF classic, CF-1.6 label) |
| Other files | `GLAC1DHiceF26.nc` (ice thickness, 60,121,296 bytes, netCDF-4), `GLAC1DdrainagePointerF26ka.nc` (45,901,516 bytes), `GLAC-1D_fwf_uniform.txt` (4,438 bytes), `TopoIcem-140-122k.nc` (74,707,212 bytes, penultimate deglaciation) |
| DOI for the dataset | None found |
| Licence | None stated by PMIP4 or Tarasov. Only a citation request. |
| Time range and step | 26 ka to 0 ka BP, 100-year steps, 261 slices; time axis values -26.0 to 0.0 with no units attribute |
| "Present" (0) reference year | Not stated |
| Topography grid | 360 x 360, 1 degree longitude x 0.5 degree latitude, cell-centre coordinates, longitude 0.5 to 359.5 E, latitude -89.75 to 89.75 (south to north) |
| Ice thickness grid | 720 x 720, 0.5 degree longitude x 0.25 degree latitude, longitude 180.25 to 539.75 E, latitude -89.875 to 89.875 |
| CRS | Not stated in files or docs. Plain lat/lon degrees, no grid_mapping. |
| Variables | HDC (surface elevation, m, relative to contemporaneous sea level), HDCB (same, but base of floating ice under shelves), ICEM (ice fraction 0 to 1); HGLOBH (ice thickness) in separate file |
| Recommended use of topography | As an anomaly from present-day topography added to the model's own present-day topography |
| Later version | GLAC3 described in EGU 2023 and EGU 2026 abstracts; no public GLAC3 data release found |

## 1. Which files and version PMIP4 distributes, download URLs, DOI, naming, and later versions

### Takeaway
PMIP4 distributes GLAC-1D as five files in one public ShareBox folder named "GLAC-1D" (992,558,022 bytes in total). The 26 to 0 ka topography, bathymetry and ice mask are all in one file, `TOPicemsk.GLACD26kN9894GE90227A6005GGrBgic.nc`. No DOI exists for the dataset, and the PMIP4 page has not changed since 2019-11-18. The successor "GLAC3" is so far described only in conference abstracts and has no public data release I could find.

### Cited findings
- The PMIP4 GLAC-1D page is titled "PMIP4 GLAC-1D ice-sheet data". It says "all the variables and all the time steps are in the same file: `TOPicemsk.GLACD26kN9894GE90227A6005GGrBgic.nc`" for 26 ka BP to 0, and `TopoIcem-140-122k.nc` for 140 to 122 ka BP. Source: [PMIP4 GLAC-1D page (raw wiki source)](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d?do=export_raw)
- The download table lists five files with md5sums: `GLAC-1D_fwf_uniform.txt` (58b651c86c4f49ee6375ba1ab818e2be), `TOPicemsk.GLACD26kN9894GE90227A6005GGrBgic.nc` (e8be8847a4dabd0a446682d51f6d77c3), `GLAC1DHiceF26.nc` (74bf007ae6d7deb53cccb13feeea4ab6), `GLAC1DdrainagePointerF26ka.nc` (d886af74f68ee59751b2cd49679cb013), `TopoIcem-140-122k.nc` (f0afcb1b73c7ae30c33826e57f93c6ba). Only the first two are described in the page text. Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- The download instruction reads: "If you want to download a file, click on the ice_sheet download link and then on the file you need." The link goes to `https://sharebox.lsce.ipsl.fr/index.php/s/yfuUw91ruuJXroC`. Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- The page source also contains a hidden (commented-out) line: "The files are currently protected by a password. Get in touch with Jean-Yves Peterschmitt if you need to access them." On 2026-11-26 the share opened without a password and all five files downloaded anonymously. Source: [PMIP4 GLAC-1D page (raw wiki source)](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d?do=export_raw); file inspection of [ShareBox folder](https://sharebox.lsce.ipsl.fr/index.php/s/yfuUw91ruuJXroC)
- File sizes from the ShareBox server: TOPicemsk... 811,823,560 bytes; GLAC1DHiceF26.nc 60,121,296; GLAC1DdrainagePointerF26ka.nc 45,901,516; TopoIcem-140-122k.nc 74,707,212; GLAC-1D_fwf_uniform.txt 4,438. The folder is named "GLAC-1D" and totals 992,558,022 bytes. The md5sums of the three files downloaded whole match the PMIP4 table. Source: file inspection of [ShareBox folder](https://sharebox.lsce.ipsl.fr/index.php/s/yfuUw91ruuJXroC)
- Page history: the GLAC-1D page was last modified on 2019/11/18 11:41. Earlier revisions date from 2016/05/24 to 2019/02/13. Source: [PMIP4 GLAC-1D page revisions](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d?do=revisions)
- The PMIP4 general ice page has a "Data history" heading that says "The data files may change a bit (rename or standardize the data, etc...) and you will find the change list below", but no change entries follow it. The same page says the netCDF files are "provided by Dick Peltier and Lev Tarasov". Source: [PMIP4 ice-sheet data page (raw)](https://pmip4.lsce.ipsl.fr/doku.php/data:ice?do=export_raw)
- The global attributes of the topography file read `title = "GLAC-1D sample, Lev Tarasov"`, `history = "FERRET V6.93 18-Mar-16"`, `Conventions = "CF-1.6"`. The ice thickness file reads `title = "GLAC1D ice thickness Field, Lev Tarasov"`, `history = "FERRET V6.96 10-Aug-17"`. Source: file inspection (`ncdump -h`)
- Tarasov's own data page says "GLAC1-D deglacial surface topography can be grabbed from: PMIP4 GLAC1-D archive page". It also offers separate 120 ka to 0 ka ice thickness files for North America plus Greenland and for Antarctica, in two North American variants. "nn9927 (better fit to constraints, but less LGM ice volume, so worse missing ice problem)" has files `GLAC1Dnn9927NAGrB120kto30k.nc` and `GLAC1Dnn9927NAGrB30kto0k.nc`. "NA nn9894 (bit worse fits but more LGM ice volume)" has `GLAC1Dnn9894NAGrB120kto30k.nc` and `GLAC1Dnn9894NAGrB30kto0k.nc`. Antarctica has `GLAC1Dnn4041ANT120kto30k.nc` and `GLAC1Dnn4041ANT30kto0k.nc`. Source: [Tarasov, "GLAC data sets" page (Wayback, 2025-08-05)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html)
- On the same page Tarasov writes: "The hand-tuned Greenland component (GrB) is outdated and will replaced by the results of a full glacial cycle Bayesian calibration (expected submission for publication in spring 2020)." He also warns that "the chronologies have little (GR,ANT) to negligible (NA) constraint/confidence prior to LGM aside from model self-consistency." Source: [Tarasov data page (Wayback)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html)
- Tarasov's home page links "Data Sets for public download (eg GLAC1-D)". Source: [Tarasov home page (Wayback, 2025-08-05)](https://web.archive.org/web/20250805163132/https://www.physics.mun.ca/~lev/)
- An EGU 2026 abstract titled "GLAC3 rates and phasing: the first joint history matching of global last glacial cycle ice sheet evolution and regional earth rheology" (Tarasov, Dalton, Dyke and others) opens with "GLAC3 is the first history matching of every last glacial cycle ice sheet." The page gives no data repository, DOI or download link for GLAC3. Source: [EGU26-15518](https://meetingorganizer.copernicus.org/EGU26/EGU26-15518.html)
- A search also returned an EGU 2023 abstract on GLAC3's Greenland and Antarctic components and Lecavalier and Tarasov (The Cryosphere, 2025) on an Antarctic ensemble of 9,293 Glacial Systems Model runs. I saw only search summaries for these, not the full text. Source: [EGU23-10574](https://meetingorganizer.copernicus.org/EGU23/EGU23-10574.html); [Lecavalier and Tarasov 2025, TC 19, 919](https://tc.copernicus.org/articles/19/919/2025/)
- Kageyama et al. (2017) say the forcings "will also be added to the ESGF Input4MIPS repository". Source: [Kageyama et al. 2017, GMD 10, 4035, Code and data availability](https://gmd.copernicus.org/articles/10/4035/2017/)

### Inferences
- The file name probably encodes the component runs. "N9894" matches Tarasov's North American run nn9894 (the "more LGM ice volume" variant), and "GrB" matches the hand-tuned Greenland component "GrB". "GE90227" and "A6005" likely label the Eurasian and Antarctic runs. No documentation decodes the name. Note that Tarasov's own Antarctic download is run nn4041, which may not be the Antarctic run inside the PMIP4 combined file.
- The PMIP4 files have stayed the same since at least 2019, so the 2016/2017 files are the current "GLAC-1D for PMIP4" as of November 2026.
- Because the topography file's title says "GLAC-1D sample", the PMIP4 product is one representative ensemble member per region, not an ensemble mean.

### Gaps
- No dataset DOI exists on the PMIP4 page, the ShareBox, or Tarasov's page. Cite the papers and the PMIP4 page URL instead.
- I did not check whether GLAC-1D ever reached ESGF input4MIPs.
- I found no public GLAC3 (or "GLAC-2") gridded data as of November 2026. The EGU 2026 abstract names only the author's email for contact.
- Tarasov's live site could not be reached on 2026-11-26. It may have changed after the August 2025 Wayback capture.

## 2. Requested citation text

### Takeaway
PMIP4 asks users to "Please cite **all** the following papers", and lists five. Tarasov's own page assigns papers per component and cites a different Greenland paper (2003 JGR) from the one PMIP4 lists (2002 GJI). The Eurasian component has no peer-reviewed reference; its only listed citation is a 2014 IGS symposium abstract.

### Cited findings
- The PMIP4 references, verbatim as listed:
  1. Lev Tarasov and W. Richard Peltier, "Greenland glacial history and local geodynamic consequences", Geophysical Journal International, 150, July 2002, pages 198-229, doi:10.1046/j.1365-246X.2002.01702.x
  2. Lev Tarasov, Arthur S. Dyke, Radford M. Neal and W.R. Peltier, "A data-calibrated distribution of deglacial chronologies for the North American ice complex from glaciological modeling", Earth and Planetary Science Letters, Volumes 315-316, 15 January 2012, pages 30-40, doi:10.1016/j.epsl.2011.09.010
  3. Robert D. Briggs, David Pollard, Lev Tarasov, "A data-constrained large ensemble analysis of Antarctic evolution since the Eemian", Quaternary Science Reviews, Volume 103, 1 November 2014, pages 91-115, doi:10.1016/j.quascirev.2014.09.003
  4. Lev Tarasov, Anna Hughes, Richard Gyllencreutz, Oystein Strand Lohne, Jan Mangerud and John-Inge Svendsen, "The global GLAC-1c deglaciation chronology, melwater pulse 1-a, and a question of missing ice", IGS Symposium on Contribution of Glaciers and Ice Sheets to Sea-Level Change, 2014
  5. Ayako Abe-Ouchi et al., "Insolation-driven 100,000-year glacial cycles and hysteresis of ice-sheet volume", Nature, 500, 190-193, 2013, doi:10.1038/nature12374

  Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- Tarasov's page asks users to "Please cite appropriate references below when using these datasets". It lists "GLAC1-D NA: ... Tarasov ... Dyke, ... Neal, and ... Peltier ... Earth and Plan. Sci. Let., 2012", "GLAC1-D ANT: Robert Briggs, David Pollard, and Lev Tarasov ... Quaternary Science Reviews, 103, 91-115, 2014", and "GLAC1-D GR: L. Tarasov and W. R. Peltier, Greenland glacial history, borehole constraints and Eemian extent, J. Geophys. Res. vol. 108(B3), 2124-2143, 2003." Source: [Tarasov data page (Wayback)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html)
- The freshwater-flux file header (written by Tarasov, dated "march 21/16") reads: "For North Am: Tarasov et al, 2012 / For Greenland, Tarasov and Peltier, 2002 / For Antarctica, Briggs et al, 2014 / For Eurasia, hopefully fall 2016". Source: file inspection of `GLAC-1D_fwf_uniform.txt` from the [ShareBox folder](https://sharebox.lsce.ipsl.fr/index.php/s/yfuUw91ruuJXroC)
- Ivanovic et al. (2016) describe the combination: "The GLAC-1D reconstruction is combined from different sources (Briggs et al., 2014; Tarasov et al., 2012; Tarasov and Peltier, 2002) and whilst it is mostly published, there are some new components". They add: "The Eurasian and North American components are from Bayesian calibrations of a glaciological model (Tarasov et al., 2012; this study)". Source: [Ivanovic et al. 2016, GMD 9, 2563, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Kageyama et al. (2017) cite GLAC-1D as "(Tarasov et al., 2012; Briggs et al., 2014; Ivanovic et al., 2016)". Source: [Kageyama et al. 2017, Sect. 4.3](https://gmd.copernicus.org/articles/10/4035/2017/)

### Inferences
- A safe attribution cites all five PMIP4 papers plus Ivanovic et al. (2016), doi:10.5194/gmd-9-2563-2016, which is the first peer-reviewed description of the combined product and of the Eurasian component ("this study"). Abe-Ouchi et al. (2013) belongs to the 140 to 122 ka file. It is not needed if only the 26 to 0 ka file is used, but PMIP4 asks for "all".
- For Greenland, citing both Tarasov and Peltier 2002 (GJI, which PMIP4 lists) and 2003 (JGR, which Tarasov lists) covers both providers' requests.

### Gaps
- No peer-reviewed paper for the GLAC-1D Eurasian component appears in either provider's list. The "fall 2016" paper the fwf header anticipates is not cited anywhere I found.

## 3. Licence and terms of use

### Takeaway
No licence is stated anywhere: not on the PMIP4 GLAC-1D page, the PMIP4 ice page, Tarasov's data page or home page, nor in the netCDF global attributes. The only stated conditions are citation requests. Redistribution, derived products and re-export (GeoJSON, GeoParquet, tiles) are neither permitted nor forbidden in writing.

### Cited findings
- PMIP4's only usage text is "Please cite **all** the following papers". The page has no licence, terms of use or redistribution statement. Searching the rendered page HTML for "licen", "creative commons" and "cc-by" returned nothing. Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- The PMIP4 ice page's "How to use the data" section asks modelling groups to "send a copy the BC data //as seen by your model// to Jean-Yves Peterschmitt: netCDF file and plot". This is a request to PMIP participants, not a licence. Source: [PMIP4 ice-sheet data page (raw)](https://pmip4.lsce.ipsl.fr/doku.php/data:ice?do=export_raw)
- Tarasov's page calls the files "Data Sets for public download" and asks users to "Please cite appropriate references below when using these datasets". Neither his home page nor his data page contains "licence", "license", "copyright" or "terms" (the only matches came from the Wayback Machine's own banner). Source: [Tarasov data page (Wayback)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html); [Tarasov home page (Wayback)](https://web.archive.org/web/20250805163132/https://www.physics.mun.ca/~lev/)
- The netCDF global attributes contain only `history`, `Conventions` and `title`. There is no `license` or `references` attribute. Source: file inspection (`ncdump -h`)
- The GMD protocol papers are under Creative Commons Attribution 3.0 (Ivanovic et al. 2016). That licence covers the article text, not the dataset. Source: [Ivanovic et al. 2016 landing page](https://gmd.copernicus.org/articles/9/2563/2016/)
- The contacts listed for questions are Jean-Yves Peterschmitt (technical, Jean-Yves.Peterschmitt@lsce.ipsl.fr), Ruza Ivanovic (Last Deglaciation) and Masa Kageyama (LGM). Lev Tarasov's address on his home page is "lev At mun D0t ca". Source: [PMIP4 ice-sheet data page (raw)](https://pmip4.lsce.ipsl.fr/doku.php/data:ice?do=export_raw); [Tarasov home page (Wayback)](https://web.archive.org/web/20250805163132/https://www.physics.mun.ca/~lev/)

### Inferences
- Without a licence, the default copyright position applies, and that position depends on jurisdiction. Public anonymous download plus a citation request implies attribution-based reuse is expected, but it is not a written grant. Before shipping derived GeoJSON, GeoParquet or tiles in a public atlas, ask Lev Tarasov (data author) for written permission, and record the reply in the source record.

### Gaps
- Licence: unknown, because neither provider states one.
- Redistribution of the raw files: unknown, because no text addresses it.
- Derived products and re-export: unknown, because no text addresses it.

## 4. Temporal coverage and native time slices

### Takeaway
The 26 to 0 ka file has 261 slices at 100-year spacing. The time coordinate is in thousands of years, runs from -26.0 to 0.0, and carries no units attribute. The documentation calls the range "26k to 0k BP", but no PMIP4 or Tarasov page defines the reference year for "present" or 0.

### Cited findings
- PMIP4 says: "261 time steps in one file : data every 100 years, from 26k to 0k BP" and "time_values = [ -26. , -25.9, -25.8, ... -0.2, -0.1, 0. ]". For the penultimate file: "37 time steps in one file : data every 500 years, from 140k to 122k BP". Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- In the topography file the time variable `T122KP11` has only `axis = "T"` and `standard_name = "time"`, with no `units` or `calendar`. The ice thickness file (`T122KP1`) and the drainage file (`T40H1`) are the same; the drainage time variable lacks even `standard_name`. Values run -26 to 0 in steps of 0.1, ascending, and the first record is t = -26.0. Source: file inspection (`ncdump -h` and record parsing)
- Ivanovic et al. (2016) state: "For GLAC-1D, the data are at 100-year intervals for 21-0 ka". They define ka in the title as "thousand years before present", without a reference year. Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Ivanovic et al. (2016) say the Greenland component is "the hand-tuned glaciological model of Tarasov and Peltier (2002) updated to the GICC05 age chronology (Rasmussen et al., 2006)". Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Tarasov et al. (2012) state: "unless otherwise specified, ages are calendar years before present". The margin chronology was converted "using the INTCAL04 14C to calendar year conversion of Reimer et al. (2004)". Source: [Tarasov et al. 2012 preprint (Wayback copy of Tarasov's PDF)](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)
- The header of the companion fwf file labels its first column "time (kyr CE)", although the values are negative and run from -27.0 upwards. Source: file inspection of `GLAC-1D_fwf_uniform.txt`

### Inferences
- Treat time as calendar ka before present: t = -20.0 means 20,000 calendar years BP. In an atlas, the 20,000 BCE start corresponds to about 21.95 ka BP if BP means 1950 CE.
- The reference year is ambiguous. INTCAL calibration implies BP = 1950 CE for the radiocarbon-based North American margins. GICC05 ages are b2k (before 2000 CE), so the Greenland component's timescale may be offset by 50 years. At 100-year resolution the offset is below one step.
- The "kyr CE" label in the fwf file is internally inconsistent and should not be read as CE dates.

### Gaps
- The reference year for "present" or 0 is unknown. No provider document defines it, and the files carry no units string.
- Whether the 0 ka slice represents the observed present-day ice sheets (and which epoch of them) is not stated.

## 5. Spatial coverage, grid spacing, dimensions, registration, longitude and latitude order

### Takeaway
The coverage is global. The topography and ice mask file is 360 x 360 at 1 degree longitude x 0.5 degree latitude, with cell-centre coordinates, longitudes 0.5 to 359.5 degrees east, and latitudes south to north. The ice thickness file uses a finer, differently aligned 720 x 720 grid (0.5 x 0.25 degrees) whose longitudes run 180.25 to 539.75.

### Cited findings
- PMIP4 says: "nb_lat, nb_lon = 360, 360", "latitude_values = [ -89.75, -89.25, -88.75, ... 88.75, 89.25, 89.75 ]", "longitude_values = [ 0.5, 1.5, 2.5, ... 357.5, 358.5, 359.5 ]". Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- Ivanovic et al. (2016) state: "GLAC-1D is provided at 1° (longitude) x 0.5° (latitude) horizontal resolution". Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Tarasov et al. (2012) state: "GSM grid resolution for North America is 1.0° longitude by 0.5° latitude." Source: [Tarasov et al. 2012 preprint](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)
- In the topography file the dimensions are `XLONGLOB1 = 360`, `YLATGLOBP5 = 360` and `T122KP11 = UNLIMITED (261)`. Longitude has `units = "degrees_east"`, `modulo = 360.`, `point_spacing = "even"`. Latitude has `units = "degrees_north"`. Values: longitude first 0.5, last 359.5; latitude first -89.75, last 89.75 (ascending, so row 0 is the southernmost). There are no `bounds` variables. Data arrays are ordered (time, lat, lon). Source: file inspection
- In the ice thickness file `GLAC1DHiceF26.nc`, the dimensions are `XLONGLOBP5 = 720` and `YLATGLOBP25 = 720`. Longitude runs from 180.25 to 539.75 (`modulo = 360.`) and latitude from -89.875 to 89.875. GDAL reports origin (-180, 90) and pixel size (0.5, -0.25). The drainage pointer file uses the same 720 x 720 grid. Source: file inspection (`ncdump`, `gdalinfo`)

### Inferences
- Registration is cell-centre: the coordinates sit at half-steps (0.5, 1.5, ...; -89.75, ...), so cell edges fall on whole and half degrees (0 to 360, -90 to 90). The registration is inferred from the coordinate values, since no bounds or documentation state it.
- The topography file spans 0 to 360 degrees. To match a -180 to 180 atlas, roll it by 180 columns. The ice thickness file's longitudes above 360 must be wrapped (subtract 360), which gives -179.75 to 179.75.

### Gaps
- None for grid geometry. Registration is inferred, not documented.

## 6. Horizontal CRS and earth model

### Takeaway
The CRS is not stated. Neither the files nor the documentation give a CRS, datum, ellipsoid or `grid_mapping`; the coordinates are bare geographic degrees. The underlying GIA model assumes a spherically symmetric Earth.

### Cited findings
- The netCDF files carry no `grid_mapping`, `crs` or `spatial_ref` variables or attributes. They hold only longitude and latitude coordinate variables with `degrees_east` and `degrees_north` units. Source: file inspection (`ncdump -h`)
- Tarasov et al. (2012) state: "the viscoelastic response model currently employed is linear and assumes a spherically symmetric earth rheology." Source: [Tarasov et al. 2012 preprint](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)

### Inferences
- The GSM and GIA computations use a spherical Earth, so the grid is best treated as geographic lat/lon on a sphere. At 0.5 to 1 degree resolution, the difference between spherical latitude and WGS84 geodetic latitude (up to about 0.19 degrees) is below one cell. Tagging the data as EPSG:4326 for display is a convention the atlas adopts, not something the provider states.

### Gaps
- Horizontal CRS or ellipsoid: unknown, because the provider does not state it.

## 7. Variables, meanings, units and sign conventions

### Takeaway
The main file holds HDC (surface elevation in metres relative to contemporaneous sea level, which includes ice surface on land and shelves and bathymetry over open ocean), HDCB (the same, except that under ice shelves it gives the base of the floating ice), and ICEM (ice fraction from 0 to 1). It has no separate bedrock or ice thickness field. Grounded-ice thickness comes from a different file (`GLAC1DHiceF26.nc`, variable HGLOBH) on a different grid, which PMIP4 does not document.

### Cited findings
- The PMIP4 definitions, verbatim:
  - "HDC: GLAC contemp. elevation(masl), meters. On continents (including ice sheets) and ice shelves: surface altitude (including ice sheets/shelves). On ice-free ocean: bathymetry"
  - "HDCB: GLAC contemp. elevation(masl), bathymetry for floating ice, meters. On continents (including ice sheets) and ice shelves: surface altitude (including ice sheets). On ice-shelves: altitude of the bottom of the floating ice. On ice-free ocean: bathymetry"
  - "ICEM: GLAC ice mask, fraction. Ice fraction values between 0.0 (no ice) and 1.0 (100% ice)"

  Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- PMIP4 notes: "The land-sea mask can be computed with: HDCB > 0 : ls_mask = 1 (land); HDCB ≤ 0 : ls_mask = 0 (no land)". It also says computing "HDC-HDCB" yields "ice-shelves thickness where there are ice shelves, 0.0 everywhere else". Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d)
- Kageyama et al. (2017), Table 2, repeats these definitions. They note that land fraction "is not directly available in the GLAC-1D reconstruction" and that "for GLAC-1D, the land-sea mask for the present and for the LGM are defined as where topography is positive". Source: [Kageyama et al. 2017, Sect. 4.3 and Table 2](https://gmd.copernicus.org/articles/10/4035/2017/)
- The file attributes give `HDC:long_name = "GLAC contemp. elevation(masl)"` and `HDCB:long_name = "GLAC contemp. elevation(masl), bathymetry for floating ice"`. HDC and HDCB carry `history = "From hd05"`. `ICEM:long_name = "GLAC ice mask"` with `history = "From TOPicemsk.GLACDN9894GE90227A6005GGrBgic"`. No variable has a `units` attribute; the units ("meters", "fraction") appear only on the wiki. All three are stored as double. Source: file inspection
- Sampled values from file inspection:
  - At t = -26: HDC ranges from -8398.5 to 5866.4 m, ICEM from 0 to 1 with 195 distinct values, 50,754 cells have HDCB > 0, and HDC - HDCB reaches 4,484.9 m.
  - At t = 0: HDC ranges from -8502.1 to 5790.0 m, 43,155 cells have HDCB > 0, and HDC - HDCB reaches 1,689.7 m.
  - A cell near Hudson Bay (60.25 N, 274.5 E) has HDC 2470 m with ICEM 1.0 at t = -26, and HDC -166 m with ICEM 0.0 at t = 0.

  Source: file inspection (record parsing)
- A deep Pacific cell (about 20 S, 199.5 E) reads HDC -4668.6 m at t = -26 and -4773.4 m at t = 0. The open-ocean "bathymetry" shifts by about 105 m, consistent with depths measured from contemporaneous sea level. Source: file inspection (record parsing)
- The ice thickness file's variable is `HGLOBH`, with `long_name = "IF HGLOBH1 THEN HGLOBH1 ELSE 0"`, `_FillValue = -1.e+34` and no units. The maximum is 4,157.8 m at t = -26 and 4,076.4 m at t = 0, the minimum is 0, and no cells are fill (100% valid) in the slices checked. Source: file inspection (`gdalinfo -stats`)
- Tarasov's separate per-component thickness files "include floating ice (ice shelves)". Source: [Tarasov data page (Wayback)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html)
- The drainage file holds `IX` and `JY` (float, from "FWFpointer.ICEsheet.1.dat"), which are river routing pointer indices. Source: file inspection

### Inferences
- "contemp. elevation(masl)" means elevation above the sea level of that time slice. The roughly 105 m deepening of open-ocean HDC from 26 ka to 0 ka supports this: HDC is paleo-topography relative to paleo sea level, not relative to modern sea level.
- Bedrock elevation under grounded ice cannot be read directly. It could be approximated as HDC minus HGLOBH, after regridding HGLOBH to the topography grid. That derivation is not documented.
- HGLOBH is presumably ice thickness in metres. The values support it, but the file has no units attribute.

### Gaps
- The PMIP4 page does not document `GLAC1DHiceF26.nc` (units, whether it includes shelves, grid) or the drainage file. Their content comes only from file inspection.
- No bedrock variable or present-day reference topography is supplied in the PMIP4 GLAC-1D files.

## 8. How the topography is constructed, the Earth model, and the anomaly method

### Takeaway
GLAC-1D topography is GIA-model output: the four regional glaciological model runs were combined under GIA post-processing for a near-gravitationally self-consistent solution, with Patagonia and Iceland topography adjusted following ICE-5G. The North American component used the VM5a viscosity structure. Both PMIP4 protocols recommend applying the topography as an anomaly from present-day topography added to the model's own present-day topography.

### Cited findings
- Ivanovic et al. (2016): "The four components (North America, Eurasia, Antarctica and Greenland) were combined under glacial isostatic adjustment (GIA) post-processing for a near-gravitationally self-consistent solution (Tarasov and Peltier, 2004), which was tested against complete GIA solutions. The topography in the global combined solution was adjusted in Patagonia and Iceland following ICE-5G (Peltier, 2004), but the changes in these ice caps are not reflected in the ice mask." Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Ivanovic et al. (2016), anomaly method: "Ice surface elevation (topography) should be implemented as an anomaly from present-day topography and added to the model's present-day topography after regridding onto the model resolution, following the previous LGM experimental protocol (PMIP LGM Working Group, 2010, 2015)." Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Ivanovic et al. (2016), Table 1, on bathymetry: "Keep consistent with the coastlines, using either: Data associated with the ice sheet; Preindustrial bathymetry". Table 2 adds: "Orography is updated on the same time step as the ice sheet." Source: [Ivanovic et al. 2016, Tables 1 and 2](https://gmd.copernicus.org/articles/9/2563/2016/)
- Kageyama et al. (2017), Step 2: "The LGM orography is implemented by adding the LGM-present anomaly in orography computed in step 0 to the piControl orography." For models needing sub-grid statistics, "the anomaly method should be applied for this high-resolution data set before computation of the parameters depending on fine-scale orography." Step 0 says "the topography on the continents can be defined for the present and the LGM, and the difference in orography diff_orog can be computed. Similarly, differences in bathymetry can also be computed." Source: [Kageyama et al. 2017, Sect. 4.3](https://gmd.copernicus.org/articles/10/4035/2017/)
- Tarasov et al. (2012): "Isostatic response is computed with the VM5a viscosity structure." The paper says the "previous calibrations were carried out with the VM2L90 (version with 90 km lithospheric thickness) earth rheology". It also says: "The visco-elastic solver is asynchronously coupled with the rest of the GSM (bed response computed every 100 years)... RSL is computed off-line ... and is gravitationally self-consistent except for an eustatic correction for marine load changes". Source: [Tarasov et al. 2012 preprint](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)

### Inferences
- For an atlas, the protocol implies: compute the anomaly HDC(t) - HDC(0) on the GLAC-1D grid, regrid it, and add it to a modern high-resolution DEM such as GEBCO. Paleo sea level is already built into HDC, because HDC is relative to contemporaneous sea level, so the shoreline is where (modern DEM + anomaly) = 0. This follows from the variable definitions and the protocol text, not from an explicit provider recipe for maps.
- Patagonia and Iceland topography change without matching ICEM ice, so ice masks there will be missing at LGM.

### Gaps
- The viscosity profile used for the global combined GIA post-processing (as opposed to the North American calibration) is not stated in Ivanovic et al. (2016). It is probably VM5a, but that is unconfirmed.
- The Earth models used for the Antarctic (Briggs et al. 2014) and Eurasian components were not checked in primary text for this note.

## 9. Method summary

### Takeaway
Each regional component comes from the MUN Glacial Systems Model (GSM), a 3D thermomechanical ice sheet model coupled to a visco-elastic bed. North America and Eurasia were calibrated by Bayesian methods (MCMC with neural network emulators) against RSL, geodetic and margin-chronology data. Antarctica is a scored ensemble of 3,344 runs, and Greenland is a hand-tuned model run.

### Cited findings
- Ivanovic et al. (2016): "The Eurasian and North American components are from Bayesian calibrations of a glaciological model (Tarasov et al., 2012; this study), the Antarctic component is from a scored ensemble of 3344 glaciological model runs (Briggs et al., 2014) and the Greenland component is the hand-tuned glaciological model of Tarasov and Peltier (2002) updated to the GICC05 age chronology". The four components "employ dynamical ice sheet models that have been constrained with relative sea-level data. Where available, they have also been constrained by geologically inferred deglacial ice margin chronologies, pro-glacial lake levels, ice-core temperature profiles, present-day vertical velocities, past ice thickness, and present-day ice configuration." Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Tarasov et al. (2012) abstract: the authors "present a distribution of high-resolution glaciologically-self-consistent deglacial histories for the North American ice complex calibrated against a large set of RSL, marine limit, and geodetic data. The history is derived from ensemble-based analyses using the 3D MUN glacial systems model and a high-resolution ice-margin chronology derived from geological and geomorphological observations... Bayesian calibration of the model is carried out using Markov Chain Monte Carlo methods in combination with artificial neural networks trained to the model results." The ensemble runs "are generated as a Latin Hypercube with a prior distribution derived from previous work". Source: [Tarasov et al. 2012 preprint](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)
- Ivanovic et al. (2016) on GLAC-1D compared with ICE-6G_C: "GLAC-1D is derived with fewer degrees of freedom given the internal constraints of glacial physics and assumptions in the climate forcing (which in part depends on climatologies derived from PMIP2 and PMIP3 results). GLAC-1D incorporates additional constraints ... inferred pro-glacial lake levels for North America as well as proximity to the present-day observed Antarctic Ice Sheet ... GLAC-1D is subject to the critical physical feedbacks/constraints of ice (and bed) thermodynamics and bed surficial geology on ice streaming". Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Ivanovic et al. (2016) on ice extent constraints: "The two reconstructions incorporate similar constraints for North American ice sheet extent (i.e. Dyke, 2004). For Eurasia, ICE-6G_C follows the ice extent provided by Gyllencreutz et al. (2007), whereas GLAC-1D uses data from Hughes et al. (2015)." Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)

### Inferences
- GLAC-1D ice margins in Eurasia trace back to DATED-1 (Hughes et al. 2015/2016), and in North America to Dyke (2004). The atlas could cross-check its ice margins against those compilations.

### Gaps
- The number of calibration parameters and ensemble size for the Eurasian component are not given in the sources read.

## 10. Published uncertainty and known differences from ICE-6G_C

### Takeaway
The PMIP4 product is a single deterministic member with no uncertainty layer. The calibrations produced ensembles (for example North American 20 ka volume of 70.1 ± 2.0 m eustatic), but no spread fields are distributed. GLAC-1D falls 10 to 22 m short of far-field sea-level proxies at LGM, 10 to 15 m short compared with ICE-6G_C. Its North American ice reaches about 3500 m elevation against about 4000 m in ICE-6G_C.

### Cited findings
- Ivanovic et al. (2016): "all these extra constraints and physics come at the cost of a 10 to 22 m shortfall in GLAC-1D relative to far-field relative sea-level proxies (a 10 to 15 m shortfall compared to ICE-6G_C). This is part of the so-called 'missing ice' problem (Clark and Tarasov, 2014) ... Both ICE-6G_C and GLAC-1D are subject to as yet unquantified uncertainties, such as the impact of lateral inhomogeneity in the viscous structure of the Earth." Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Ivanovic et al. (2016): "The main differences between the reconstructions are in the shape and volume of individual ice sheets. In particular, the North American Ice Sheet reaches an elevation of 4000 m in ICE-6G_C, but is only 3500 m high in GLAC-1D. Similarly, the shape and thickness of the Barents Sea Ice Sheet are not the same in the two reconstructions." They also note "the Barents Sea deglaciates earlier in GLAC-1D than in ICE-6G_C". Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- Kageyama et al. (2017): "These ice-sheet reconstructions significantly differ with each other, in particular in terms of altitude, with differences reaching several hundred metres over North America and Fennoscandia". Source: [Kageyama et al. 2017, Sect. 4.3](https://gmd.copernicus.org/articles/10/4035/2017/)
- The fwf file header (Tarasov): "NOTE, the GLAC-1D has a far-field RSL shortfall at LGM, so I would advise scaling the anomaly below by 1.15 (in part to make up for missing ice caps such as Iceland, Tibet, Patagonia,..)". Source: file inspection of `GLAC-1D_fwf_uniform.txt`
- Tarasov et al. (2012): "20 ka ice volume for North America was likely 70.1 ± 2.0 m eustatic". The North American contribution to MWP-1a "was likely between 9.4 and 13.2 m eustatic over a 500 year interval". These results are stated as "Given the model (including choice of calibration parameters), input and constraint data sets, and VM5a earth rheology". Source: [Tarasov et al. 2012 preprint](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)
- Tarasov et al. (2012) note: "a lack of error bars for presently available earth rheologies" and "The model resolution is a fourth source of error. Many of the smaller Arctic ice streams are not resolved with the given grid resolution". Source: [Tarasov et al. 2012 preprint](https://web.archive.org/web/20250810094350/https://www.physics.mun.ca/~lev/g9p2f.pdf)
- Tarasov's page describes the trade-off between North American variants: nn9927 is a "better fit to constraints, but less LGM ice volume" and nn9894 has a "bit worse fits but more LGM ice volume". Source: [Tarasov data page (Wayback)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html)

### Inferences
- The atlas cannot derive per-cell uncertainty from GLAC-1D. The spread between GLAC-1D and ICE-6G_C (several hundred metres of elevation over the North American and Fennoscandian ice, and different Barents Sea timing) is the practical structural-uncertainty proxy.
- Ice caps outside the four modelled sheets (Iceland, Tibet, Patagonia and others) are missing or only topographic in GLAC-1D, so its ice mask under-represents small glaciated areas.

### Gaps
- No published GLAC-1D global LGM sea-level equivalent figure appears in the PMIP4 documentation, only the shortfall range.
- Ensemble spread fields: not distributed by PMIP4 or Tarasov.

## 11. Import gotchas

### Takeaway
The PMIP4 product is one 812 MB netCDF classic file holding all 261 slices of three double-precision variables, plus a separately gridded netCDF-4 ice thickness file. The components are already merged, not split by ice sheet. Time has no units, no variables have units attributes, and the topography and thickness grids differ in both resolution and longitude origin.

### Cited findings
- The file count is five in the PMIP4 folder (992,558,022 bytes in total). The atlas needs `TOPicemsk.GLACD26kN9894GE90227A6005GGrBgic.nc` (811,823,560 bytes) and, for ice thickness, `GLAC1DHiceF26.nc` (60,121,296 bytes). Source: file inspection of [ShareBox folder](https://sharebox.lsce.ipsl.fr/index.php/s/yfuUw91ruuJXroC)
- Formats differ. The topography file is netCDF classic (magic "CDF\x01", 64-bit offset not used) with an unlimited record dimension and the variables HDC, HDCB, ICEM as double (8 bytes); each time record is 3,110,408 bytes. `GLAC1DHiceF26.nc` and `GLAC1DdrainagePointerF26ka.nc` are netCDF-4/HDF5, with HGLOBH chunked at (1, 720, 720) and deflate level 1. Source: file inspection
- Fill values are `_FillValue = missing_value = -1.e+34` on every data variable. The sampled slices (t = -26, -20, 0) contain no fill cells in HDC, HDCB, ICEM or HGLOBH, so the grids are fully populated, including ocean. Source: file inspection
- The components come merged. "all the variables and all the time steps are in the same file". The four ice sheets are combined into one global grid; separate per-ice-sheet thickness files exist only on Tarasov's page (NA+GR, ANT) over 120 to 0 ka, and none for Eurasia. Source: [PMIP4 GLAC-1D page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d); [Tarasov data page (Wayback)](https://web.archive.org/web/20250805171133/https://www.physics.mun.ca/~lev/dataAccess.html)
- Dimension and coordinate names are Ferret-style and not CF-standard (`XLONGLOB1`, `YLATGLOBP5`, `T122KP11`; `XLONGLOBP5`, `YLATGLOBP25`, `T122KP1`; `T40H1`), although the files claim `Conventions = "CF-1.6"` and give `standard_name`s. Source: file inspection
- Kageyama et al. (2017) say the variable names and resolution "have not been modified" from what the reconstruction authors supplied. They report that the GLAC-1D land-ice mask has small holes: "for GLAC_1D, 62 points are filled in". They also found "4" isolated continental points well below sea level (threshold -500 m) in GLAC-1D, and the Caspian Sea "is absent from the land-sea masks computed from step 0 because it is higher than global sea level at the LGM". Source: [Kageyama et al. 2017, Sect. 4.3](https://gmd.copernicus.org/articles/10/4035/2017/)
- The 2016 protocol notes that Patagonia and Iceland topography changes "are not reflected in the ice mask". Source: [Ivanovic et al. 2016, Sect. 2.4](https://gmd.copernicus.org/articles/9/2563/2016/)
- The download is anonymous on 2026-11-26, but a commented-out note in the wiki source says files were once password-protected. Source: [PMIP4 GLAC-1D page (raw)](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_glac_1d?do=export_raw)

### Inferences
- The importer should:
  - set time units explicitly (ka BP, with the reference-year caveat);
  - roll the topography grid from 0-360 to -180-180 and wrap HGLOBH longitudes above 360;
  - regrid HGLOBH (0.5 x 0.25 degrees) onto the topography grid, or the reverse, before combining;
  - derive land from HDCB > 0, then handle inland basins below contemporaneous sea level (the Caspian, Dead Sea, Death Valley), which this rule mis-classifies;
  - treat ICEM as fractional and choose a threshold (Ivanovic et al. 2016 figures plot ice "where the fractional ice mask is more than 0.5").
- To read the 812 MB file into memory as double for all three variables you need about 812 MB of RAM. Read slice by slice.
- Pin the md5sums from the PMIP4 table in the source record so a changed upstream file is detected.

### Gaps
- The full time series of the topography file was not scanned for fill values; only 3 of the 261 slices were checked.
- How HDC at t = 0 compares with modern observed topography (for example GEBCO, ETOPO) was not quantified here.
