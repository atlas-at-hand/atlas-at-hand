# ICE-6G_C (VM5a) as distributed for PMIP4: source review fact sheet

Research date: 2026-11-26. Method notes for the report writer:

- The PMIP4 wiki pages were read as raw DokuWiki source (`?do=export_raw`), so quotes are verbatim.
- The live Peltier data page (`https://www.atmosp.physics.utoronto.ca/~peltier/data.php`) fails TLS verification ("unable to verify the first certificate"). I did not bypass certificate checks. I read the Internet Archive capture of 2026-10-19 instead, so Peltier-page facts are "as of 2026-10-19".
- I downloaded two PMIP4 10-arc-minute files (0 ka and 21 ka) from the PMIP4 ShareBox. Their md5 sums match the PMIP4 table: `5ba8c0df48a12132238ffcbf675578e0` for 0 ka and `9443668583800099ce9e865be90e4ad6` for 21 ka.
- I also downloaded the archived Peltier 1-degree files for 0 ka and 21 ka, plus the ICE-7G_NA 21 ka file, and read their headers with `ncdump -h`. Statements marked "file header" or "file inspection" come from those files.

## 1. Files, versions, download URLs, DOI, and resolution PMIP4 uses

### Takeaway
PMIP4 distributes 48 netCDF files named `I6_C.VM5a_10min.<age>.nc` on a 10-arc-minute grid (1080 x 2160) from a public LSCE ShareBox link, plus one freshwater-flux text file. The Peltier group separately distributes 48 gzipped 1-degree files named `I6_C.VM5a_1deg.<age>.nc.gz`. Neither the data nor the PMIP4 wiki has a dataset DOI. The PMIP4 page offers only the 10-minute set, and the PMIP4 papers say ICE-6G_C exists at both resolutions without recommending one.

### Cited findings
- The PMIP4 ICE-6G-C page states the grid as "nb_lat, nb_lon = 1080, 2160 (regular 10 minutes intervals)" and file names as "`I6_C.VM5a_10min.<time_slice>.nc` with <time_slice> in [0, 0.5, 1, ..., 20, 20.5, 21, 22, 23, 24, 25, 26]". Source: [PMIP4 ICE-6G-C ice-sheet data](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- The PMIP4 download section reads: "If you want to download a file, click on the [ice_sheet download link](https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG) and then on the file you need." The page lists an md5 sum for each of the 48 `.nc` files and for `I6_C.VM5a_fwf_uniform.txt`, 49 files in all. Source: [PMIP4 ICE-6G-C ice-sheet data](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- The page source also contains this sentence inside a DokuWiki comment block (`/* ... */`), which the rendered page does not show: "The files are currently protected by a password. Get in touch with Jean-Yves Peterschmitt if you need to access them." On 2026-11-26 the ShareBox link returned files without a password, through the URL pattern `https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG/download?path=%2F&files=<filename>`. Source: [PMIP4 page raw source](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c?do=export_raw), and my download test.
- The PMIP4 page was last modified "2019/11/18 10:52" by jypeter. The ice landing page was last modified 2019/02/25. Source: [PMIP4 ICE-6G-C ice-sheet data](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c), [PMIP4-CMIP6 ice-sheet data](https://pmip4.lsce.ipsl.fr/doku.php/data:ice)
- The PMIP4 ice landing page says: "The input data for the boundary conditions is available in netCDF files provided by Dick Peltier and Lev Tarasov." Its "Data history" section promises a change list ("The data files may change a bit (rename or standardize the data, etc...) and you will find the change list below"), but the list is empty. Source: [PMIP4-CMIP6 ice-sheet data](https://pmip4.lsce.ipsl.fr/doku.php/data:ice)
- The 10-minute file global attributes are `Model = "ICE=ICE-6G_C, Viscosity=VM5a"`, `Date = "July 13,2015"`, and `Author = "W.R. Peltier, Dept of Physics, Univ of Toronto,Canada"`. Source: file header of `I6_C.VM5a_10min.21.nc` from the [PMIP4 ShareBox](https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG)
- Kageyama et al. 2017 says the PMIP4 variables "can be found on the PMIP4 website (http://pmip4.lsce.ipsl.fr), as provided by the authors of the reconstructions. In particular, the variable names and the resolution have not been modified." Source: [Kageyama et al. 2017, GMD 10, 4035, Sect. 4.3, Step 0](https://doi.org/10.5194/gmd-10-4035-2017)
- Ivanovic et al. 2016: "The ICE-6G_C data set is provided at both 1° horizontal resolution and 10 arcmin horizontal resolution, GLAC-1D is provided at 1° (longitude) × 0.5° (latitude) horizontal resolution." Source: [Ivanovic et al. 2016, GMD 9, 2563, Sect. 2.4](https://doi.org/10.5194/gmd-9-2563-2016)
- The Peltier data page lists ICE-6G_C files for 48 times from 26.0 to 0.0 ka, linking to `datasets/Ice6G_C_VM5a/I6_C.VM5a_1deg.<age>.nc.gz`. Full URL pattern: `https://www.atmosp.physics.utoronto.ca/~peltier/datasets/Ice6G_C_VM5a/I6_C.VM5a_1deg.<age>.nc.gz`. The page states: "Each file contains information for points on a 1x1 degree global grid." Source: [Peltier data page, archived 2026-10-19](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The Peltier page also offers `datasets/ICE-6G_C_IceThickness_1deg.nc.gz`: "A file containing the ice-thickness for all times from 122Ka to the present ... This is again on a 1x1 degree grid (lower resolution than used in the calculation of predicted quantities). The longitudes are at 0.5,1.5,.. 359.5. They were initially given incorrectly as integer values." The page adds: "This ice-loading needs to be processed by the Sea Level Equation (SLE) solver in order to determine the history of grounded ice variation and paleo-topography." Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The Peltier data page has no link to the 10-minute ICE-6G_C files. The 10-minute set appears only on the PMIP4 ShareBox. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php) (link list inspected); [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- The Peltier 1-degree file global attributes are `Date = "November 14,2014"`. The 0 ka gzip member is stamped 2015-02-12, so the 0 ka file was regenerated after the others. Source: file headers and gzip metadata of `I6_C.VM5a_1deg.21.nc.gz` and `I6_C.VM5a_1deg.0.nc.gz` from the [archived Peltier datasets](https://web.archive.org/web/2026/https://www.atmosp.physics.utoronto.ca/~peltier/datasets/Ice6G_C_VM5a/I6_C.VM5a_1deg.21.nc.gz)
- ICE-6G_D is listed on the Peltier page, but only for present-day rate fields (`Ice6G_D_VM5a_O512/drad.12mgrid_512.nc`, `Hvel.12mgrid_512.nc`). It has no time-slice paleotopography files. Its citation is Peltier, Argus and Drummond (2018), doi:10.1002/2016JB013844. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- Kageyama et al. 2017: "The forcings will also be added to the ESGF Input4MIPS repository (https://esgf-node.llnl.gov/projects/input4mips/...)". Source: [Kageyama et al. 2017, Code and data availability](https://doi.org/10.5194/gmd-10-4035-2017)

### Inferences
- PMIP4 implicitly points modelling groups to the 10-minute set. The 1-degree set is the Peltier-site product.
- The two sets differ in content. The 10-minute files have no ice thickness and no `Topo_Diff` (see section 6). They also differ in production date: November 2014 or February 2015 for the 1-degree files, July 2015 for the 10-minute files.
- No DOI exists for the data. Cite the papers, and pin the version by file name, provider date attribute, and md5 checksum.

### Gaps
- I did not confirm whether ICE-6G_C was ever published on ESGF input4MIPs. Kageyama et al. 2017 only says it "will also be added". I did not search the ESGF index.
- I could not read the live Peltier page because of the TLS chain error. The 2026-10-19 archive capture is the latest I saw, and it says "This page was last updated on December 17, 2019".
- The md5 table for the 1-degree Peltier files is unknown. The Peltier page publishes no checksums.

## 2. Citation text requested

### Takeaway
The provider and PMIP4 both ask users to cite two papers, Argus et al. 2014 (GJI) and Peltier, Argus and Drummond 2015 (JGR Solid Earth). PMIP4 asks users to cite "all" of them.

### Cited findings
- PMIP4: "Please cite **all** following papers:"
  - Argus, D.F., Peltier, W.R., Drummond, R. and Moore, A.W., "The Antarctica component of postglacial rebound model ICE-6G_C (VM5a) based upon GPS positioning, exposure age dating of ice thicknesses, and relative sea level histories". Geophys. J. Int., 198, 537-563, 2014, doi:10.1093/gji/ggu140. PMIP4 annotates it as "Describe the new Antarctic component of the model".
  - Peltier, W.R., Argus, D.F. and Drummond, R. (2015), "Space geodesy constrains ice-age terminal deglaciation: The global ICE-6G_C (VM5a) model". J. Geophys. Res. Solid Earth, 120, 450-487, doi:10.1002/2014JB011176. PMIP4 annotates it as "Describe the complete model".
  - Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- Peltier page: "Users of the data sets that define the ICE-6G(VM5a) model and that have been produced by employing it to make predictions of geodetically and geologically observable signals in the Earth system are requested to reference the following publications in which this model was originally presented". The same two papers follow. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The netCDF global attribute `Acknowledgement` reads "Please cite both PAPER1[describes the new Antarctic component of the model] and PAPER2[this describes the complete model]". The `PAPER1` and `PAPER2` attributes hold the two references. In the 1-degree files, `PAPER2` still says "in press, 2014". The 10-minute files give the final 2015 reference. Source: file headers of `I6_C.VM5a_1deg.21.nc` ([Peltier](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)) and `I6_C.VM5a_10min.21.nc` ([PMIP4 ShareBox](https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG))
- The PMIP4 deglaciation protocol and the LGM protocol papers are the references for how PMIP4 uses the data. They are Ivanovic et al. 2016 (doi:10.5194/gmd-9-2563-2016) and Kageyama et al. 2017 (doi:10.5194/gmd-10-4035-2017). Source: [PMIP4 last deglaciation design](https://pmip4.lsce.ipsl.fr/doku.php/exp_design:degla), [Kageyama et al. 2017](https://doi.org/10.5194/gmd-10-4035-2017)

### Inferences
- If the atlas uses the PMIP4 10-minute files, credit both papers and name "PMIP4 boundary conditions (pmip4.lsce.ipsl.fr)" as the distributor. Citing Kageyama et al. 2017 or Ivanovic et al. 2016 is good practice but not requested.

### Gaps
- None for citation text.

## 3. Licence and terms of use

### Takeaway
No licence is stated anywhere I checked: the Peltier group page, the PMIP4 ICE-6G-C page, the PMIP4 ice landing page, the PMIP4 wiki footer, and the netCDF global attributes. The only stated condition is the request to cite the two papers. Redistribution, derived products, and re-export (GeoJSON, GeoParquet, tiles) are therefore neither granted nor forbidden in writing. Their status is "unknown, no licence stated".

### Cited findings
- The Peltier data page states only the citation request quoted in section 2. Its sole copyright notice is the page footer, "Copyright © Physics Computing Services 2006", which covers the web page. It has no licence, redistribution, or derived-work terms. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The PMIP4 ICE-6G-C page states no terms of use. The PMIP4 wiki footer contains a licence container (`<div id="dw__license">`), but it is empty. Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c) (HTML inspected)
- The PMIP4 ice landing page attaches a usage request for modelling groups: "After processing the boundary condition data, send a copy the BC data //as seen by your model// to Jean-Yves Peterschmitt: netCDF file and plot". This is a protocol step for PMIP4 participants, not a licence condition. Source: [PMIP4-CMIP6 ice-sheet data](https://pmip4.lsce.ipsl.fr/doku.php/data:ice)
- The netCDF global attributes carry only `Acknowledgement` (the citation request), `Model`, `Date`, `Author`, `PAPER1`, and `PAPER2`. No `license` attribute exists. Source: file headers (sections 1 and 2)
- The Kageyama et al. 2017 and Ivanovic et al. 2016 papers are under "the Creative Commons Attribution 3.0 License". This licence covers the paper text and figures, not the ICE-6G_C data. Peltier et al. 2015 carries "©2014. American Geophysical Union. All Rights Reserved." Source: [Kageyama et al. 2017](https://doi.org/10.5194/gmd-10-4035-2017), [Ivanovic et al. 2016](https://doi.org/10.5194/gmd-9-2563-2016), [Peltier et al. 2015](https://doi.org/10.1002/2014JB011176)
- The hidden PMIP4 comment says the files "are currently protected by a password". That shows access was restricted at some earlier point. Source: [PMIP4 page raw source](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c?do=export_raw)

### Inferences
- With no licence, default copyright law applies to whatever is copyrightable in the files. Facts and model output may have weak protection in some jurisdictions, but that is a legal question outside provider documentation.
- For a public atlas that re-exports derived vectors and tiles, the safe options are these. (a) Ask W.R. Peltier (peltier@atmosp.physics.utoronto.ca, as listed on the page) for written permission to redistribute derived products. (b) Publish only derived products, with attribution, and do not mirror the raw netCDF.
- The Peltier page's request to "reference the following publications" covers users "of the data sets ... and ... predictions". Attribution is clearly expected for derived products.

### Gaps
- Redistribution of raw files: unknown, because no document addresses it.
- Derived products and re-export formats: unknown, because no document addresses them.
- Commercial use: unknown, because no document addresses it.

## 4. Temporal coverage, native time slices, units, and the meaning of "present"

### Takeaway
There are 48 slices from 26 ka to 0 ka: every 500 years from 0 to 21 ka, then every 1000 years from 21 to 26 ka. Ages are thousands of years before present, written "Ka" or "KBP" in the files. No document defines the zero point (for example 1950). The ages are calendar ("sidereal") ages, not radiocarbon ages.

### Cited findings
- PMIP4: "48 time steps in 48 files, from 0k to 26k BP : data every 500 years from 0k to 21k BP, then every 1000 years till 26k BP". It also says "NO time axis (1 time step per file)". Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- Ivanovic et al. 2016: "the ICE-6G_C reconstruction is provided at 1000-year intervals for the period spanning 26–21 ka and 500-year intervals for 21–0 ka." Source: [Ivanovic et al. 2016, Sect. 2.4](https://doi.org/10.5194/gmd-9-2563-2016)
- Peltier page: "Files are available for the following times (Ka)", followed by 26.0, 25.0, 24.0, 23.0, 22.0, 21.0, 20.5 ... 0.5, 0.0. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- In the files, time appears only as a per-variable string attribute, for example `Topo:time = " 21.00 KBP"`, and in `long_name` ("Topography at time=21 Ka"). The age is also encoded in the file name. Source: file headers of `I6_C.VM5a_10min.21.nc` and `I6_C.VM5a_1deg.21.nc`
- Peltier et al. 2015 uses "years before present (B.P.)", for example "the Last Glacial Maximum (LGM), which is usually taken to have occurred at 21,000 years before present (B.P.)". For this model it says "LGM is taken to have occurred at approximately 26,000 years before present [Peltier and Fairbanks, 2006] rather than the conventional 21 ka age." Source: [Peltier et al. 2015, Sect. 1](https://doi.org/10.1002/2014JB011176) ([author PDF, archived](https://web.archive.org/web/2026/https://www.atmosp.physics.utoronto.ca/~peltier/pubs_recent/Peltier,%20Argus%20and%20Drummond,%20Space%20geodesy%20constrains%20ice-age%20terminal%20deglaciation,_JGR_Solid%20Earth%20120,%20450-487,%202015.pdf))
- Peltier et al. 2015 places constraint chronologies on calendar time. The Dyke et al. deglaciation isochrones "are currently available at approximately 1000–500 year intervals on the sidereal timescale with their ages having been originally determined on the basis of radiocarbon dating and then transferred into sidereal time using the conventional calibration process [Reimer et al., 2009]." Source: [Peltier et al. 2015, Sect. 3](https://doi.org/10.1002/2014JB011176)
- The Peltier page also offers ice thickness alone from 122 ka to present (`ICE-6G_C_IceThickness_1deg.nc.gz`). Paleotopography and masks start at 26 ka. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- In the PMIP4 deglaciation protocol, greenhouse gases are "adjusted to the AICC2012 chronology". The ice sheet "Transient, with a choice of either : ICE-6G_C ... GLAC-1D", and "How often to update the ice sheet is optional". The protocol does not restate ICE-6G_C ages on AICC2012. Source: [PMIP4 last deglaciation design](https://pmip4.lsce.ipsl.fr/doku.php/exp_design:degla)

### Inferences
- The atlas starts at 20,000 BCE, which is astronomical year -19999, or about 21,949 years before 1950. That start falls between the 21 ka and 22 ka slices. Import both, and interpolate or snap according to the project's chronology rules.
- The 1950 zero point is the radiocarbon convention, and Reimer et al. 2009 calibration ("Cal BP") uses it. Assuming BP = 1950 is reasonable but undocumented, and the difference (about 76 years) is far below the 500-year slice spacing. Record it as "assumed, not stated".
- "0 ka" in the files is modern topography plus the model's present-day state. The provider does not name the modern epoch.

### Gaps
- The present reference year for "BP" or "Ka" is unknown. Neither the PMIP4 page, the Peltier page, the file headers, nor the Peltier et al. 2015 passages I read define it.
- I found no statement on whether the far-field Barbados constraint uses U-Th ages, which is likely, but I did not verify it.

## 5. Spatial coverage, grid, registration, longitude convention, latitude order

### Takeaway
Both versions are global, on regular latitude-longitude grids. Latitude runs south to north. Longitude runs 0 to 360 east. The 1-degree grid has cell-centre coordinates (-89.5 to 89.5, 0.5 to 359.5). The 10-minute grid has latitudes at half-cell offsets (±89.9167) but longitudes starting at 0.0, so the two axes have different registration. The variables are described as "point values".

### Cited findings
- PMIP4 10-minute grid: "latitude_values = [ -89.91667175, -89.75, -89.58334351, ... 89.58333588, 89.75, 89.91666412 ]" and "longitude_values = [ 0., 0.16666667, 0.33333334, ... 359.5, 359.66668701, 359.83334351 ]". Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- File inspection confirms 1080 latitudes from -89.91667 to 89.916664 (south to north) and 2160 longitudes from 0.0 to 359.83334. Both steps are 0.1666667°. Longitude carries `modulo = 360.f` and `topology = "circular"`. No `bounds` variables exist. Source: file `I6_C.VM5a_10min.21.nc`, [PMIP4 ShareBox](https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG)
- File inspection of the 1-degree file shows 180 latitudes, -89.5 to 89.5 (south to north), and 360 longitudes, 0.5 to 359.5. No bounds variables exist. Source: file `I6_C.VM5a_1deg.21.nc`, [Peltier datasets, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The variable long names say "Point-value altitude", "Point-value surface altitude", "Point-value Landmask", and "Point-value Icemask". Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c), file headers
- Peltier page, on the 1-degree ice-thickness file: "The longitudes are at 0.5,1.5,.. 359.5. They were initially given incorrectly as integer values." Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The model computations run in spherical harmonics. The paper refers to resolution "degree and order 256". The Peltier page notes that some products are computed at order 512, and that "There are (usually minor) differences between these results and those obtained at order 256 as published in the Journals." Source: [Peltier et al. 2015](https://doi.org/10.1002/2014JB011176), [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The 1-degree `sftlf` and `sftgif` are fractional. They have 73 and 61 distinct values, in steps of 100/72 %, consistent with their long names "Land area fraction" and "Ice area fraction". The 10-minute masks are strictly 0 or 100. Source: file inspection

### Inferences
- Treat each 10-minute value as a point sample at its stated (lat, lon). If cells are needed, the latitude values imply centre registration with edges at -90, -89.833, and so on. The longitude values imply either edge registration (cells from 0 to 0.1667) or centres offset half a cell from the latitude convention. The documentation does not say which, so the safe choice is to model the grid as a point lattice. Rasterising to cells adds at most half a cell (about 9 km at the equator) of east-west ambiguity.
- To convert to -180..180, roll the longitude axis. No value equals 360, so no duplicate seam column exists.

### Gaps
- Cell registration (centre or corner) is not stated by PMIP4 or the provider. It is unknown beyond the "point-value" wording and the coordinate values.
- How the provider produced the 10-minute and 1-degree grids from the spherical-harmonic (order 256 or 512) solution is not documented: interpolation, sampling, or averaging.

## 6. Horizontal CRS and earth model

### Takeaway
The GIA physics assumes a spherically symmetric earth. No document states a horizontal datum (spherical or WGS84 ellipsoid) for the gridded latitude and longitude. The files carry no CRS or `grid_mapping` attributes.

### Cited findings
- Peltier et al. 2015: the Green functions "depend only upon this angle when the viscoelastic Earth model is assumed to be spherically symmetric. Their time dependence is determined by this radial structure which, in the new ICE-6G_C (VM5a) model, is VM5a". A key point of the paper is "The spherically symmetric model of the GIA process is confirmed". Source: [Peltier et al. 2015, Sect. 2.1 and Key Points](https://doi.org/10.1002/2014JB011176)
- The netCDF files have only `lat` and `lon` with `units = "degrees_north"` and `"degrees_east"`. They have no `grid_mapping`, `crs`, or `Conventions` attribute. Source: file headers (10-minute and 1-degree)
- Neither the PMIP4 page nor the PMIP4 protocol papers state a datum. They treat the grid as a regular latitude-longitude grid to regrid onto model grids. Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c), [Kageyama et al. 2017, Sect. 4.3](https://doi.org/10.5194/gmd-10-4035-2017)

### Inferences
- In practice, treat coordinates as geographic latitude and longitude in degrees and assign EPSG:4326 for interoperability. Spherical-versus-ellipsoidal latitude differences (up to about 0.19°, roughly 21 km, at 45°) are about the size of a 10-minute cell (about 18.5 km). Record the choice as an assumption.

### Gaps
- The horizontal datum is unknown. No provider or PMIP4 document states it.
- I could not establish which modern DEM underlies the present-day (0 ka) topography of ICE-6G_C. The modern DEM's datum would be the natural inherited datum. (For ICE-5G v1.2 the Peltier page says "The underlying present-day topography is ETOPO2 instead of Terrainbase", but it gives no equivalent statement for ICE-6G_C.) For ice-thickness reprocessing, the Peltier page says the input "should be processed using the BEDMAP2 data set for modern bathymetry south of 60 degrees south latitude". The 10-minute 0 ka `Topo` values are whole metres, -10511 to 8311 m, which is consistent with a modern DEM base, but the specific DEM is unknown.

## 7. Variables, meanings, units, and sign conventions

### Takeaway
The PMIP4 10-minute files contain `Topo`, `Orog`, `sftlf`, and `sftgif` only. They have no ice thickness. The Peltier 1-degree files add `stgit` (ice thickness, m) and `Topo_Diff` (difference from present). They name surface altitude `orog` in lower case. `Topo` is paleotopography relative to contemporaneous (paleo) sea level, positive up. The provider's papers say so, and the data confirm it: deep-ocean `Topo` is about 118 m shallower at 21 ka than at 0 ka.

### Cited findings
- PMIP4 variable definitions, verbatim:
  - "**Topo**: Topography (Point-value altitude), meters. On continents: surface altitude (including grounded ice sheet). On ice-free oceans, and where there is floating ice (ice shelves): bathymetry."
  - "**Orog**: Orography (Point-value surface altitude), meters. On continents: altitude (including grounded ice sheet). On ice-free oceans: 0.0 (zero). On ice-shelves: surface altitude."
  - "**sftlf**: Point-value Landmask, %. Values are 0 (not land) or 100 (land). Does not include floating ice."
  - "**sftgif**: Point-value Icemask, %. Values are 0 (not ice) or 100 (ice). Floating ice is included."
  - "Computing the sftlf-sftgif difference yields: 100: where there is land without ice; -100: where there is floating ice-sheet; 0: elsewhere".
  - Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- 10-minute file attributes: `Topo` and `Orog` have `units = "m"`. `sftlf` has `long_name = "Point-value Landmask. Time=21 Ka. (100/0 100=land)"`. `sftgif` has `long_name = "Point-value Icemask. Time=21 Ka. (100/0 100=Ice)"`. All are float32. No `stgit` or `Topo_Diff` variable exists. Source: file header, `I6_C.VM5a_10min.21.nc`
- Peltier page, on the 1-degree files: "The model's ice thickness field is given by the variable stgit. Predictions obtained from the model are: topography (Topo), topography difference from present (Topo_Diff), Surface altitude (orog) and the land area fraction (sftlf) and ice area fraction (stgif). Topography includes bathymetry and for an ice-shelf, orog will give the ice surface whereas Topo will give the ocean depth." The text says "stgif", but the variable in the file is `sftgif`. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php), file header
- 1-degree file attributes: `stgit:long_name = "Thickness of the Ice Sheet at time=21 Ka. (Point-value Thickness)"`, units "m", valid range 0 to 4522.5 at 21 ka. `Topo_Diff:long_name = "Topography difference from present. Time=21 Ka"`, units "m". Source: file header, `I6_C.VM5a_1deg.21.nc`
- Peltier et al. 2015 calls the topography field "the topography of the region with respect to sea level near the time of the Last Glacial Maximum ... This 'paleotopography' field". In the Antarctic section it says "this paleotopography with respect to sea level is that which would be seen by the coupled climate model CESM1". Source: [Peltier et al. 2015, Sects. 3 and 5](https://doi.org/10.1002/2014JB011176)
- File inspection: over deep ocean (0 ka `Topo` below -4000 m, |lat| under 50°), the median of `Topo(21 ka) - Topo(0 ka)` is +117.99 m on the 10-minute grid (5th to 95th percentile +112.7 to +122.5 m). The median of `Topo_Diff` at 21 ka is +117.78 m on the 1-degree grid. Source: files from the [PMIP4 ShareBox](https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG) and the [Peltier datasets](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- File inspection: in the 10-minute 21 ka file, no `sftlf = 100` cell has `Topo < 0`, and no ice-free non-land cell has `Topo > 0`. Land fraction is 40.1% of grid points at 21 ka and 32.8% at 0 ka. Source: file inspection
- File inspection: in the 1-degree 21 ka file, `Topo_Diff` differs from `Topo(21) - Topo(0)` by more than 1 m in 9,611 cells. Of these, 9,197 are ice-covered at 21 ka or 0 ka, and the largest difference is 2,053 m. In the 0 ka file, `Topo_Diff` is identically 0. Source: file inspection
- Kageyama et al. 2017 says the land fraction "is incomplete in the ICE-6G_C reconstruction (e.g. the Caspian Sea, above the present-day sea level, is missing)". It also says "The Caspian Sea is absent from the land–sea masks computed from step 0 because it is higher than global sea level at the LGM." Source: [Kageyama et al. 2017, Sect. 4.3, Steps 0 and 1](https://doi.org/10.5194/gmd-10-4035-2017)

### Inferences
- `Topo` is the field the atlas needs for paleo-coastlines. Shoreline = `Topo` = 0 at each slice, because relative sea level is already applied. Endorheic basins below or near paleo sea level are an exception: the Caspian, Dead Sea, and Qattara sit below modern sea level and may show as "ocean" with `Topo < 0`. Mask such basins explicitly, as Kageyama et al. did for the Caspian.
- Ice thickness at 10 minutes is not distributed. For ice-thickness display, either use 1-degree `stgit` or approximate the ice extent from `sftgif` and the surface from `Orog`.
- The masks follow `Topo` sign in the 10-minute files, so `sftlf` is redundant with `Topo >= 0` there, apart from floating ice.
- `Topo_Diff` in the 1-degree files is not simply `Topo(t) - Topo(0)` under ice. Its exact definition is undocumented, so do not use it without asking the provider.

### Gaps
- The exact definition of `Topo_Diff` under ice is unknown. The documentation says only "Topography difference from present".
- Whether "sea level" means the local geoid (the paleo sea surface from the Sea Level Equation) or the eustatic mean is not stated in the file documentation. The papers say "with respect to sea level", and the SLE formalism computes relative sea level locally, so local paleo sea surface is implied. Source for the SLE: [Peltier et al. 2015, Sect. 2.1](https://doi.org/10.1002/2014JB011176)
- Lakes: whether glacial lakes such as Agassiz, or modern lakes, are represented in `sftlf` is not documented.

## 8. Does PMIP4 recommend an anomaly method?

### Takeaway
Yes. Both PMIP4 protocols tell modelling groups to apply the reconstruction as an anomaly (LGM or past minus present) added to the model's own present-day orography. For bathymetry, the LGM protocol allows either the reconstruction's anomaly or a uniform mean sea-level drop.

### Cited findings
- Ivanovic et al. 2016: "Ice surface elevation (topography) should be implemented as an anomaly from present-day topography and added to the model's present-day topography after regridding onto the model resolution, following the previous LGM experimental protocol (PMIP LGM Working Group, 2010, 2015)." Source: [Ivanovic et al. 2016, Sect. 2.4](https://doi.org/10.5194/gmd-9-2563-2016)
- Kageyama et al. 2017, Step 2: "The LGM orography is implemented by adding the LGM–present anomaly in orography computed in step 0 to the piControl orography." For sub-grid parameters: "These moments must be computed from a high-resolution orography data set and the anomaly method should be applied for this high-resolution data set before computation of the parameters depending on fine-scale orography. The ice-sheet orography needs to be smoothed before this computation is made ... The smoothing is performed with the Gaussian filter provided in the ndimage package, with sigma = 3." Source: [Kageyama et al. 2017, Sect. 4.3](https://doi.org/10.5194/gmd-10-4035-2017)
- Kageyama et al. 2017, Step 3: "There are two options for implementing the changes in bathymetry. The first option is to use the bathymetry anomalies obtained from step 0 directly and add them to the bathymetry used for the piControl simulations. ... a simpler option is to modify the present-day bathymetry by subtracting the mean sea-level drop corresponding to the chosen ice-sheet reconstruction." Source: [Kageyama et al. 2017, Sect. 4.3](https://doi.org/10.5194/gmd-10-4035-2017)
- Kageyama et al. 2017, Step 0, describes the processing behind its masks. Holes in the land-ice fraction are filled ("for ICE-6G_C, 155 points are filled in"). "Unrealistic isolated continental points which are well below sea level (we have considered a threshold of −500 m. There are 23 such points in the ICE-6G_C case...)" are filled. Straits are reopened, including the Red Sea, Black Sea, Azov Sea, Sea of Japan, Mediterranean, Persian Gulf, Baltic and White seas, Great Lakes, and the Canadian Archipelago for the present day. The tool is the script "Prepare_LGM_BC_files.py" on the PMIP4 website. Source: [Kageyama et al. 2017, Sect. 4.3](https://doi.org/10.5194/gmd-10-4035-2017)
- PMIP4 deglaciation protocol: "Orography is updated on the same timestep as the ice sheet. It is optional how often the land-sea mask is updated, but ensure consistency with the ice sheet reconstruction is maintained". For bathymetry: "Keep consistent with the coastlines, and otherwise use either: Data associated with the ice sheet ... Preindustrial bathymetry". Source: [PMIP4 last deglaciation design](https://pmip4.lsce.ipsl.fr/doku.php/exp_design:degla)

### Inferences
- For the atlas, the equivalent step is paleo-elevation = modern high-resolution DEM (for example GEBCO) + [`Topo(t)` - `Topo(0 ka)`] on the 10-minute grid, interpolated to the DEM resolution. Then shoreline = 0 m. This matches PMIP4 practice. Prefer `Topo(t) - Topo(0)` over the 1-degree `Topo_Diff` because of the undocumented differences under ice (section 7).
- PMIP4's hole-filling and strait-reopening steps show that raw ICE-6G_C masks need manual fixes for narrow seaways. The atlas should expect similar fixes at its higher resolution.

### Gaps
- Neither protocol defines which modern DEM the anomaly should be added to. Each model uses its own piControl orography.

## 9. Method summary

### Takeaway
ICE-6G_C is an ice-loading history. VM5a is a spherically symmetric radial mantle viscosity profile. A gravitationally self-consistent Sea Level Equation with rotational feedback links the two. The ice history was refined iteratively to fit GPS vertical motions in North America, Eurasia, and Antarctica, radiocarbon-dated relative sea level (RSL) histories, ice-margin chronologies, and the Barbados coral RSL record for total mass. GRACE gravity trends served as an independent check. Antarctica comes from Argus et al. 2014, which used GPS, exposure-age dating of ice thickness, and RSL.

### Cited findings
- Abstract: the model "differs from previously published models in this sequence in that it has been explicitly refined by applying all of the available Global Positioning System (GPS) measurements of vertical motion of the crust that may be brought to bear to constrain the thickness of local ice cover as well as the timing of its removal. Additional space geodetic constraints have also been applied to specify the reference frame within which the GPS data are described. ... the model predictions of the time rate of change of the gravitational field are also compared to that being measured by the Gravity Recovery and Climate Experiment satellites as an independent means of verifying the improvement". Source: [Peltier et al. 2015, Abstract](https://doi.org/10.1002/2014JB011176)
- Conclusions: the refinement used "the new analysis of Global Positioning System observations recently produced by the Jet Propulsion Laboratory for the period 1994–2012 [Desai et al., 2011]". The authors write: "it was assumed that the simple VM5a model of the depth dependence of mantle viscosity [Peltier and Drummond, 2008] could be held fixed in the adjustment process, and these misfits mapped solely into modifications to glaciation history." Source: [Peltier et al. 2015, Sect. 7](https://doi.org/10.1002/2014JB011176)
- Relative sea level is computed by solving "an integral 'Sea Level Equation'", including rotational feedback. Source: [Peltier et al. 2015, Sect. 2.1](https://doi.org/10.1002/2014JB011176)
- Ivanovic et al. 2016 summary: "the total mass is constrained by the globally averaged (eustatic) rise of sea level that is well approximated by the coral-based record of relative sea-level history from the island of Barbados ... the local variations of ice thickness are constrained to fit not only the very large number of radiocarbon dated histories of relative sea level change from the regions that were once ice covered, but also by the voluminous records of present-day vertical motion of the crust ... based upon space-based Global Positioning System measurements. This fit is obtained through iterative space domain refinement". It adds: "For Eurasia, ICE-6G_C follows the ice extent provided by Gyllencreutz et al. (2007)". Both reconstructions use "similar constraints for North American ice sheet extent (i.e. Dyke, 2004)". Source: [Ivanovic et al. 2016, Sect. 2.4](https://doi.org/10.5194/gmd-9-2563-2016)
- The Antarctic component's title states its constraints: "based upon GPS positioning, exposure age dating of ice thicknesses, and relative sea level histories". Peltier et al. 2015 reports that "the net loss of mass from the southern continent across the glacial-interglacial transition in the new model [see Argus et al., 2014, Figure 2] is approximately 13.6 m in eustatic sea level rise equivalent terms." Source: [Argus et al. 2014, GJI 198, 537](https://doi.org/10.1093/gji/ggu140) (title only, via the PMIP4 and Peltier pages); [Peltier et al. 2015, Sect. 5](https://doi.org/10.1002/2014JB011176)
- Stuhne and Peltier (2015) assessed compatibility with ice dynamics. The Peltier page states that the full-physics solver with "a detailed description of grounding line migration" is "critical" for Antarctic grounded ice changes at meltwater pulses 1A and 1B. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)

### Inferences
- ICE-6G_C is a geophysically inverted reconstruction, not a glaciological model. Ice-sheet surface shapes come from fitting the data, not from ice-flow physics. That matters when displaying ice-surface heights.

### Gaps
- I did not read Argus et al. 2014 in full. Facts about it here come from its title and from Peltier et al. 2015.
- The VM5a layer values (lithosphere thickness, viscosities) are not given in the passages I read. They are in Peltier and Drummond 2008.

## 10. Published uncertainty, critiques, and disagreements

### Takeaway
The provider publishes no quantified uncertainty (no error grids or ± values) for ice thickness, topography, or sea level. The PMIP4 papers say the reconstructions differ by "several hundred metres" in ice altitude, and that both "are subject to as yet unquantified uncertainties". Known disagreements include GLAC-1D, which has a lower Laurentide (3500 m against 4000 m) and 10 to 15 m less sea-level-equivalent ice. Purcell et al. 2016 critiqued the present-day geodetic rates and Stokes coefficients, which led to ICE-6G_D. ICE-7G_NA (VM7) supersedes ICE-6G_C for North America.

### Cited findings
- Kageyama et al. 2017: "These ice-sheet reconstructions significantly differ with each other, in particular in terms of altitude, with differences reaching several hundred metres over North America and Fennoscandia (Fig. 1 and Ivanovic et al., 2016, Fig. 2). This uncertainty in the boundary conditions results from the different approaches used for the reconstructions". Source: [Kageyama et al. 2017, Sect. 4.3](https://doi.org/10.5194/gmd-10-4035-2017)
- Ivanovic et al. 2016: "the North American Ice Sheet reaches an elevation of 4000 m in ICE-6G_C, but is only 3500 m high in GLAC1D. Similarly, the shape and thickness of the Barents Sea Ice Sheet are not the same in the two reconstructions." Also: "the Barents Sea deglaciates earlier in GLAC-1D than in ICE-6G_C". Source: [Ivanovic et al. 2016, Sect. 2.4](https://doi.org/10.5194/gmd-9-2563-2016)
- Ivanovic et al. 2016: GLAC-1D's extra constraints "come at the cost of a 10 to 22 m shortfall in GLAC-1D relative to far-field relative sea-level proxies (a 10 to 15 m shortfall compared to ICE-6G_C). This is part of the so-called 'missing ice' problem (Clark and Tarasov, 2014) ... Both ICE-6G_C and GLAC-1D are subject to as yet unquantified uncertainties, such as the impact of lateral inhomogeneity in the viscous structure of the Earth." Source: [Ivanovic et al. 2016, Sect. 2.4](https://doi.org/10.5194/gmd-9-2563-2016)
- Peltier et al. 2015, on the fit to Barbados: "there has been some degradation of the fit provided by the new model over the range of time extending from the time of meltwater pulse 1A (MWP 1A) to a time significantly later than MWP 1B". For 21 to 26 ka, "the only constraint upon sea level at this site is that provided by samples of the coral species Montastrea Annularis (Ma) for which the attached error bars on relative sea level are 20 m in length." Including ocean-basin area change "would further depress the sea level equation-based Relative Sea Level (RSL) prediction by approximately an additional 10 m at LGM." Source: [Peltier et al. 2015, Sect. 1 and Sect. 2](https://doi.org/10.1002/2014JB011176)
- Peltier et al. 2015 on validation limits: "Since the model was tuned so as to achieve this improvement of fit in the previously ice-covered region, however, the result for this subset of the data cannot be construed as supporting the validity of the reconstruction in its entirety." It also reports a "characteristic misfit to data from sites beyond the ice margins" on the US East Coast, deferred to Roy and Peltier. Source: [Peltier et al. 2015, Sects. 3 and 7](https://doi.org/10.1002/2014JB011176)
- Purcell, Tregoning and Dehecq 2016 (JGR Solid Earth 121, 3939-3950, doi:10.1002/2015JB012742) report that published present-day radial uplift rates are too high along the eastern Antarctic Peninsula (about 8.6 mm/yr) and beneath the Ross Ice Shelf (about 5 mm/yr). They attribute this to excess high-degree spherical-harmonic power. Peltier, Argus and Drummond (2018) replied, and ICE-6G_D is listed with that reply. Source: [ANU repository record for Purcell et al. 2016](https://openresearch-repository.anu.edu.au/items/7f097538-3fd8-4a8e-b4dd-6479343c6588) (via search summary, not read in full); [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The Peltier page also notes that the original Stokes coefficients were computed at "degree and order 256", which "was insufficient to accurately represent the physically important process of grounding line migration", causing aliasing. This concerns geodetic products, not the ice history: "When the calculation is run at higher resolution, the icesheet remains the same". Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- ICE-7G_NA (VM7) status. The Peltier page states: "The ICE-7G_NA (VM7) model succeeds the ICE-6G (VM5a) and the ICE-5G (VM2 L90) models ... as the most extensively validated combination of ice thickness history (ICE-xG) and radial viscosity profile (VMy)." It notes "these results reflect the southern hemisphere bottom topography correction that is discussed below (Peltier, et al, 2018)." Its 48 public files are `datasets/Ice7G_NA_VM7/I7G_NA.VM7_1deg.<age>.nc.gz`, 26 to 0 ka, at 1 degree. Its citations are Roy and Peltier 2015 (GJI 201, 1156-1181), Roy and Peltier 2017 (GJI 210, 1115-1142), and Roy and Peltier 2018 (QSR 183, 76-87, doi:10.1016/j.quascirev.2017.12.021). Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The ICE-7G_NA 21 ka file contains only `stgit`, `Topo`, and `Topo_Diff`, with no `orog`, `sftlf`, or `sftgif`. It is dated "December 17, 2019", and its Laurentide `stgit` maximum at 21 ka is 4779 m, against 4522.5 m in ICE-6G_C. Source: file header, `I7G_NA.VM7_1deg.21.nc` ([archived Peltier datasets](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php))
- I found no ICE-8G or global ICE-7G release in the Peltier page capture or in a web search. Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)

### Inferences
- The atlas cannot fill an uncertainty field from the provider. The defensible approach is an inter-model spread, ICE-6G_C against GLAC-1D, with "several hundred metres" over the Laurentide and Fennoscandia and about 10 to 15 m of eustatic difference. For the 21 to 26 ka sea level constraint, the Barbados coral error bar of 20 m is the only quoted number.
- ICE-7G_NA is the provider's latest public standard version, but it is 1-degree only and lacks masks. PMIP4 continues to distribute ICE-6G_C, so ICE-6G_C remains the PMIP4-consistent choice.
- The Purcell critique and ICE-6G_D concern present-day uplift rates and gravity fields. They do not change the paleotopography time slices the atlas would use.

### Gaps
- No quantified per-cell uncertainty exists for ice thickness, topography, or RSL from the provider. It is unknown because none is published.
- I did not read Purcell et al. 2016 or the 2018 comment and reply in full.
- I did not find a published head-to-head analysis of ICE-6G_C against GLAC-1D paleo-shorelines.

## 11. Import gotchas: file count, sizes, netCDF conventions, fill values

### Takeaway
The PMIP4 set is 48 classic-format (netCDF-3) files of 37,340,092 bytes each, about 1.79 GB total, plus a text file. The Peltier 1-degree set is 48 gzipped netCDF-3 files of about 1.56 MB each uncompressed. The files have no time dimension, no CF `Conventions` attribute, and no bounds. `_FillValue` is 1e20, but none of the checked fields contain fill. The Peltier host serves an incomplete TLS chain.

### Cited findings
- PMIP4: 48 `.nc` files plus `I6_C.VM5a_fwf_uniform.txt`, with md5 sums on the page, and "all the variables for the same time step are in the same file". Source: [PMIP4 ICE-6G-C page](https://pmip4.lsce.ipsl.fr/doku.php/data:ice_ice6g_c)
- Measured: `I6_C.VM5a_10min.0.nc` and `I6_C.VM5a_10min.21.nc` are each 37,340,092 bytes, netCDF classic format, four float32 2-D variables (1080 x 2160) plus float32 `lat` and `lon`. Source: files from the [PMIP4 ShareBox](https://sharebox.lsce.ipsl.fr/index.php/s/1RSwVf7afj38cmG)
- Measured: `I6_C.VM5a_1deg.21.nc` is 1,560,012 bytes uncompressed (595,009 bytes gzipped). The 0 ka file is 1,560,000 bytes (235,079 gzipped). Both are classic format, with six float32 180 x 360 variables. The `lat` and `lon` carry `_FillValue` attributes. Source: [archived Peltier datasets](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- All data variables declare `_FillValue = 1.e+20f`, and the coordinate variables also declare one. Inspection found zero values of 1e19 or more in any variable of the 0 ka and 21 ka files at either resolution. Source: file inspection
- The 1-degree files declare `valid_min` and `valid_max` on `Topo`, `orog`, and `stgit`. The 10-minute files declare them on all four variables. ICE-7G_NA files use `min_value` and `max_value` instead, with double-precision coordinates. Source: file headers
- Variable-name case differs between products: `Orog` in the PMIP4 10-minute files, `orog` in the Peltier 1-degree files. Source: file headers
- `stgit:standard_name = "land_ice_thickness at time=21 Ka."` is not a valid CF standard name, because time text is appended. The `sftlf` and `sftgif` standard names are "Landmask" and "Icemask", also non-CF. Source: file headers
- The PMIP4 page and the Peltier page give no file sizes for ICE-6G_C. (The ICE-5G section of the Peltier page gives sizes, for example "0 KBP, 10 min resolution (27 Mb)".) Source: [Peltier data page, archived](https://web.archive.org/web/20261019235234/https://www.atmosp.physics.utoronto.ca/~peltier/data.php)
- The live Peltier page and datasets host returned "unable to verify the first certificate" on 2026-11-26. Source: my fetch attempts on `https://www.atmosp.physics.utoronto.ca/~peltier/data.php`

### Inferences
- The importer must parse the age from the file name, or from the `time` string attribute such as `" 21.00 KBP"`, because there is no time coordinate. Ages with half steps appear as `0.5`, `20.5`, and so on, and the 1-degree files use the same pattern. The Peltier page shows the labels as `_9.5`, but the links omit the underscore.
- The importer should verify the PMIP4 md5 sums and record them as the version identifier.
- Use a netCDF library that reads classic format with big-endian floats (`>f4`). scipy.io.netcdf_file, netCDF4, and xarray all work.
- Fetching from the Peltier host may need the intermediate certificate added to the trust store, or the archived copies. Do not disable verification.

### Gaps
- Sizes of the other 46 PMIP4 files were not measured. They are very likely identical, because classic files with fixed dimensions and the same variables have a fixed size.
- The format and content of `I6_C.VM5a_fwf_uniform.txt` were not inspected. It is not needed for paleogeography.
